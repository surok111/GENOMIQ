"""Versioned reference manifests and verification of supplied resource bytes.

This module does not discover, download or open resources. Approval is supplied
by the caller's independently managed trust policy, never by the manifest.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass

SCHEMA_VERSION = "genomiq-reference-release/1"
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_TAXON = re.compile(r"NCBITaxon:[1-9][0-9]*\Z")


class ManifestError(ValueError):
    """A manifest, resource, or approval failed verification."""


def _object(value: object, fields: set[str], label: str) -> Mapping:
    if not isinstance(value, Mapping) or set(value) != fields:
        raise ManifestError(f"{label} must contain exactly {', '.join(sorted(fields))}")
    return value


def _text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value or value != value.strip() or any(
        ord(char) < 0x20 or ord(char) > 0x7E for char in value
    ):
        raise ManifestError(f"{label} must be nonempty printable ASCII without outer whitespace")
    return value


def _id(value: object, label: str) -> str:
    value = _text(value, label)
    if not _ID.fullmatch(value):
        raise ManifestError(f"{label} is not a valid identifier")
    return value


def _digest(value: object, label: str) -> str:
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        raise ManifestError(f"{label} must be a lowercase SHA-256 hex digest")
    return value


def _size(value: object, label: str) -> int:
    if type(value) is not int or value < 1:
        raise ManifestError(f"{label} must be a positive integer")
    return value


def _list(value: object, label: str) -> list:
    if not isinstance(value, (list, tuple)):
        raise ManifestError(f"{label} must be a list")
    return list(value)


def canonical_manifest(manifest: Mapping[str, object]) -> str:
    """Validate and serialize v1 as sorted, compact ASCII JSON with one LF."""
    m = _object(manifest, {
        "schema_version", "release_id", "assembly", "species", "provider",
        "source_version", "provenance", "resources", "contigs",
    }, "manifest")
    if m["schema_version"] != SCHEMA_VERSION:
        raise ManifestError("unsupported manifest schema_version")
    release = _id(m["release_id"], "release_id")
    assembly = _id(m["assembly"], "assembly")
    if assembly not in {"GRCh37", "GRCh38"}:
        raise ManifestError("assembly must be GRCh37 or GRCh38")
    species = _text(m["species"], "species")
    if not _TAXON.fullmatch(species):
        raise ManifestError("species must be an NCBITaxon identifier")
    provenance = _object(m["provenance"], {"source", "method"}, "provenance")
    provenance = {key: _text(provenance[key], f"provenance.{key}") for key in provenance}
    resources = []
    resource_ids: set[str] = set()
    fasta_count = 0
    for item in _list(m["resources"], "resources"):
        r = _object(item, {"id", "kind", "size", "sha256"}, "resource")
        rid = _id(r["id"], "resource.id")
        if rid in resource_ids:
            raise ManifestError(f"duplicate resource {rid}")
        resource_ids.add(rid)
        if r["kind"] not in ("fasta", "index", "auxiliary"):
            raise ManifestError(f"unsupported resource kind for {rid}")
        fasta_count += r["kind"] == "fasta"
        resources.append({"id": rid, "kind": r["kind"], "size": _size(r["size"], "resource.size"),
                          "sha256": _digest(r["sha256"], "resource.sha256")})
    if fasta_count != 1:
        raise ManifestError("resources must contain exactly one fasta")
    contigs = []
    names: set[str] = set()
    for item in _list(m["contigs"], "contigs"):
        c = _object(item, {"name", "accession", "length", "checksum_algorithm",
                           "sha256", "aliases", "mitochondrial"}, "contig")
        name = _id(c["name"], "contig.name")
        aliases = [_id(a, "contig.alias") for a in _list(c["aliases"], "contig.aliases")]
        for token in [name, *aliases]:
            if token in names:
                raise ManifestError(f"duplicate contig name or alias {token}")
            names.add(token)
        if c["checksum_algorithm"] != "sha256":
            raise ManifestError(f"unsupported checksum algorithm for {name}")
        if type(c["mitochondrial"]) is not bool:
            raise ManifestError("contig.mitochondrial must be boolean")
        accession = None if c["accession"] is None else _id(c["accession"], "contig.accession")
        contigs.append({"name": name, "accession": accession, "length": _size(c["length"], "contig.length"),
                        "checksum_algorithm": "sha256", "sha256": _digest(c["sha256"], "contig.sha256"),
                        "aliases": sorted(aliases), "mitochondrial": c["mitochondrial"]})
    if not contigs:
        raise ManifestError("contigs must not be empty")
    owners = {token: c["name"] for c in contigs for token in [c["name"], *c["aliases"]]}
    for c in contigs:
        accession = c["accession"]
        if accession is not None:
            if accession in owners and owners[accession] != c["name"]:
                raise ManifestError(f"contig accession conflicts with another contig: {accession}")
            owners[accession] = c["name"]
    normalized = {
        "schema_version": SCHEMA_VERSION, "release_id": release, "assembly": assembly,
        "species": species, "provider": _text(m["provider"], "provider"),
        "source_version": _id(m["source_version"], "source_version"),
        "provenance": provenance, "resources": sorted(resources, key=lambda r: r["id"]),
        "contigs": sorted(contigs, key=lambda c: c["name"]),
    }
    return json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"


def parse_manifest(text: str) -> dict:
    """Read JSON without silently accepting duplicate object keys."""
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ManifestError(f"duplicate JSON key {key}")
            result[key] = value
        return result

    try:
        value = json.loads(text, object_pairs_hook=unique)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ManifestError("invalid manifest JSON") from exc
    return json.loads(canonical_manifest(value))


def manifest_sha256(manifest: Mapping[str, object]) -> str:
    return hashlib.sha256(canonical_manifest(manifest).encode("ascii")).hexdigest()


@dataclass(frozen=True)
class ReferenceTrustPolicy:
    """Operator-supplied approved digests from a separately controlled source.

    This is an allowlist, not a signature verifier. Never derive it from an
    untrusted manifest or expose it as an upload parameter.
    """

    policy_id: str
    approved_sha256: frozenset[str]


def verify_provenance(manifest: Mapping[str, object], policy: ReferenceTrustPolicy) -> str:
    """Require independent operator approval of the exact canonical manifest."""
    _id(policy.policy_id, "trust policy id")
    if not isinstance(policy.approved_sha256, frozenset):
        raise ManifestError("approved digests must be a frozenset")
    for digest in policy.approved_sha256:
        _digest(digest, "approved digest")
    digest = manifest_sha256(manifest)
    if digest not in policy.approved_sha256:
        raise ManifestError("manifest is not approved by the reference trust policy")
    return digest


def _fasta_sequences(data: bytes) -> dict[str, str]:
    sequences: dict[str, str] = {}
    name = None
    parts: list[str] = []

    def finish() -> None:
        if name is not None:
            if not parts:
                raise ManifestError(f"empty FASTA contig {name}")
            sequences[name] = "".join(parts)

    for line in data.split(b"\n"):
        line = line.removesuffix(b"\r")
        if not line:
            continue
        try:
            text = line.decode("ascii")
        except UnicodeDecodeError as exc:
            raise ManifestError("FASTA must be ASCII") from exc
        if text.startswith(">"):
            finish()
            tokens = text[1:].split()
            if not tokens:
                raise ManifestError("empty FASTA header")
            name = _id(tokens[0], "FASTA contig")
            if name in sequences:
                raise ManifestError(f"duplicate FASTA contig {name}")
            parts = []
        else:
            if name is None or any(base not in "ACGTNacgtn" for base in text):
                raise ManifestError("invalid FASTA sequence or missing header")
            parts.append(text.upper())
    finish()
    if not sequences:
        raise ManifestError("FASTA contains no contigs")
    return sequences


def verify_resources(manifest: Mapping[str, object], resources: Mapping[str, bytes]) -> dict[str, str]:
    """Check exact resource bytes and FASTA contigs. This does not confer trust."""
    m = json.loads(canonical_manifest(manifest))
    expected = {r["id"] for r in m["resources"]}
    if set(resources) != expected:
        raise ManifestError("resource inventory differs from manifest")
    fasta = b""
    for r in m["resources"]:
        data = resources[r["id"]]
        if not isinstance(data, bytes):
            raise ManifestError(f"resource {r['id']} must be bytes")
        if len(data) != r["size"] or hashlib.sha256(data).hexdigest() != r["sha256"]:
            raise ManifestError(f"resource integrity mismatch: {r['id']}")
        if r["kind"] == "fasta":
            fasta = data
    sequences = _fasta_sequences(fasta)
    if set(sequences) != {c["name"] for c in m["contigs"]}:
        raise ManifestError("FASTA contig inventory differs from manifest")
    for c in m["contigs"]:
        bases = sequences[c["name"]]
        if len(bases) != c["length"]:
            raise ManifestError(f"contig length mismatch: {c['name']}")
        if hashlib.sha256(bases.encode("ascii")).hexdigest() != c["sha256"]:
            raise ManifestError(f"contig checksum mismatch: {c['name']}")
    return sequences
