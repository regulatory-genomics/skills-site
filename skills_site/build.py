import gzip
import hashlib
import io
import json
import tarfile
import tempfile
from pathlib import Path

import yaml

from .check import INDEX, SCHEMA, check, require, valid_name, web
from .sources import inventory, sources


def archive(files):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for name, (data, mode) in sorted(files.items()):
            info = tarfile.TarInfo(name)
            info.size, info.mode = len(data), mode
            tar.addfile(info, io.BytesIO(data))
    return gzip.compress(buf.getvalue(), compresslevel=9, mtime=0)


def build(source, out, base):
    source, out = Path(source).resolve(), Path(out).absolute()
    require(
        not out.is_symlink() and not source.is_relative_to(out.resolve()),
        "output conflicts with source",
    )
    require(
        not out.exists() or not any(out.iterdir()) or (out / INDEX).is_file(),
        "output must be empty or a previously generated site",
    )
    web(base)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "new"
        index = stage / INDEX
        blobs = index.parent / "blobs"
        blobs.mkdir(parents=True)
        rows, details = [], {}
        for folder, origin in sources(source):
            name = folder.name
            require(valid_name(name), f"invalid directory: {name}")
            if name in details:
                raise ValueError(
                    f"duplicate {name}: {details[name]['origin']} and {origin}"
                )
            files = inventory(folder)
            text = files["SKILL.md"][0].decode().replace("\r\n", "\n")
            require(
                text.startswith("---\n") and "\n---\n" in text,
                f"{name}: missing front matter",
            )
            front, body = text[4:].split("\n---\n", 1)
            meta = yaml.safe_load(front)
            require(
                isinstance(meta, dict)
                and meta.get("name") == name
                and isinstance(meta.get("description"), str)
                and 0 < len(meta["description"].strip()) <= 1024,
                f"{name}: check name and description",
            )
            if name == "skm" and "references/index.json" in files:
                files["references/index.json"] = (
                    json.dumps({"index": base.rstrip("/") + "/"}).encode(),
                    0o644,
                )
            data = archive(files)
            digest = hashlib.sha256(data).hexdigest()
            (blobs / f"{digest}.tar.gz").write_bytes(data)
            rows.append(
                {
                    "name": name,
                    "description": meta["description"].strip(),
                    "type": "archive",
                    "url": f"./blobs/{digest}.tar.gz",
                    "digest": "sha256:" + digest,
                }
            )
            details[name] = {
                "origin": origin,
                "body": body.strip(),
                "files": sorted(files),
                "license": meta.get("license"),
                "example": files.get("references/example-prompt.txt", (b"", 0))[
                    0
                ].decode(),
            }
        index.write_text(
            json.dumps(
                {"$schema": SCHEMA, "skills": sorted(rows, key=lambda r: r["name"])},
                indent=2,
                ensure_ascii=False,
            )
            + "\n"
        )
        check(index)
        backup = Path(temp) / "previous"
        if out.exists():
            out.rename(backup)
        try:
            stage.rename(out)
        except OSError:
            if backup.exists():
                backup.rename(out)
            raise
        return details
