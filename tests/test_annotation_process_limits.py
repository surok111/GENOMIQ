"""Bounded local VEP child-process execution."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import requests

from annotation.local import ExecutionError, Local
from annotation import vep


class LocalProcessLimitTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        root = Path(self.folder.name)
        self.local = Local(sys.executable, root, root / "reference.fa", timeout=2,
                           max_output_bytes=1024, max_stderr_bytes=512)

    def test_small_output_is_preserved_byte_exactly(self):
        result, _ = self.local._invoke(
            [sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'abc'); sys.stderr.write('ok')"]
        )
        self.assertEqual(result.stdout, b"abc")
        self.assertEqual(result.stderr, b"ok")

    def test_success_diagnostics_are_truncated_with_total_size_retained(self):
        bounded = Local(sys.executable, self.local.cache, self.local.fasta, timeout=2,
                        max_output_bytes=1024, max_stderr_bytes=8192)
        result, _ = bounded._invoke(
            [sys.executable, "-c", "import sys; sys.stderr.write('x'*6000)"]
        )
        self.assertEqual(len(result.stderr), 4097)
        self.assertEqual(result.stderr_size, 6000)

    def test_stdout_limit_is_enforced(self):
        with self.assertRaises(ExecutionError) as caught:
            self.local._invoke([sys.executable, "-c", "import sys; sys.stdout.write('x'*1000000)"])
        self.assertEqual(str(caught.exception), "local_output_limit")
        self.assertGreater(caught.exception.metadata["stdout_bytes"], 1024)

    def test_stderr_limit_is_enforced(self):
        with self.assertRaises(ExecutionError) as caught:
            self.local._invoke([sys.executable, "-c", "import sys; sys.stderr.write('x'*1000000)"])
        self.assertEqual(str(caught.exception), "local_output_limit")
        self.assertGreater(caught.exception.metadata["stderr_bytes"], 512)

    def test_remote_response_content_length_limit(self):
        def reply(body, headers=None):
            response = requests.Response()
            response.status_code = 200
            response._content = body
            response._content_consumed = True
            response.headers.update(headers or {})
            return response

        responses = [
            reply(b'{"releases":[116]}'),
            reply(b'{"release":116}'),
            reply(b"", {"Content-Length": str(vep.MAX_RESPONSE_BYTES + 1)}),
        ]
        with patch("requests.Session.get", side_effect=responses):
            with self.assertRaisesRegex(vep.Mismatch, "provider_response_too_large"):
                vep._request("https://rest.ensembl.org/fixture")

    def test_remote_streaming_body_limit_without_content_length(self):
        class Raw:
            def stream(self, chunk_size, decode_content=True):
                yield b"01234567890"

            def close(self):
                pass

        def reply(body):
            response = requests.Response()
            response.status_code = 200
            response._content = body
            response._content_consumed = True
            return response

        oversized = requests.Response()
        oversized.status_code = 200
        oversized.raw = Raw()
        responses = [reply(b'{"releases":[116]}'), reply(b'{"release":116}'), oversized]
        with patch.object(vep, "MAX_RESPONSE_BYTES", 10), patch("requests.Session.get", side_effect=responses):
            with self.assertRaisesRegex(vep.Mismatch, "provider_response_too_large"):
                vep._request("https://rest.ensembl.org/fixture")

    def test_timeout_kills_child(self):
        slow = Local(sys.executable, self.local.cache, self.local.fasta, timeout=0.1,
                     max_output_bytes=1024, max_stderr_bytes=512)
        with self.assertRaises(ExecutionError) as caught:
            slow._invoke([sys.executable, "-c", "import time; time.sleep(5)"])
        self.assertEqual(str(caught.exception), "local_timeout")


if __name__ == "__main__":
    unittest.main()
