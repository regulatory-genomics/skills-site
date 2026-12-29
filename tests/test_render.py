import json
import tempfile
import unittest
from pathlib import Path

from test_contract import BASE

from skills_site.render import render


class Render(unittest.TestCase):
    def test_external(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            index = Path(tmp) / "index.json"
            index.write_text(
                json.dumps(
                    {
                        "$schema": "https://schemas.agentskills.io/discovery/0.2.0/schema.json",
                        "skills": [
                            {
                                "type": "archive",
                                "name": "hello",
                                "url": "./hello.tar.gz",
                                "description": "<script>alert(1)</script>",
                                "digest": "sha256:" + "a" * 64,
                            }
                        ],
                    }
                )
            )
            render(index, out, BASE)
            for name in ["index.html", "skills/hello/index.html"]:
                html = (out / name).read_text()
                self.assertNotIn("<script>alert", html)
                self.assertIn("/lab/", html)
                self.assertIn("hello", html)
