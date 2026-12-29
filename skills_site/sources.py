import json
import os
import re
import stat
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from .check import require, web


def safe_path(value):
    return bool(
        value
        and "\\" not in value
        and all(
            p and not p.startswith(".") and not any(ord(c) < 32 for c in p)
            for p in value.split("/")
        )
    )


def inventory(root):
    require(not root.is_symlink(), f"linked skill: {root.name}")
    entries = {}
    total = 0
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        st = p.lstat()
        require(safe_path(rel), f"invalid skill path: {rel}")
        if stat.S_ISDIR(st.st_mode):
            continue
        require(
            stat.S_ISREG(st.st_mode) and st.st_nlink == 1,
            f"expected regular file: {rel}",
        )
        total += st.st_size
        require(
            total <= 8 * 1024 * 1024 and len(entries) < 256,
            f"{root.name}: package exceeds limits",
        )
        entries[rel] = (p.read_bytes(), 0o755 if st.st_mode & 0o111 else 0o644)
    require("SKILL.md" in entries, f"{root}: SKILL.md missing")
    return entries


def sources(root):
    for p in sorted(root.iterdir()):
        if not p.name.startswith(".") and (p / "SKILL.md").is_file():
            yield p, p.name
    manifest = root / "plugins.json"
    if not manifest.exists():
        return
    doc = json.loads(manifest.read_bytes())
    require(
        doc.get("version") == "1" and set(doc) <= {"version", "skills", "$schema"},
        "expected plugins.json v1 without installation options",
    )
    for key, item in doc["skills"].items():
        require(
            isinstance(item, dict) and set(item) == {"source", "ref", "path"},
            f"{key}: expected source, ref, path",
        )
        url, ref, path = item["source"], item["ref"], item["path"]
        require(
            re.fullmatch("[0-9a-f]{40}", ref)
            and safe_path(path)
            and not path.startswith("-"),
            f"{key}: require commit and safe directory",
        )
        require(
            urlsplit(web(url)).scheme == "https" and not urlsplit(url).query,
            f"{key}: require HTTPS Git URL",
        )
        with TemporaryDirectory() as d:

            def git(*args):
                return subprocess.run(
                    [
                        "git",
                        "-c",
                        "core.hooksPath=/dev/null",
                        "-c",
                        "http.followRedirects=false",
                        *args,
                    ],
                    cwd=d,
                    env={
                        **os.environ,
                        "GIT_TERMINAL_PROMPT": "0",
                        "GIT_ALLOW_PROTOCOL": "https",
                    },
                    check=True,
                    timeout=100,
                    stdout=subprocess.PIPE,
                )

            git("init", "-q")
            git("fetch", "--no-tags", "--depth=1", url, ref)
            license_file = git("ls-tree", "--name-only", ref, "--", "LICENSE").stdout
            git(
                "checkout",
                ref,
                "--",
                f":(literal){path}",
                *(["LICENSE"] if license_file else []),
            )
            directory = Path(d) / path
            require(
                directory.resolve().is_relative_to(Path(d).resolve()),
                f"{key}: outside repository",
            )
            notice = Path(d) / "LICENSE"
            if license_file and not (directory / "LICENSE").exists():
                require(
                    not notice.is_symlink() and notice.is_file(),
                    "invalid upstream LICENSE",
                )
                notice.rename(directory / "LICENSE")
            yield directory, f"{url}@{ref}/{path}"
