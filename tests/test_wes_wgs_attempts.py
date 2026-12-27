"""P3-02 immutable attempt history and replay tests."""

import json
import sys
import unittest
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tests.test_wes_wgs_sequence_normalize import Reference
from wes_wgs_ingest.attempts import Attempt, AttemptHistory
from wes_wgs_ingest.edit import Diagnostic, NormalizationStatus as Status, ReasonCode, SourceAllele, SourceLocator
from wes_wgs_ingest.identity import RequestConflict, RequestFingerprintInput


def fixture():
    reader = Reference("ACGT")
    source = SourceAllele(SourceLocator("artifact", "parser", "record", "allele", 1),
                          "GRCh38", "chr1", 2, "C", "G")
    request = RequestFingerprintInput("analysis", "extract", source, reader.ctx, "validation",
                                      "GN-edit/1", "sequence-normalize/1", "normalize")
    outcome = reader.run(source.to_edit(reader.ctx), source=source)
    return request, outcome


class AttemptHistoryTest(unittest.TestCase):
    def test_retry_preserves_failed_attempt_and_replay(self):
        request, success = fixture()
        failure = replace(success, status=Status.FAILED, result_edit=None, trace=(),
                          reasons=(Diagnostic(ReasonCode.INVARIANT_VIOLATION),))
        first = Attempt("attempt1", "request1", request, failure)
        history = AttemptHistory().append(first)
        second = Attempt("attempt2", "request2", request, success, retry_of="attempt1")
        updated = history.append(second)
        self.assertEqual(history.attempts, (first,))
        self.assertEqual(updated.replay("request1", request), first)
        self.assertEqual(updated.replay("request2", request), second)
        self.assertEqual(updated.replay("request1", request).outcome.status, Status.FAILED)
        self.assertIsNone(updated.replay("unknown", request))
        with self.assertRaises(RequestConflict):
            updated.replay("request1", replace(request, validation_id=None))

    def test_immutable_nested_state_and_round_trip(self):
        request, outcome = fixture()
        attempt = Attempt("attempt", "request", request, outcome)
        history = AttemptHistory((attempt,))
        with self.assertRaises(FrozenInstanceError):
            attempt.outcome.source.alt = "T"
        with self.assertRaises(FrozenInstanceError):
            history.attempts = ()
        restored = AttemptHistory.from_json(history.to_json())
        self.assertEqual(restored, history)
        self.assertEqual(restored.to_json(), history.to_json())
        self.assertEqual(restored.attempts[0].outcome.trace, outcome.trace)

    def test_identity_lineage_and_duplicate_guards(self):
        request, outcome = fixture()
        first = Attempt("attempt", "request", request, outcome)
        for action in (
            lambda: Attempt("request", "request", request, outcome),
            lambda: Attempt("genomiq:edit1:sha256:abc", "request", request, outcome),
            lambda: replace(first, request=replace(request, validation_id=None)),
            lambda: AttemptHistory((first, first)),
            lambda: AttemptHistory((replace(first, retry_of="missing"),)),
            lambda: AttemptHistory((first, replace(first, attempt_id="second"))),
        ):
            with self.assertRaises(ValueError):
                action()
        other = replace(request, operation="other")
        other_outcome = replace(outcome, algorithm_version=outcome.algorithm_version)
        with self.assertRaises(RequestConflict):
            AttemptHistory((first, Attempt("second", "request2", other, other_outcome, "attempt")))

    def test_invalid_serialized_history_rejected(self):
        request, outcome = fixture()
        history = AttemptHistory((Attempt("attempt", "request", request, outcome),))
        data = json.loads(history.to_json())
        data["attempts"][0]["request"]["validation_id"] = None
        with self.assertRaises(ValueError):
            AttemptHistory.from_json(json.dumps(data))
        data = json.loads(history.to_json())
        del data["attempts"][0]["retry_of"]
        with self.assertRaises(ValueError):
            AttemptHistory.from_json(json.dumps(data))
        for text in ('{"schema":"bad","attempts":[]}', '{"schema":"x","schema":"y","attempts":[]}'):
            with self.assertRaises(ValueError):
                AttemptHistory.from_json(text)
