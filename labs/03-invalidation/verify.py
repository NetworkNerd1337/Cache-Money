#!/usr/bin/env python3
"""Check the catalog behaves the way Lab 03 needs it to.

A price updated through the API must show up on the next
product read and the next list read, and a newly created
product must appear in the list.

Run from the repo root:

    python labs/03-invalidation/verify.py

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

        # Populate both copies: the product and the list.
        client.get("/products/P-1001")
        client.get("/products")

        resp = client.put("/products/P-1001", json={"price": 119.99})
        check(
            "the update itself succeeds",
            resp.status_code == 200 and resp.json()["price"] == 119.99,
            f"got {resp.status_code} {resp.text[:120]}",
        )
        read = client.get("/products/P-1001")
        check(
            "the next product read shows the new price",
            read.status_code == 200 and read.json()["price"] == 119.99,
            f"got {read.json().get('price') if read.status_code == 200 else read.text[:120]}",
        )
        check(
            "the product read missed the cache (the copy was gone)",
            read.headers.get("x-cache") == "MISS",
            f"X-Cache was {read.headers.get('x-cache')}",
        )
        listing = client.get("/products")
        prices = [p["price"] for p in listing.json() if p["id"] == "P-1001"]
        check(
            "the next list read shows the new price",
            prices == [119.99],
            f"list shows {prices}",
        )

        resp = client.post(
            "/products",
            json={
                "name": "Widget",
                "price": 9.99,
                "stock": 5,
                "category": "toys",
            },
        )
        check(
            "creating a product returns 201",
            resp.status_code == 201,
            f"got {resp.status_code} {resp.text[:120]}",
        )
        listing = client.get("/products")
        ids = [p["id"] for p in listing.json()]
        check(
            "the new product appears in the list",
            "P-1009" in ids,
            f"list has {ids}",
        )

    if all(results):
        print("All checks passed.")
        return 0
    print(f"{results.count(False)} check(s) failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
