#!/usr/bin/env python3
"""Check the catalog behaves the way the capstone needs it
to.

Flash sale morning, five bugs: the sale price never shows,
the update does not invalidate, the hot key stampedes, a
database blip takes the storefront down, and the full cache
refuses writes. Every group of checks below is one bug.

Run from the repo root:

    python capstone/verify.py

Exit code 0 means every check passed.
"""

import argparse
import json
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    sys.path.insert(0, str(args.root))

    import yaml
    from fastapi.testclient import TestClient
    from redis.exceptions import ResponseError

    from shelflife import cache as cache_module
    from shelflife import config, reads
    from shelflife.api import create_app
    from shelflife.store import Catalog

    results: list[bool] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append(ok)
        line = f"[{'PASS' if ok else 'FAIL'}] {name}"
        if detail and not ok:
            line += f" — {detail}"
        print(line)

    def fresh_setup(tmp: Path, name: str):
        """A throwaway catalog, cache, and API client."""
        catalog = Catalog(tmp / name / "shelflife.db")
        catalog.init_db()
        catalog.latency_ms = 0
        fake = cache_module.FakeCache()
        return catalog, fake, TestClient(create_app(cache=fake, catalog=catalog))

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)

        # Bug 1 (Lab 02): the sale price never shows.
        catalog, fake, client = fresh_setup(tmp, "ttl")
        client.get("/products/P-1001")
        check(
            "[ttl] the fresh copy carries a TTL",
            0 < fake.ttl("product:P-1001") <= config.DEFAULT_TTL_SECONDS,
            f"TTL is {fake.ttl('product:P-1001')}",
        )
        catalog.update_product("P-1001", price=59.99)
        fake.advance_time(config.DEFAULT_TTL_SECONDS + 1)
        read = client.get("/products/P-1001")
        check(
            "[ttl] the sale price shows up after the TTL passes",
            read.status_code == 200 and read.json()["price"] == 59.99,
            f"got {read.json().get('price') if read.status_code == 200 else read.text[:120]}",
        )

        # Bug 2 (Lab 03): the update does not invalidate.
        catalog, fake, client = fresh_setup(tmp, "invalidation")
        client.get("/products/P-1002")
        client.get("/products")
        resp = client.put("/products/P-1002", json={"price": 7.99})
        check(
            "[invalidation] the update itself succeeds",
            resp.status_code == 200 and resp.json()["price"] == 7.99,
            f"got {resp.status_code} {resp.text[:120]}",
        )
        read = client.get("/products/P-1002")
        check(
            "[invalidation] the next product read shows the new price",
            read.status_code == 200 and read.json()["price"] == 7.99,
            f"got {read.json().get('price') if read.status_code == 200 else read.text[:120]}",
        )
        listing = client.get("/products")
        prices = [p["price"] for p in listing.json() if p["id"] == "P-1002"]
        check(
            "[invalidation] the next list read shows the new price",
            prices == [7.99],
            f"list shows {prices}",
        )

        # Bug 3 (Lab 04): the hot key stampedes.
        catalog, fake, client = fresh_setup(tmp, "stampede")
        catalog.latency_ms = 50  # the race needs a slow query to be real
        reads.get_product_cached(catalog, fake, "P-1001")
        fake.delete(cache_module.product_key("P-1001"))
        catalog.reset_counters()
        barrier = threading.Barrier(10)
        outcomes: list = []
        errors: list = []

        def read_once() -> None:
            try:
                barrier.wait(timeout=10)
                product, source = reads.get_product_cached(
                    catalog, fake, "P-1001"
                )
                outcomes.append((product["price"] if product else None, source))
            except Exception as exc:  # noqa: BLE001 - record and report
                errors.append(exc)

        threads = [threading.Thread(target=read_once) for _ in range(10)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)
        check(
            "[stampede] ten simultaneous reads hit the database once",
            not errors and catalog.query_count <= 2,
            f"errors: {errors[:1]}, database hit {catalog.query_count} time(s)",
        )
        check(
            "[stampede] every reader got the right price",
            len(outcomes) == 10
            and all(price == 89.99 for price, _ in outcomes),
            f"prices: {sorted({price for price, _ in outcomes})}",
        )

        # Bug 4 (Lab 05): a database blip takes the storefront down.
        catalog, fake, client = fresh_setup(tmp, "stale")
        client.get("/products/P-1003")
        fake.advance_time(config.DEFAULT_TTL_SECONDS + 1)
        client.post("/admin/db-down")
        stale = client.get("/products/P-1003")
        check(
            "[stale] a cached product serves stale while the database is down",
            stale.status_code == 200
            and stale.headers.get("x-cache") == "STALE"
            and stale.json()["price"] == 45.0,
            f"got {stale.status_code} {stale.text[:120]}",
        )
        missing = client.get("/products/P-1004")
        check(
            "[stale] a never-cached product fails honestly",
            missing.status_code == 503,
            f"got {missing.status_code} {missing.text[:120]}",
        )
        client.post("/admin/db-up")

        # Bug 5 (Lab 06): the full cache refuses writes.
        catalog, fake, client = fresh_setup(tmp, "eviction")
        check(
            "[eviction] the configured policy is allkeys-lru",
            config.REDIS_MAXMEMORY_POLICY == "allkeys-lru",
            f"policy is {config.REDIS_MAXMEMORY_POLICY}",
        )
        compose = yaml.safe_load((args.root / "docker-compose.yml").read_text())
        command = compose.get("services", {}).get("redis", {}).get("command", [])
        check(
            "[eviction] the Compose file agrees on the policy",
            "--maxmemory-policy" in command
            and config.REDIS_MAXMEMORY_POLICY in command,
            f"command: {command}",
        )
        products = catalog.list_products()
        small = cache_module.FakeCache(
            maxmemory_bytes=1200, policy=config.REDIS_MAXMEMORY_POLICY
        )
        filled = True
        try:
            for product in products[:6]:
                small.setex(
                    cache_module.product_key(product["id"]),
                    300,
                    json.dumps(product).encode("utf-8"),
                )
            small.get(cache_module.product_key("P-1001"))
            for product in products[6:]:
                small.setex(
                    cache_module.product_key(product["id"]),
                    300,
                    json.dumps(product).encode("utf-8"),
                )
            for product_id in ("P-1009", "P-1010"):
                small.setex(
                    cache_module.product_key(product_id),
                    300,
                    json.dumps(
                        {
                            "id": product_id,
                            "name": "New thing",
                            "price": 1.99,
                            "stock": 5,
                            "category": "toys",
                        }
                    ).encode("utf-8"),
                )
        except ResponseError as exc:
            filled = False
            detail = str(exc)
        check(
            "[eviction] a full cache accepts new writes (it evicts instead)",
            filled,
            detail if not filled else "",
        )
        if filled:
            check(
                "[eviction] the hot key survives the evictions",
                small.get(cache_module.product_key("P-1001")) is not None,
                "P-1001 was evicted",
            )

    if all(results):
        print("All checks passed.")
        return 0
    print(f"{results.count(False)} check(s) failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
