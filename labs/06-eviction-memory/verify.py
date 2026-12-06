#!/usr/bin/env python3
"""Check the catalog behaves the way Lab 06 needs it to.

The configured policy must be allkeys-lru, the Compose
file must agree with it, and a small cache must evict the
cold keys while the hot key survives.

Run from the repo root:

    python labs/06-eviction-memory/verify.py

Exit code 0 means every check passed.
"""

import argparse
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    sys.path.insert(0, str(args.root))

    import yaml
    from redis.exceptions import ResponseError

    from shelflife import cache as cache_module
    from shelflife import config
    from shelflife.store import Catalog

    results: list[bool] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append(ok)
        line = f"[{'PASS' if ok else 'FAIL'}] {name}"
        if detail and not ok:
            line += f" — {detail}"
        print(line)

    check(
        "the configured eviction policy is allkeys-lru",
        config.REDIS_MAXMEMORY_POLICY == "allkeys-lru",
        f"policy is {config.REDIS_MAXMEMORY_POLICY}",
    )
    check(
        "a memory limit is configured",
        config.REDIS_MAXMEMORY == "64mb",
        f"maxmemory is {config.REDIS_MAXMEMORY}",
    )

    compose = yaml.safe_load((args.root / "docker-compose.yml").read_text())
    command = compose.get("services", {}).get("redis", {}).get("command", [])
    check(
        "the Compose file runs redis with the same policy",
        "--maxmemory-policy" in command
        and config.REDIS_MAXMEMORY_POLICY in command,
        f"command: {command}",
    )
    check(
        "the Compose file runs redis with the same limit",
        "--maxmemory" in command and config.REDIS_MAXMEMORY in command,
        f"command: {command}",
    )

    # A small cache — 1200 bytes holds about six products —
    # so the fill has to evict.
    with tempfile.TemporaryDirectory() as tmp:
        catalog = Catalog(Path(tmp) / "shelflife.db")
        catalog.init_db()
        products = catalog.list_products()
        fake = cache_module.FakeCache(
            maxmemory_bytes=1200, policy=config.REDIS_MAXMEMORY_POLICY
        )
        filled = True
        detail = ""
        try:
            for product in products[:6]:
                fake.setex(
                    cache_module.product_key(product["id"]),
                    300,
                    json.dumps(product).encode("utf-8"),
                )
            fake.get(cache_module.product_key("P-1001"))  # the hot key
            for product in products[6:]:
                fake.setex(
                    cache_module.product_key(product["id"]),
                    300,
                    json.dumps(product).encode("utf-8"),
                )
            for product_id in ("P-1009", "P-1010"):
                fake.setex(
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
            filled = True
        except ResponseError as exc:
            filled = False
            detail = str(exc)

        check(
            "a full cache accepts new writes (it evicts instead)",
            filled,
            detail if not filled else "",
        )
        if filled:
            info = fake.info()
            check(
                "filling the cache evicted keys",
                info["evicted_keys"] >= 2,
                f"evicted {info['evicted_keys']} key(s)",
            )
            check(
                "the cache stays within its memory budget",
                info["used_memory"] <= 1200,
                f"used {info['used_memory']} bytes",
            )
            check(
                "the hot key survives the evictions",
                fake.get(cache_module.product_key("P-1001")) is not None,
                "P-1001 was evicted",
            )

    if all(results):
        print("All checks passed.")
        return 0
    print(f"{results.count(False)} check(s) failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
