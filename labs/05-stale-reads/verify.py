#!/usr/bin/env python3
"""Check the catalog behaves the way Lab 05 needs it to.

A cached product must serve stale while the database is
down, a never-cached product must fail honestly, and your
own write must be visible on the next read.

Run from the repo root:

    python labs/05-stale-reads/verify.py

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

        # Populate the cache, then let the fresh copy expire
        # so only the stale copy is left.
        client.get("/products/P-1001")
        fake.advance_time(config.DEFAULT_TTL_SECONDS + 1)

        resp = client.post("/admin/db-down")
        check(
            "the database goes down on request",
            resp.status_code == 200 and resp.json().get("database") == "down",
            f"got {resp.status_code} {resp.text[:120]}",
        )
        stale = client.get("/products/P-1001")
        check(
            "a cached product serves stale while the database is down",
            stale.status_code == 200
            and stale.headers.get("x-cache") == "STALE"
            and stale.json()["price"] == 89.99,
            f"got {stale.status_code} {stale.text[:120]}",
        )
        missing = client.get("/products/P-1002")
        check(
            "a never-cached product fails honestly while the database is down",
            missing.status_code == 503
            and missing.json().get("error", {}).get("code")
            == "database_unavailable",
            f"got {missing.status_code} {missing.text[:120]}",
        )
        resp = client.post("/admin/db-up")
        check(
            "the database comes back on request",
            resp.status_code == 200 and resp.json().get("database") == "up",
            f"got {resp.status_code} {resp.text[:120]}",
        )

        # Read-your-writes: your own write is visible on the
        # next read, because the write invalidated the copies.
        resp = client.put("/products/P-1001", json={"price": 129.99})
        check(
            "the update itself succeeds",
            resp.status_code == 200 and resp.json()["price"] == 129.99,
            f"got {resp.status_code} {resp.text[:120]}",
        )
        read = client.get("/products/P-1001")
        check(
            "your own write is visible on the next read",
            read.status_code == 200 and read.json()["price"] == 129.99,
            f"got {read.json().get('price') if read.status_code == 200 else read.text[:120]}",
        )

    if all(results):
        print("All checks passed.")
        return 0
    print(f"{results.count(False)} check(s) failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
