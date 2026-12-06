#!/usr/bin/env python3
"""Break the catalog the way Lab 02 describes: the fresh copy
is written with no TTL, so it never expires and the price
change never shows up.

Run from the repo root:

    python labs/02-ttl-expiry/break_it.py

Put it back with fix_it.py in the same folder.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import apply_replacements, repo_root

REPLACEMENTS = [
    (
        "no-ttl",
        "shelflife/reads.py",
        "    cache.setex(key, config.DEFAULT_TTL_SECONDS, payload)",
        "    cache.set(key, payload)  # no TTL: this copy never expires",
    ),
]


def apply(direction: str, root: Path, names: list[str] | None = None) -> None:
    apply_replacements(root, REPLACEMENTS, direction, names)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=repo_root())
    parser.add_argument("--names", nargs="*", default=None)
    args = parser.parse_args()
    apply("break", args.root, args.names)


if __name__ == "__main__":
    main()
