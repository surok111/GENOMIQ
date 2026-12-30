"""Opt-in human GRCh38 Ensembl VEP region connector. No user uploads."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import re
import time

import requests

ROOT = "https://rest.ensembl.org"
ADAPTER = "ensembl-vep-region/2"
MAX_RESPONSE_BYTES = 32 * 1024 * 1024

RIGHTS = {
    "terms": "https://www.ensembl.org/info/about/legal/disclaimer.html",
    "attribution": "Ensembl / EMBL-EBI; check third-party attribution separately",
    "commercial_use": "UNKNOWN", "redistribution": "UNKNOWN", "share_alike": "UNKNOWN",
    "license": "UNKNOWN", "derivative_database": "UNKNOWN", "storage": "UNKNOWN",
    "retrieval": "UNKNOWN", "review": "REVIEW_REQUIRED",
    "restrictions": "Check third-party terms before exporting any underlying data.",
}


class Mismatch(ValueError):
    """The result cannot be assigned to this edit."""


@dataclass(frozen=True)
class Artifact:
    url: str
    release: str
    software: str
    retrieved_at: datetime
    raw: bytes
    mode: str = "remote"
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.mode not in ("remote", "local"):
            raise ValueError("invalid_provider")
        if not self.release.strip() or not self.software.strip() or not self.url:
            raise ValueError("versioned artifact metadata required")
        if self.retrieved_at.utcoffset() is None or not isinstance(self.raw, bytes):
            raise ValueError("expected timestamp with timezone and raw bytes")


def region_url(edit):
    contig = edit.reference.contig.removeprefix("chr")
    if edit.reference.assembly != "GRCh38" or not re.fullmatch(r"[1-9]|1[0-9]|2[0-2]|X|Y", contig):
        raise Mismatch("unsupported_reference")
    return (f"{ROOT}/vep/human/region/{contig}:{edit.start+1}-{edit.end}:1/"
            f"{edit.alt or '-'}?mane=1")


def remote_versions():
    return _request(None)


def fetch(edit):
    return _request(region_url(edit))


def _request(url):
    with requests.Session() as session:
        session.headers.update({"Content-Type": "application/json", "Accept": "application/json"})

        def get(endpoint):
            for attempt in range(3):
                try:
                    response = session.get(endpoint, timeout=(5, 40), allow_redirects=False, stream=True)
                except (requests.Timeout, requests.ConnectionError):
                    if attempt == 2:
                        raise
                    time.sleep(2**attempt)
                    continue
                if response.is_redirect:
                    response.close()
                    raise Mismatch("unexpected_redirect")
                if response.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                    delay = response.headers.get("Retry-After", str(2**attempt))
                    if delay.isdigit() and int(delay) <= 10:
                        response.close()
                        time.sleep(int(delay))
                        continue
                try:
                    response.raise_for_status()
                except requests.HTTPError:
                    response.close()
                    raise
                return response

        def versions():
            releases = get(ROOT + "/info/data").json()["releases"]
            software = get(ROOT + "/info/software").json()["release"]
            if len(releases) != 1 or not all(type(v) is int for v in [*releases, software]):
                raise Mismatch("ambiguous_release")
            return str(releases[0]), str(software)

        before = versions()
        if url is None:
            return dict(release=before[0], software=before[1], cache="UNKNOWN")
        response = get(url)
        length = response.headers.get("Content-Length")
        if length and length.isdigit() and int(length) > MAX_RESPONSE_BYTES:
            response.close()
            raise Mismatch("provider_response_too_large")
        try:
            if response.raw is None:
                # Lightweight response fixtures may provide only an in-memory body.
                data = response.content
                if len(data) > MAX_RESPONSE_BYTES:
                    raise Mismatch("provider_response_too_large")
            else:
                chunks = []
                size = 0
                for chunk in response.iter_content(chunk_size=64 * 1024):
                    if not chunk:
                        continue
                    size += len(chunk)
                    if size > MAX_RESPONSE_BYTES:
                        raise Mismatch("provider_response_too_large")
                    chunks.append(chunk)
                data = b"".join(chunks)
        finally:
            response.close()
        received = datetime.now(timezone.utc)
        metadata = {
            "http_status": response.status_code, "content_type": response.headers.get("Content-Type"),
            "etag": response.headers.get("ETag"), "date": response.headers.get("Date")}
        try:
            if versions() != before:
                metadata["verification_error"] = "release_changed"
        except (requests.RequestException, ValueError, KeyError, TypeError):
            metadata["verification_error"] = "release_unverified"
        if "verification_error" in metadata:
            metadata["versions_before"] = before
            before = ("UNKNOWN", "UNKNOWN")
        return Artifact(url, *before, received, data, metadata=metadata)


def _records(items):
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        raise ValueError("invalid record list")
    return enumerate(items)


def project(edit, artifact):
    """Only exact forward-strand allele matches contribute evidence."""
    rows = json.loads(artifact.raw)
    if artifact.mode == "local" and isinstance(rows, dict):
        rows = [rows]
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        raise ValueError("expected one VEP response")
    row = rows[0]
    alt = edit.alt or "-"
    binding = dict(assembly_name="GRCh38", seq_region_name=edit.reference.contig.removeprefix("chr"),
                   strand=1, start=edit.start+1, end=edit.end, allele_string=f"{edit.ref or '-'}/{alt}")
    if artifact.url != source_locator(edit, artifact.mode) or any(row.get(k) != v for k, v in binding.items()):
        raise Mismatch("vep_binding_mismatch")

    transcripts, observations, assertions, xrefs, incomplete = [], [], [], [], []
    for i, t in _records(row.get("transcript_consequences", [])):
        if t.get("variant_allele") != alt:
            raise Mismatch("transcript_allele_mismatch")
        terms = t.get("consequence_terms")
        if not (isinstance(terms, list) and terms and all(isinstance(x, str) and x for x in terms)
                and all(isinstance(t.get(k), str) and t[k] for k in ("gene_id", "transcript_id"))):
            incomplete.append(i)
            continue
        transcript = {key: t[key] for key in ("gene_id", "transcript_id", "gene_symbol",
                      "hgnc_id", "biotype", "consequence_terms", "mane_select", "amino_acids") if key in t}
        transcript.update(locator=f"/0/transcript_consequences/{i}",
                          mane_state="PRESENT" if t.get("mane_select") else "UNKNOWN")
        transcripts.append(transcript)

    for i, record in _records(row.get("colocated_variants", [])):
        if (record.get("seq_region_name"), record.get("start"), record.get("end"), record.get("strand")) != (
                binding["seq_region_name"], edit.start+1, edit.end, 1):
            continue
        alleles = record.get("allele_string", "").split("/")
        if alleles[0] != (edit.ref or "-") or alt not in alleles[1:] or not record.get("id"):
            continue
        locator = f"/0/colocated_variants/{i}"
        ref = dict(record_id=record["id"], locator=locator)
        xrefs.append(ref)
        # Only expose population-specific measurements for the exact alternate.
        for population, value in record.get("frequencies", {}).get(alt, {}).items():
            if population not in {"afr", "amr", "eas", "eur", "sas"} or value is None:
                continue
            if type(value) not in (int, float) or not 0 <= value <= 1:
                raise ValueError("invalid population frequency")
            observations.append(dict(**ref, population=population, frequency=value))
        # Membership is an attributed record-level claim, never a clinical conclusion.
        if len(alleles) == 2:
            for namespace, labels in record.get("var_synonyms", {}).items():
                if not isinstance(labels, list):
                    raise ValueError("invalid synonyms")
                token = namespace.replace("~", "~0").replace("/", "~1")
                for j, label in enumerate(labels):
                    if isinstance(label, str) and label:
                        assertions.append(dict(record_id=record["id"],
                                               locator=f"{locator}/var_synonyms/{token}/{j}",
                                               claim={"namespace": namespace, "external_synonym": label}))
            for j, pmid in enumerate(record.get("pubmed", [])):
                if str(pmid).isdigit():
                    assertions.append(dict(record_id=record["id"], locator=f"{locator}/pubmed/{j}",
                                           claim={"publication_xref": str(pmid)}))
            if "somatic" in record and type(record["somatic"]) is int and record["somatic"] in (0, 1):
                assertions.append(dict(record_id=record["id"], locator=f"{locator}/somatic",
                                       claim={"source_somatic_flag": record["somatic"]}))
    if incomplete and not transcripts:
        raise ValueError("no valid transcript consequence")
    transcript_state = "NOT_FOUND" if "transcript_consequences" in row else "UNKNOWN"
    if artifact.mode == "local":
        for item in transcripts + observations + assertions + xrefs:
            item["locator"] = item["locator"].removeprefix("/0")
    return dict(transcripts=transcripts, genes=sorted({t["gene_id"] for t in transcripts}),
                transcript_state="PRESENT" if transcripts else transcript_state,
                population_state="PRESENT" if observations else "UNKNOWN",
                incomplete_transcript_indexes=incomplete, observations=observations, xrefs=xrefs), assertions


def source_locator(edit, mode):
    url = region_url(edit)
    return url if mode == "remote" else url.replace(ROOT, "local://ensembl")
