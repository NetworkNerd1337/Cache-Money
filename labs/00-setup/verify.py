#!/usr/bin/env python3
"""Check the Lab 00 setup works: the stack files parse, the
code imports, the cache answers, and the API answers.

This lab has no break — its verify just proves the setup
works. It runs entirely against the in-memory cache
stand-in, so it needs no Docker and no live Redis.

Run from the repo root:

    python labs/00-setup/verify.py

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

    import yaml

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

    compose = yaml.safe_load((args.root / "docker-compose.yml").read_text())
    services = compose.get("services", {})
    check(
        "docker-compose.yml declares redis and the api",
        {"redis", "api"} <= set(services),
        f"services: {sorted(services)}",
    )
    check(
        "the redis image is pinned",
        services.get("redis", {}).get("image", "") == "redis:8.8.5-alpine",
        f"image: {services.get('redis', {}).get('image')}",
    )
    check(
        "redis publishes only on loopback",
        all(
            str(p).startswith("127.0.0.1:")
            for p in services.get("redis", {}).get("ports", [])
        ),
        f"ports: {services.get('redis', {}).get('ports')}",
    )
    check(
        "the api publishes only on loopback",
        all(
            str(p).startswith("127.0.0.1:")
            for p in services.get("api", {}).get("ports", [])
        ),
        f"ports: {services.get('api', {}).get('ports')}",
    )
    command = services.get("redis", {}).get("command", [])
    check(
        "redis starts with a 64 MB limit and allkeys-lru eviction",
        "--maxmemory" in command
        and "64mb" in command
        and "--maxmemory-policy" in command
        and "allkeys-lru" in command,
        f"command: {command}",
    )

    fake = cache_module.FakeCache()
    check("the cache answers ping", fake.ping() is True)

    with tempfile.TemporaryDirectory() as tmp:
        catalog = Catalog(Path(tmp) / "shelflife.db")
        catalog.init_db()
        client = TestClient(create_app(cache=fake, catalog=catalog))
        resp = client.get("/health")
        check(
            "the API answers /health",
            resp.status_code == 200 and resp.json().get("status") == "ok",
            f"got {resp.status_code} {resp.text[:120]}",
        )
        resp = client.get("/products")
        check(
            "the API lists the 8 seed products",
            resp.status_code == 200 and len(resp.json()) == 8,
            f"got {resp.status_code}, "
            f"{len(resp.json()) if resp.status_code == 200 else '?'} products",
        )
        resp = client.get("/products/P-1001")
        check(
            "one product comes back with a cache header",
            resp.status_code == 200
            and resp.json().get("id") == "P-1001"
            and resp.headers.get("x-cache") in ("HIT", "MISS", "STALE"),
            f"got {resp.status_code} {resp.text[:120]}",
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
            resp.status_code == 201 and resp.json().get("id") == "P-1009",
            f"got {resp.status_code} {resp.text[:120]}",
        )
        resp = client.get("/cache-stats")
        check(
            "cache-stats reports keys",
            resp.status_code == 200 and resp.json().get("keys", 0) >= 2,
            f"got {resp.status_code} {resp.text[:120]}",
        )

    if all(results):
        print("All checks passed.")
        return 0
    print(f"{results.count(False)} check(s) failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
