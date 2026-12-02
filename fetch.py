#!/usr/bin/env python3
"""Fetch the third-party skill repositories listed under [[upstream]] in curation.toml.

    python3 fetch.py              # clone/check out every pinned commit into vendor/
    python3 fetch.py --check      # report status only, exit 1 if anything is missing
    python3 fetch.py --latest     # show the newest upstream commit next to the pin
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from odkit import curation, upstream  # noqa: E402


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
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
