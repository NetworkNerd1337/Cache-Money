#!/usr/bin/env python3
"""Check the catalog behaves the way Lab 01 needs it to.

Two reads of the same product must hit the database once:
the second read is a cache hit. The product must be sitting
in the cache afterwards.

Run from the repo root:

    python labs/01-first-cache/verify.py

Exit code 0 means every check passed.
"""

import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    sys.path.insert(0, str(args.root))

    from fastapi.testclient import TestClient

    from shelflife import cache as cache_module
    from shelflife.api import create_app
    from shelflife.store import Catalog

    results: list[bool] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append(ok)
        line = f"[{'PASS' if ok else 'FAIL'}] {name}"
        if detail and not ok:
            line += f" — {detail}"
        print(line)

    with tempfile.TemporaryDirectory() as tmp:
        catalog = Catalog(Path(tmp) / "shelflife.db")
        catalog.init_db()
        catalog.latency_ms = 0
        fake = cache_module.FakeCache()
        client = TestClient(create_app(cache=fake, catalog=catalog))

        catalog.reset_counters()
        first = client.get("/products/P-1001")
        second = client.get("/products/P-1001")
        check(
            "the first read misses and the second hits",
            first.headers.get("x-cache") == "MISS"
            and second.headers.get("x-cache") == "HIT",
            f"got {first.headers.get('x-cache')} then "
            f"{second.headers.get('x-cache')}",
        )
        check(
            "two reads of one product hit the database once",
            catalog.query_count == 1,
            f"database was hit {catalog.query_count} time(s)",
        )
        check(
            "the product is sitting in the cache afterwards",
            fake.exists("product:P-1001") == 1,
            "product:P-1001 is not in the cache",
        )

        catalog.reset_counters()
        client.get("/products")
        client.get("/products")
        check(
            "two reads of the list hit the database once",
            catalog.query_count == 1,
            f"database was hit {catalog.query_count} time(s)",
        )
        check(
            "the cache recorded hits",
            fake.info()["keyspace_hits"] >= 2,
            f"hits: {fake.info()['keyspace_hits']}",
        )

    if all(results):
        print("All checks passed.")
        return 0
    print(f"{results.count(False)} check(s) failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
