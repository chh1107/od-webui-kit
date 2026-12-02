#!/usr/bin/env python3
"""Build the od-webui-kit distribution from an Open Design checkout.

    python3 build.py                      # uses curation.toml, writes dist/
    python3 build.py --source ~/git/open-design --out /tmp/kit
    python3 build.py --install ~          # also copy the terminal tree into a home dir
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from odkit import curation, package  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", type=Path, default=HERE / "curation.toml")
    ap.add_argument("--source", type=Path, help="Open Design checkout (overrides curation.toml)")
    ap.add_argument("--out", type=Path, default=HERE / "dist")
    ap.add_argument("--install", type=Path, metavar="HOME",
                    help="after building, merge the terminal tree into this home directory")
    ap.add_argument("--strict", action="store_true", help="exit non-zero if the build produced warnings")
    args = ap.parse_args(argv)

    cur = curation.load(args.config, args.source.expanduser() if args.source else None)
    report = package.build(cur, args.out, glue_dir=HERE / "glue")

    print(f"Open Design commit : {report.source_commit or 'unknown'}")
    print(f"Skills             : {len(report.skills)}")
    print(f"Design systems     : {len(report.design_systems)}")
    print(f"Craft rules        : {len(report.craft)}")
    print(f"Terminal tree      : {args.out / cur.terminal_root}")
    print(f"Open WebUI zip     : {args.out / 'openwebui' / 'od-skills.zip'}")
    for w in report.warnings:
        print(f"warning: {w}")

    if args.install:
        home = args.install.expanduser()
        src = args.out / cur.terminal_root
        for top in (cur.skills_subdir, cur.od_subdir):
            target = home / top
            if top == cur.od_subdir and target.exists():
                shutil.rmtree(target)
            shutil.copytree(src / top, target, dirs_exist_ok=True)
        print(f"Installed into     : {home}")

    return 1 if (args.strict and report.warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
