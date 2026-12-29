import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from test_contract import BASE, INDEX, SAMPLE

from skills_site.build import build


class Build(unittest.TestCase):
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
