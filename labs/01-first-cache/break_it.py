#!/usr/bin/env python3
"""Break the catalog the way Lab 01 describes: the read path
stops consulting the cache, so every request goes straight
to the database.

Run from the repo root:

    python labs/01-first-cache/break_it.py

Put it back with fix_it.py in the same folder.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import apply_replacements, repo_root

REPLACEMENTS = [
    (
        "no-cache-lookup",
        "shelflife/reads.py",
        """    fresh = cache.get(key)
    if fresh is not None:
        return json.loads(fresh), "HIT"
""",
        """    fresh = None  # the cache is never read: every request hits the database
""",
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
