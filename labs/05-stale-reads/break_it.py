#!/usr/bin/env python3
"""Break the catalog the way Lab 05 describes: the stale
fallback is gone, so a database failure is a failure even
when a stale copy is sitting right there.

Run from the repo root:

    python labs/05-stale-reads/break_it.py

Put it back with fix_it.py in the same folder.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import apply_replacements, repo_root

REPLACEMENTS = [
    (
        "no-stale-fallback",
        "shelflife/reads.py",
        """def _serve_stale(cache, stale):
    \"\"\"Serve the stale copy, or raise when there is none.\"\"\"
    cached = cache.get(stale)
    if cached is not None:
        return json.loads(cached), "STALE"
    raise DatabaseError("the database is down and nothing is cached")""",
        """def _serve_stale(cache, stale):
    \"\"\"Serve the stale copy, or raise when there is none.\"\"\"
    raise DatabaseError("the database is down and nothing is cached")""",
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
