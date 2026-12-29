import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

SCHEMA = "https://schemas.agentskills.io/discovery/0.2.0/schema.json"
INDEX = ".well-known/agent-skills/index.json"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def valid_name(name):
    return (
        isinstance(name, str)
        and len(name) <= 64
        and re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", name)
    )


def web(url):
    parsed = urlsplit(url)
    require(
        parsed.hostname
        and not parsed.username
        and not parsed.password
        and not parsed.fragment
        and (
            parsed.scheme == "https"
            or (
                parsed.scheme == "http"
                and parsed.hostname in ("localhost", "127.0.0.1", "::1")
            )
        ),
        "expected HTTPS or loopback URL",
    )
    return url


def validate(data):
    require(
        data.get("$schema") == SCHEMA and isinstance(data.get("skills"), list),
        "unsupported discovery document",
    )
    seen = set()
    for row in data["skills"]:
        name = row["name"]
        require(
            valid_name(name) and name not in seen, f"invalid or duplicate id: {name}"
        )
        seen.add(name)
        require(
            row["type"] in ("archive", "skill-md")
            and row["description"].strip()
            and row["url"],
            f"{name}: invalid discovery record",
        )
        require(
            re.fullmatch("sha256:[0-9a-f]{64}", row["digest"]),
            f"{name}: invalid digest",
        )
    return data["skills"]


def check(index):
    index = Path(index)
    for item in validate(json.loads(index.read_bytes())):
        blob = (index.parent / item["url"]).resolve()
        require(blob.is_relative_to(index.parent.resolve()), "expected local blob")
        require(
            "sha256:" + hashlib.sha256(blob.read_bytes()).hexdigest() == item["digest"],
            f"{item['name']}: digest mismatch",
        )
