import json
import shlex
import shutil
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import urlopen

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from .check import INDEX, require, validate, web

ROOT = Path(__file__).parent


def render(index, out, base, details=None, skm=False):
    base = web(base.rstrip("/") + "/")
    require(not urlsplit(base).query, "unexpected query in base URL")
    remote = str(index).startswith(("http://", "https://"))
    if remote:
        url = web(str(index))
        require(url.endswith("/" + INDEX), "use a discovery index URL")
        with urlopen(url, timeout=15) as response:
            require(web(response.geturl()) == url, "unexpected index redirect")
            raw = response.read(4 * 1024 * 1024 + 1)
    else:
        url = urljoin(base, INDEX)
        raw = Path(index).read_bytes()
    require(len(raw) <= 4 * 1024 * 1024, "index too large")
    rows = validate(json.loads(raw))
    source = url[: -len(INDEX)]
    out = Path(out)
    env = Environment(
        loader=FileSystemLoader(ROOT / "templates"),
        autoescape=True,
        undefined=StrictUndefined,
    )
    page = env.get_template("index.html")

    def write(rel, **context):
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page.render(base=base, source=source, rows=rows, **context))

    for row in rows:
        name = row["name"]
        download = web(urljoin(url, row["url"]))
        commands = {
            "npx": f"npx skills@1.13.0 add {shlex.quote(source)} --skill {name}"
        }
        if skm:
            commands["skm"] = f"skm add {name} --index {shlex.quote(source)}"
        write(
            f"skills/{name}/index.html",
            row=row,
            detail=(details or {}).get(name),
            download=download,
            commands=commands,
        )
    write("index.html", row=None)
    shutil.copytree(ROOT / "static", out / "assets", dirs_exist_ok=True)
