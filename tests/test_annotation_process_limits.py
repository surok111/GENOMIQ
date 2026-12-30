"""Bounded local VEP child-process execution."""
from pathlib import Path
import sys
import tempfile
import unittest

from annotation.local import ExecutionError, Local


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

    def test_timeout_kills_child(self):
        slow = Local(sys.executable, self.local.cache, self.local.fasta, timeout=0.1,
                     max_output_bytes=1024, max_stderr_bytes=512)
        with self.assertRaises(ExecutionError) as caught:
            slow._invoke([sys.executable, "-c", "import time; time.sleep(5)"])
        self.assertEqual(str(caught.exception), "local_timeout")


if __name__ == "__main__":
    unittest.main()
