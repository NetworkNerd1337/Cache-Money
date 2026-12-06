#!/usr/bin/env python3
"""Check the catalog behaves the way Lab 04 needs it to.

Ten simultaneous reads of an expired key must hit the
database once: one reader rebuilds, the rest wait for the
cache. Every reader must get the right price.

Run from the repo root:

    python labs/04-cache-stampede/verify.py

Exit code 0 means every check passed.
"""

import argparse
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    sys.path.insert(0, str(args.root))

    from shelflife import cache as cache_module
    from shelflife import reads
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
        fake = cache_module.FakeCache()

        # Warm the cache, then expire the hot key — the moment
        # a stampede starts from.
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
            "all ten readers finished without error",
            not errors and len(outcomes) == 10,
            f"errors: {errors[:1]}, outcomes: {len(outcomes)}",
        )
        check(
            "every reader got the right price",
            all(price == 89.99 for price, _ in outcomes),
            f"prices: {sorted({price for price, _ in outcomes})}",
        )
        check(
            "ten simultaneous reads hit the database once",
            catalog.query_count <= 2,
            f"database was hit {catalog.query_count} time(s)",
        )
        check(
            "the losers waited for the cache instead of the database",
            sum(1 for _, source in outcomes if source == "HIT") >= 8,
            f"sources: {sorted({source for _, source in outcomes})}",
        )
        product, source = reads.get_product_cached(catalog, fake, "P-1001")
        check(
            "the next read afterwards is a hit",
            source == "HIT" and product["price"] == 89.99,
            f"source was {source}",
        )

    if all(results):
        print("All checks passed.")
        return 0
    print(f"{results.count(False)} check(s) failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
