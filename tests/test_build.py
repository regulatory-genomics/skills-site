import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_contract import BASE, INDEX, SAMPLE

from skills_site.build import build


class Build(unittest.TestCase):
    def test_git_source_includes_upstream_license(self):
        from unittest.mock import patch

        from skills_site.sources import sources

        def fetch(args, **kwargs):
            if "checkout" in args:
                repo = Path(kwargs["cwd"])
                shutil.copytree(SAMPLE / "hello", repo / "skills/hello")
                if "LICENSE" in str(args):
                    (repo / "LICENSE").write_text("upstream license")
            return subprocess.CompletedProcess(args, 0, stdout=b"LICENSE\0")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            entry = {
                "source": "https://example.org/hello.git",
                "ref": "a" * 40,
                "path": "skills/hello",
            }
            (root / "plugins.json").write_text(
                json.dumps({"version": "1", "skills": {"hello": entry}})
            )
            with patch("skills_site.sources.subprocess.run", side_effect=fetch):
                for directory, _ in sources(root):
                    self.assertEqual(
                        (directory / "LICENSE").read_text(), "upstream license"
                    )

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.out = Path(d.name) / "dist"
        self.src = shutil.copytree(SAMPLE, Path(d.name) / "src")

    def test_repeatable(self):
        build(self.src, self.out, BASE)
        a = (self.out / INDEX).read_bytes()
        doc = self.src / "hello/references/example.md"
        os.utime(doc, (100, 100))
        build(self.src, self.out, BASE)
        self.assertEqual(a, (self.out / INDEX).read_bytes())
        doc.write_text("changed")
        build(self.src, self.out, BASE)
        self.assertNotEqual(a, (self.out / INDEX).read_bytes())

    def test_limits(self):
        link = self.src / "hello/link"
        link.symlink_to("../outside")
        with self.assertRaises(ValueError):
            build(self.src, self.out, BASE)
        link.unlink()
        link.write_bytes(bytes(8388609))
        with self.assertRaises(ValueError):
            build(self.src, self.out, BASE)

    def test_bad_input_does_not_replace_site(self):
        build(self.src, self.out, BASE)
        before = (self.out / INDEX).read_bytes()
        (self.src / "plugins.json").write_text(
            json.dumps(
                {
                    "version": "1",
                    "skills": {
                        "bad": {
                            "source": "https://example.org/example.git",
                            "ref": "main",
                            "path": "../x",
                        }
                    },
                }
            )
        )
        with self.assertRaises(ValueError):
            build(self.src, self.out, BASE)
        self.assertEqual(before, (self.out / INDEX).read_bytes())
