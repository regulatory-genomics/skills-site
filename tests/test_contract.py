import hashlib
import json
import tarfile
import tempfile
import unittest
from pathlib import Path

from skills_site.build import build
from skills_site.check import check

SAMPLE = Path(__file__).parent / "fixtures"
INDEX = ".well-known/agent-skills/index.json"
BASE = "https://example.org/lab/"


class Contract(unittest.TestCase):
    def test_interop(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "dist"
            build(SAMPLE, out, BASE)
            index = out / INDEX
            data = json.loads(index.read_text())
            self.assertIn("0.2.0", data["$schema"])
            (item,) = data["skills"]
            self.assertEqual(item["name"], "hello")
            self.assertEqual(item["type"], "archive")
            blob = index.parent / item["url"]
            self.assertEqual(
                item["digest"],
                "sha256:" + hashlib.sha256(blob.read_bytes()).hexdigest(),
            )
            with tarfile.open(blob) as archive:
                self.assertEqual(
                    archive.extractfile("references/example.md").read(),
                    (SAMPLE / "hello/references/example.md").read_bytes(),
                )
            check(index)
            blob.write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "digest"):
                check(index)
            item["type"] = "skill-md"
            raw = (SAMPLE / "hello/SKILL.md").read_bytes()
            blob.write_bytes(raw)
            item["digest"] = "sha256:" + hashlib.sha256(raw).hexdigest()
            index.write_text(json.dumps(data))
            check(index)
