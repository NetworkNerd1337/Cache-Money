#!/usr/bin/env python3
"""Break the catalog the way Lab 06 describes: the eviction
policy becomes noeviction, so a full cache refuses new
writes instead of evicting the cold keys.

Run from the repo root:

    python labs/06-eviction-memory/break_it.py

Put it back with fix_it.py in the same folder.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import apply_replacements, repo_root

REPLACEMENTS = [
    (
        "noeviction",
        "shelflife/config.py",
        'REDIS_MAXMEMORY_POLICY = "allkeys-lru"',
        'REDIS_MAXMEMORY_POLICY = "noeviction"',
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
