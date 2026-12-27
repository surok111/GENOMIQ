"""Pure P1-01 contract tests. All reference resources are synthetic."""

import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wes_wgs_ingest.reference_manifest import (
    SCHEMA_VERSION, ManifestError, ReferenceTrustPolicy, canonical_manifest,
    manifest_sha256, parse_manifest, verify_provenance, verify_resources,
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fixture():
    fasta = b">chr1 synthetic\nACGT\nACGT\n>chrM\nTTAA\n"
    index = b"synthetic index\n"
    resources = {"genome": fasta, "index": index}
    manifest = {
        "schema_version": SCHEMA_VERSION, "release_id": "test-release",
        "assembly": "GRCh38", "species": "NCBITaxon:9606",
        "provider": "synthetic", "source_version": "v1",
        "provenance": {"source": "synthetic fixture", "method": "hand-authored"},
        "resources": [
            {"id": key, "kind": "fasta" if key == "genome" else "index",
             "size": len(data), "sha256": sha(data)} for key, data in resources.items()
        ],
        "contigs": [
            {"name": name, "accession": accession, "length": len(bases),
             "checksum_algorithm": "sha256", "sha256": sha(bases.encode()),
             "aliases": aliases, "mitochondrial": mito}
            for name, accession, bases, aliases, mito in (
                ("chr1", "NC_1.1", "ACGTACGT", ["1"], False),
                ("chrM", None, "TTAA", ["MT", "M"], True),
            )
        ],
    }
    return manifest, resources


def approved(manifest):
    return ReferenceTrustPolicy("test-policy", frozenset({manifest_sha256(manifest)}))


class ReferenceManifestTest(unittest.TestCase):
    def setUp(self):
        self.manifest, self.resources = fixture()

    def test_valid_release_and_repeat(self):
        expected = {"chr1": "ACGTACGT", "chrM": "TTAA"}
        self.assertEqual(verify_resources(self.manifest, self.resources), expected)
        self.assertEqual(verify_resources(self.manifest, self.resources), expected)
        self.assertEqual(verify_provenance(self.manifest, approved(self.manifest)),
                         manifest_sha256(self.manifest))

    def test_canonical_order_and_digest(self):
        other = copy.deepcopy(self.manifest)
        other["contigs"].reverse()
        other["resources"].reverse()
        other["contigs"][0]["aliases"].reverse()
        text = canonical_manifest(self.manifest)
        self.assertTrue(text.endswith("\n"))
        self.assertEqual(text, canonical_manifest(other))
        self.assertEqual(sha(text.encode("ascii")), manifest_sha256(other))
        self.assertEqual(canonical_manifest(parse_manifest(text)), text)

    def test_missing_fields_versions_and_identifiers(self):
        for field in self.manifest:
            with self.subTest(field=field):
                m = copy.deepcopy(self.manifest)
                del m[field]
                with self.assertRaises(ManifestError):
                    canonical_manifest(m)
        for field, value in (("schema_version", "v2"), ("release_id", "../bad"),
                             ("assembly", "unknown"), ("species", "human")):
            with self.subTest(field=field):
                m = dict(self.manifest, **{field: value})
                with self.assertRaises(ManifestError):
                    canonical_manifest(m)

    def test_duplicate_names_aliases_and_json_keys(self):
        for value in ("chr1", "1", "MT"):
            m = copy.deepcopy(self.manifest)
            m["contigs"][1]["aliases"].append(value)
            with self.subTest(value=value), self.assertRaises(ManifestError):
                canonical_manifest(m)
        m = copy.deepcopy(self.manifest)
        m["contigs"].append(m["contigs"][0])
        with self.assertRaises(ManifestError):
            canonical_manifest(m)
        m = copy.deepcopy(self.manifest)
        m["contigs"][1]["accession"] = m["contigs"][0]["accession"]
        with self.assertRaisesRegex(ManifestError, "accession conflicts"):
            canonical_manifest(m)
        with self.assertRaisesRegex(ManifestError, "duplicate JSON key"):
            parse_manifest('{"a":1,"a":2}')

    def test_missing_and_unexpected_contigs(self):
        m = copy.deepcopy(self.manifest)
        m["contigs"].pop()
        with self.assertRaisesRegex(ManifestError, "inventory"):
            verify_resources(m, self.resources)
        m = copy.deepcopy(self.manifest)
        m["contigs"][0]["name"] = "chr2"
        with self.assertRaisesRegex(ManifestError, "inventory"):
            verify_resources(m, self.resources)

    def test_length_checksum_and_algorithm(self):
        for field, value, message in (
            ("length", 9, "length"), ("sha256", "0" * 64, "checksum"),
            ("sha256", "ABC", "SHA-256"), ("checksum_algorithm", "md5", "algorithm"),
        ):
            m = copy.deepcopy(self.manifest)
            m["contigs"][0][field] = value
            with self.subTest(field=field, value=value), self.assertRaisesRegex(ManifestError, message):
                verify_resources(m, self.resources)

    def test_resource_inventory_and_modified_bytes(self):
        with self.assertRaisesRegex(ManifestError, "inventory"):
            verify_resources(self.manifest, {"genome": self.resources["genome"]})
        with self.assertRaisesRegex(ManifestError, "inventory"):
            verify_resources(self.manifest, dict(self.resources, extra=b"x"))
        changed = dict(self.resources, genome=self.resources["genome"].replace(b"ACGT", b"TCGT", 1))
        with self.assertRaisesRegex(ManifestError, "integrity"):
            verify_resources(self.manifest, changed)
        changed = dict(self.resources, index=b"changed")
        with self.assertRaisesRegex(ManifestError, "integrity"):
            verify_resources(self.manifest, changed)

    def test_invalid_fasta_even_when_resource_hash_matches(self):
        for data in (b">chr1\nACGX\n", b">chr1\nACGT\n>chr1\nACGT\n",
                     b"ACGT\n", b">chr1\n", b">chr1\n\xff\n"):
            m = copy.deepcopy(self.manifest)
            m["resources"][0].update(size=len(data), sha256=sha(data))
            with self.subTest(data=data), self.assertRaises(ManifestError):
                verify_resources(m, dict(self.resources, genome=data))

    def test_provenance_requires_independent_approval(self):
        policy = approved(self.manifest)
        changed = copy.deepcopy(self.manifest)
        changed["provider"] = "different"
        self.assertNotEqual(manifest_sha256(changed), manifest_sha256(self.manifest))
        with self.assertRaisesRegex(ManifestError, "not approved"):
            verify_provenance(changed, policy)
        with self.assertRaises(ManifestError):
            verify_provenance(self.manifest, ReferenceTrustPolicy("empty", frozenset()))
        changed["provenance"] = {"source": "somewhere"}
        with self.assertRaises(ManifestError):
            canonical_manifest(changed)

    def test_location_is_not_identity(self):
        # Resource IDs are logical identifiers. No filesystem path is serialized.
        relocated = {key: bytes(value) for key, value in self.resources.items()}
        self.assertEqual(verify_resources(self.manifest, relocated),
                         verify_resources(self.manifest, self.resources))
        m = copy.deepcopy(self.manifest)
        m["resources"][0]["path"] = "/tmp/genome.fa"
        with self.assertRaises(ManifestError):
            canonical_manifest(m)
