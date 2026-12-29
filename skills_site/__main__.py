import argparse
from pathlib import Path

from .build import build
from .check import INDEX, check
from .render import render


def main():
    args = argparse.ArgumentParser(prog="skills-site")
    commands = args.add_subparsers(dest="cmd", required=True)
    for cmd in ("build", "render", "check"):
        op = commands.add_parser(cmd)
        op.add_argument("--source" if cmd == "build" else "--index", required=True)
        if cmd != "check":
            op.add_argument("--out", required=True, type=Path)
            op.add_argument("--base-url", required=True)
            op.add_argument("--skm", action="store_true", help="include skm commands")
    opt = args.parse_args()
    if opt.cmd == "check":
        return check(opt.index)
    details = {}
    if opt.cmd == "build":
        details = build(opt.source, opt.out, opt.base_url)
        opt.index = opt.out / INDEX
    render(opt.index, opt.out, opt.base_url, details, opt.skm)


if __name__ == "__main__":
    main()
