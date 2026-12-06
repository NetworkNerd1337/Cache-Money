#!/usr/bin/env python3
"""Break the catalog the way Lab 03 describes: the write
endpoints stop invalidating, so the database changes and
the cache keeps serving the old copies.

Run from the repo root:

    python labs/03-invalidation/break_it.py

Put it back with fix_it.py in the same folder.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import apply_replacements, repo_root

REPLACEMENTS = [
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
        "no-invalidation-on-create",
        "shelflife/api.py",
        """        product = app.state.catalog.create_product(
            payload.name, payload.price, payload.stock, payload.category
        )
        invalidate_catalog(app.state.cache)
        return product""",
        """        product = app.state.catalog.create_product(
            payload.name, payload.price, payload.stock, payload.category
        )
        return product""",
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
