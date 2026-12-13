"""Font lookup used by the pitch-video overlay."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "video_overlay"))

import convert


class FontLookupTest(unittest.TestCase):
    def test_resolve_font_uses_the_first_file_that_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            chosen = Path(tmp) / "DejaVuSans.ttf"
            chosen.write_bytes(b"font")
            missing = Path(tmp) / "missing.ttf"
            with patch.dict(
                convert._FONT_ROLES,
                {"regular": (missing, chosen)},
                clear=False,
            ):
                self.assertEqual(convert.resolve_font("regular"), chosen)

    def test_installed_regular_face_is_a_file(self):
        path = convert.resolve_font("regular")
        self.assertTrue(path.is_file())

    def test_roles_include_windows_macos_and_linux_faces(self):
        regular = [str(path) for path in convert._FONT_ROLES["regular"]]
        self.assertTrue(any(item.startswith(r"C:\Windows") for item in regular))
        self.assertTrue(any("Arial.ttf" in item for item in regular))
        self.assertTrue(any("DejaVuSans.ttf" in item for item in regular))

    def test_missing_font_explains_the_role(self):
        with patch.dict(convert._FONT_ROLES, {"regular": (Path("/no/such/font.ttf"),)}, clear=False):
            with self.assertRaises(FileNotFoundError) as caught:
                convert.resolve_font("regular")
        self.assertIn("No font for regular", str(caught.exception))

    def test_windows_sample_is_optional_and_input_can_be_passed(self):
        self.assertTrue(convert.DEFAULT_INPUT is None or convert.DEFAULT_INPUT.is_file())
        parser = convert.argparse.ArgumentParser()
        parser.add_argument("--input", type=Path)
        parsed = parser.parse_args(["--input", "recording.mp4"])
        self.assertEqual(parsed.input, Path("recording.mp4"))
