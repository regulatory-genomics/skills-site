import tempfile
import unittest
from pathlib import Path

from test_contract import BASE, SAMPLE

from skills_site.build import build


class PathChecks(unittest.TestCase):
    def test_protect_non_generated_directory(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "site"
            out.mkdir()
            (out / "notes.md").write_text("mine")
            with self.assertRaises(ValueError):
                build(SAMPLE, out, BASE)
            self.assertEqual((out / "notes.md").read_text(), "mine")

    def test_duplicate_id(self):
        from unittest.mock import patch

        with (
            tempfile.TemporaryDirectory() as d,
            patch(
                "skills_site.build.sources",
                return_value=[
                    (SAMPLE / "hello", "first"),
                    (SAMPLE / "hello", "second"),
                ],
            ),
            self.assertRaisesRegex(ValueError, "duplicate hello"),
        ):
            build(SAMPLE, Path(d) / "site", BASE)
