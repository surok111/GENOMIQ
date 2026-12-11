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
