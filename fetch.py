#!/usr/bin/env python3
"""Fetch third-party inputs pinned in curation.toml into vendor/.

[[upstream]] skill repositories (git, pinned commit) and [[font]] web fonts
(Fontsource npm packages, pinned version, integrity-checked).

    python3 fetch.py              # fetch everything that is missing or off-pin
    python3 fetch.py --check      # report status only, exit 1 if anything is missing
    python3 fetch.py --latest     # show newer upstream commits / font versions
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from odkit import curation, fonts, upstream  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", type=Path, default=HERE / "curation.toml")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--latest", action="store_true")
    args = ap.parse_args(argv)

    cur = curation.load(args.config)
    bad = 0
    for up in cur.upstreams.values():
        try:
            if args.check:
                st = upstream.status(up)
                bad += st != "ok"
                print(f"{up.name:18} {st:10} {up.path}")
            elif args.latest:
                new = upstream.latest(up)
                flag = "up to date" if new.startswith(up.commit) else f"newer: {new}"
                print(f"{up.name:18} pinned {up.commit[:10]}  {flag}")
            else:
                sha = upstream.fetch(up)
                print(f"{up.name:18} {sha[:10]}  {up.path}")
        except upstream.FetchError as exc:
            bad += 1
            print(f"{up.name:18} ERROR {exc}", file=sys.stderr)

    for font in cur.fonts.values():
        label = f"font:{font.id}"
        try:
            st = fonts.status(cur, font)
            if args.check:
                bad += st != "ok"
                print(f"{label:18} {st:10} {font.package}@{font.version}")
            elif args.latest:
                meta = fonts.latest(font)
                flag = "up to date" if meta == font.version else f"newer: {meta}"
                print(f"{label:18} pinned {font.version:10} {flag}")
            elif st != "ok":
                fonts.fetch(cur, font)
                print(f"{label:18} {font.version:10} {fonts.font_dir(cur, font)}")
            else:
                print(f"{label:18} {font.version:10} (cached)")
        except fonts.FontError as exc:
            bad += 1
            print(f"{label:18} ERROR {exc}", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
