"""Ensembl REST adapter transport and release-pinning tests; no network required."""
from datetime import timezone
from types import SimpleNamespace
import json
import unittest
from unittest.mock import MagicMock, patch

import requests

from annotation import vep


class RemoteVepTest(unittest.TestCase):
    def setUp(self):
        self.edit = SimpleNamespace(
            reference=SimpleNamespace(assembly="GRCh38", contig="chr1"),
            start=2, end=3, ref="C", alt="G",
        )
        self.payload = [{"assembly_name": "GRCh38", "seq_region_name": "1",
                         "start": 3, "end": 3, "strand": 1,
                         "allele_string": "C/G", "transcript_consequences": [],
                         "colocated_variants": []}]

    def response(self, *, data=None, content=b"", redirect=False):
        return SimpleNamespace(
            is_redirect=redirect,
            content=content,
            json=lambda: data,
            raise_for_status=lambda: None,
        )

    def session(self, responses):
        session = MagicMock()
        session.__enter__.return_value = session
        session.get.side_effect = responses
        return session

    def versions(self, release=116):
        return [
            self.response(data={"releases": [release]}),
            self.response(data={"release": release}),
        ]

    def test_fetch_pins_release_and_preserves_raw_response(self):
        raw = json.dumps(self.payload).encode()
        session = self.session([
            *self.versions(), self.response(content=raw), *self.versions(),
        ])
        with patch("annotation.vep.requests.Session", return_value=session):
            artifact = vep.fetch(self.edit)

        self.assertEqual(artifact.release, "116")
        self.assertEqual(artifact.software, "116")
        self.assertEqual(artifact.raw, raw)
        self.assertEqual(artifact.dataset, "human/vep/region")
        self.assertEqual(artifact.cache, "UNKNOWN")
        self.assertIsNotNone(artifact.retrieved_at.tzinfo)
        self.assertEqual(session.get.call_count, 5)
        for call in session.get.call_args_list:
            self.assertEqual(call.kwargs["timeout"], (5, 40))
            self.assertFalse(call.kwargs["allow_redirects"])

    def test_fetch_rejects_release_change_during_request(self):
        session = self.session([
            *self.versions(116), self.response(content=b"[]"), *self.versions(117),
        ])
        with patch("annotation.vep.requests.Session", return_value=session):
            with self.assertRaisesRegex(vep.Mismatch, "release_changed"):
                vep.fetch(self.edit)

    def test_fetch_rejects_redirects(self):
        session = self.session([
            *self.versions(), self.response(redirect=True),
        ])
        with patch("annotation.vep.requests.Session", return_value=session):
            with self.assertRaisesRegex(vep.Mismatch, "unexpected_redirect"):
                vep.fetch(self.edit)

    def test_unsupported_assembly_fails_before_network(self):
        edit = SimpleNamespace(
            reference=SimpleNamespace(assembly="GRCh37", contig="1"),
            start=1, end=2, ref="A", alt="T",
        )
        with patch("annotation.vep.requests.Session") as factory:
            with self.assertRaisesRegex(vep.Mismatch, "unsupported_reference"):
                vep.fetch(edit)
        factory.assert_not_called()


if __name__ == "__main__":
    unittest.main()
