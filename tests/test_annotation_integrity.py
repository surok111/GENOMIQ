"""Focused integrity checks for persisted annotation results."""
from datetime import datetime, timezone
import unittest

from annotation.engine import _digest, query, saved_artifact
from annotation import vep


class _Rows:
    def __init__(self, rows):
        self.rows = rows

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def __iter__(self):
        return iter(self.rows)


class _Connection:
    def __init__(self, run_row, claims=(), artifact_row=None):
        self.run_row = run_row
        self.claims = claims
        self.artifact_row = artifact_row
        self.calls = 0

    def execute(self, statement, params):
        self.calls += 1
        if self.calls == 1:
            return _Rows([self.run_row])
        if "annotation_assertion" in statement:
            return _Rows(self.claims)
        return _Rows([self.artifact_row] if self.artifact_row else [])


class AnnotationIntegrityTest(unittest.TestCase):
    def test_query_rejects_result_or_assertion_tampering(self):
        output = {"transcripts": [{"transcript_id": "ENST1"}]}
        claims = [("rs1", "/0/colocated_variants/0", {"source_somatic_flag": 1})]
        projected_claims = [dict(record_id=r, locator=l, claim=c) for r, l, c in claims]
        manifest = {
            "engine": "annotation/2",
            "result_sha256": _digest(dict(status="COMPLETED", output=output,
                                          assertions=projected_claims)),
        }
        row = ("semantic-key", manifest, "COMPLETED", output,
               datetime.now(timezone.utc), None, None, None)
        result = query(_Connection(row, claims), "run-1")
        self.assertEqual(result["assertions"], projected_claims)

        tampered = ("semantic-key", manifest, "COMPLETED",
                    {"transcripts": [{"transcript_id": "ENST2"}]},
                    row[4], None, None, None)
        with self.assertRaisesRegex(ValueError, "integrity mismatch"):
            query(_Connection(tampered, claims), "run-1")

        changed_claims = [("rs1", "/0/colocated_variants/0", {"source_somatic_flag": 0})]
        with self.assertRaisesRegex(ValueError, "integrity mismatch"):
            query(_Connection(row, changed_claims), "run-1")

    def test_saved_artifact_rejects_metadata_drift(self):
        raw = b'[]'
        source = dict(provider="Ensembl", dataset="human/vep/region",
                      url="https://rest.ensembl.org/vep/human/region/1:2-2:1/G",
                      release="fixture.1", software="fixture", cache="UNKNOWN",
                      sha256=__import__("hashlib").sha256(raw).hexdigest())
        from annotation.engine import _digest
        run = {"manifest": {"source": source}, "artifact_id": _digest(source)}
        retrieved = datetime.now(timezone.utc)
        row = (retrieved, raw, "Ensembl", "human/vep/region", "fixture.1",
               source["url"], source["sha256"], {"commercial_use": "UNKNOWN"})
        with self.assertRaisesRegex(ValueError, "does not match"):
            saved_artifact(_Connection(None, artifact_row=row), run)


if __name__ == "__main__":
    unittest.main()
