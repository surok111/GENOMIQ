"""P3-01 golden vectors and collision/replay checks, entirely in memory."""

import sys
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tests.test_wes_wgs_sequence_normalize import Reference
from wes_wgs_ingest.edit import SourceAllele, SourceLocator
from wes_wgs_ingest.identity import (
    IdentityConflict, RequestConflict, RequestFingerprintInput, SemanticIdentity,
    require_same_identity, require_same_request, request_fingerprint, semantic_identity,
)


def request():
    source = SourceAllele(SourceLocator("artifact", "parser", "record", "allele", 2),
                          None, "chr1", 0, "A", "<DEL>")
    return RequestFingerprintInput("analysis", "extract", source, None, None,
                                   "GN-edit/1", "sequence-normalize/1", "normalize")


class IdentityTest(unittest.TestCase):
    def test_semantic_golden_bytes_and_digest(self):
        identity = SemanticIdentity("GN-edit/1", "a" * 64, 1, 2, "G")
        self.assertEqual(identity.to_bytes(), b"GN-edit/1\nsha256:" + b"a" * 64 + b"\n1\n2\nG\n")
        self.assertEqual(identity.key, "genomiq:edit1:sha256:fc007e09a4e1a9926b78f5132162e86df7507d5ef65ee9d61e0ebac4d97d4e6c")
        deletion = SemanticIdentity("GN-edit/1", "a" * 64, 0, 2, "")
        self.assertTrue(deletion.to_bytes().endswith(b"\n0\n2\n\n"))

    def test_request_golden_bytes_and_digest(self):
        expected = (
            b'{"request":{"algorithm_version":"sequence-normalize/1","analysis_id":"analysis",'
            b'"operation":"normalize","profile":"GN-edit/1","reference":null,'
            b'"source":{"alt":"<DEL>","contig":"chr1","declared_build":null,'
            b'"locator":{"allele_id":"allele","alt_index":2,"artifact_id":"artifact",'
            b'"parser_execution_id":"parser","record_id":"record"},"position":0,"ref":"A"},'
            b'"source_extraction_id":"extract","supersedes_link_id":null,"validation_id":null},'
            b'"schema":"genomiq-request/1"}\n'
        )
        fp = request_fingerprint(request())
        self.assertEqual(fp.payload, expected)
        self.assertEqual(fp.key, "genomiq:request1:sha256:9c7c27807ad68ef780fbdf3ca066fc0c8d1658d207a3d539eb28e67bffbdaf13")
        self.assertEqual(fp, request_fingerprint(request()))

    def test_equivalent_edits_share_key_but_keep_context(self):
        r = Reference("CAAAAG")
        a = semantic_identity(r.run(r.edit(1, "A", "")), reader=r)
        b = semantic_identity(r.run(r.edit(4, "A", "")), reader=r)
        self.assertEqual(a, b)
        require_same_identity(a.key, a, b)
        r.ctx = replace(r.ctx, release_id="another-release")
        c = semantic_identity(r.run(r.edit(1, "A", "")), reader=r)
        self.assertEqual(a, c)
        r2 = Reference("GAAAAG")
        d = semantic_identity(r2.run(r2.edit(1, "A", "")), reader=r2)
        self.assertNotEqual(a.key, d.key)

    def test_no_key_for_failure_or_unverified_outcome(self):
        r = Reference("ACGT")
        for out in (r.run(r.edit(1, "T", "G")), r.run(r.edit(1, "C", "N"))):
            with self.assertRaises(ValueError):
                semantic_identity(out, reader=r)
        out = r.run(r.edit(1, "C", "G"))
        with self.assertRaises(ValueError):
            semantic_identity(out, reader=Reference("AGGT"))
        with self.assertRaises(ValueError):
            semantic_identity(out, reader=None)

    def test_semantic_collision_compares_full_tuple(self):
        a = SemanticIdentity("GN-edit/1", "a" * 64, 1, 2, "G")
        b = replace(a, replacement="T")
        with patch("wes_wgs_ingest.identity._sha", return_value="0" * 64):
            self.assertEqual(a.key, b.key)
            with self.assertRaises(IdentityConflict):
                require_same_identity(a.key, a, b)
        with self.assertRaises(IdentityConflict):
            require_same_identity("wrong", a, a)

    def test_invalid_semantic_tuples(self):
        base = SemanticIdentity("GN-edit/1", "a" * 64, 1, 2, "G")
        for changes in ({"profile": "GN-edit/2"}, {"sequence_sha256": "A" * 64},
                        {"start": -1}, {"start": True}, {"end": 0},
                        {"replacement": "N"}, {"replacement": "g"},
                        {"end": 1, "replacement": ""}, {"end": 52, "replacement": ""},
                        {"end": 3, "replacement": "GG"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(base, **changes)

    def test_changed_failed_request_rejected_even_on_digest_collision(self):
        req = request()  # Invalid source position and absent reference can be fingerprinted.
        original = request_fingerprint(req)
        require_same_request(original, request_fingerprint(req))
        variants = [
            replace(req, analysis_id="other"), replace(req, source_extraction_id="other"),
            replace(req, source=replace(req.source, alt="<DUP>")),
            replace(req, source=replace(req.source, locator=replace(req.source.locator, alt_index=1))),
            replace(req, validation_id="validation"), replace(req, profile="GN-edit/2"),
            replace(req, algorithm_version="sequence-normalize/2"), replace(req, operation="retry"),
            replace(req, supersedes_link_id="link"), replace(req, reference=Reference("ACGT").ctx),
        ]
        for changed in variants:
            with self.subTest(changed=changed), self.assertRaises(RequestConflict):
                require_same_request(original, request_fingerprint(changed))
        with patch("wes_wgs_ingest.identity._sha", return_value="0" * 64):
            with self.assertRaises(RequestConflict):
                require_same_request(original, request_fingerprint(variants[0]))

    def test_request_provenance_differs_for_same_sequence_key(self):
        r = Reference("ACGT")
        req = replace(request(), reference=r.ctx, validation_id="v")
        other = replace(req, reference=replace(r.ctx, release_id="other"))
        self.assertNotEqual(request_fingerprint(req).key, request_fingerprint(other).key)
        for changes in ({"analysis_id": ""}, {"source_extraction_id": ""},
                        {"validation_id": ""}, {"operation": ""}, {"source": None}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(req, **changes)

    def test_legacy_v1_hash_unchanged(self):
        from wes_wgs_ingest.normalize import _Outcome, _payload_sha256

        digest = _payload_sha256(analysis_id="analysis", parser_execution_id="parser",
                                 source_extraction_id="extract", source_allele_id="allele",
                                 method_name="legacy", method_version="1", status="BLOCKED",
                                 normalization_link_id="link", outcome=_Outcome("BLOCKED"))
        self.assertEqual(digest, "9f74aa1f5e6784eac7096f2adba9bad7c4f4608f5da1271fedc70bdc69b5fef9")
