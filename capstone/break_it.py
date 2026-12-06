#!/usr/bin/env python3
"""Break the catalog the way the capstone describes: flash
sale morning, five things wrong at once — one from each of
Labs 02, 03, 04, 05, and 06.

Run from the repo root:

    python capstone/break_it.py

Put it back with fix_it.py in the same folder.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "labs"))
from _common import apply_replacements, repo_root

REPLACEMENTS = [
    (
        "no-ttl",
        "shelflife/reads.py",
        "    cache.setex(key, config.DEFAULT_TTL_SECONDS, payload)",
        "    cache.set(key, payload)  # no TTL: this copy never expires",
    ),
    (
        "no-invalidation-on-update",
        "shelflife/api.py",
        """        if product is None:
            raise HTTPException(status_code=404, detail="Product not found")
        invalidate_catalog(app.state.cache, product_id)
        return product""",
        """        if product is None:
            raise HTTPException(status_code=404, detail="Product not found")
        return product""",
    ),
    (
        "no-lock",
        "shelflife/reads.py",
        '    acquired = cache.set(lock, b"1", nx=True, ex=config.LOCK_TTL_SECONDS)',
        '    acquired = True  # no lock: every reader goes straight to the database',
    ),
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
