#!/usr/bin/env python3
"""Check the catalog behaves the way Lab 02 needs it to.

The fresh copy must carry a TTL, and a price changed in the
database must show up once that TTL passes.

Run from the repo root:

    python labs/02-ttl-expiry/verify.py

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
    from shelflife import config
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

        first = client.get("/products/P-1001")
        check(
            "the first read shows the seed price",
            first.status_code == 200 and first.json()["price"] == 89.99,
            f"got {first.status_code} {first.text[:120]}",
        )
        ttl = fake.ttl("product:P-1001")
        check(
            "the fresh copy carries a TTL",
            0 < ttl <= config.DEFAULT_TTL_SECONDS,
            f"TTL is {ttl}",
        )
        check(
            "the stale copy outlives the fresh one",
            fake.ttl("product:P-1001:stale") > ttl,
            f"stale TTL is {fake.ttl('product:P-1001:stale')}",
        )

        # The database changes underneath the cache — the way
        # another service updating the price would. No
        # invalidation happens here; the TTL is the only thing
        # that can surface the new price.
        catalog.update_product("P-1001", price=109.99)
        stale_read = client.get("/products/P-1001")
        check(
            "the old price is still served before the TTL passes",
            stale_read.json()["price"] == 89.99,
            f"got {stale_read.json().get('price')}",
        )
        fake.advance_time(config.DEFAULT_TTL_SECONDS + 1)
        fresh_read = client.get("/products/P-1001")
        check(
            "the new price shows up after the TTL passes",
            fresh_read.status_code == 200
            and fresh_read.json()["price"] == 109.99,
            f"got {fresh_read.status_code} {fresh_read.text[:120]}",
        )

    if all(results):
        print("All checks passed.")
        return 0
    print(f"{results.count(False)} check(s) failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
