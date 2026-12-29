import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_contract import BASE, INDEX, SAMPLE


class Action(unittest.TestCase):
    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            args = [
                sys.executable,
                "-m",
                "skills_site",
                "build",
                "--source",
                str(SAMPLE),
                "--out",
                str(out),
                "--base-url",
                BASE,
            ]
            self.assertNotEqual(
                subprocess.run(
                    args + ["--index", "bogus"], check=False, capture_output=True
                ).returncode,
                0,
            )
            self.assertFalse(out.exists())
            subprocess.run(args, check=True)
            for name in [
                INDEX,
                "index.html",
                "skills/hello/index.html",
                "assets/site.css",
            ]:
                self.assertTrue((out / name).is_file())
