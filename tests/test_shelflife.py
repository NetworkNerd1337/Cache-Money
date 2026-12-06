"""Baseline behaviour of the reference catalog.

These tests run against the code as shipped (correct state).
They prove the fixed behaviour every lab's verify script
checks, and they catch regressions in the catalog itself.
All of them run on the FakeCache — no Docker, no live Redis.
"""

import json
import threading

import pytest
from redis.exceptions import ResponseError

from shelflife import cache as cache_module
from shelflife import config, reads
from shelflife.store import Catalog, DatabaseError


def test_seed_loads_eight_products(catalog):
    products = catalog.list_products()
    assert len(products) == 8
    assert products[0]["id"] == "P-1001"
    assert products[0]["price"] == 89.99


def test_catalog_create_and_update(catalog):
    created = catalog.create_product("Widget", 9.99, 5, "toys")
    assert created["id"] == "P-1009"
    assert catalog.get_product("P-1009")["name"] == "Widget"
    updated = catalog.update_product("P-1009", price=12.99)
    assert updated["price"] == 12.99
    assert catalog.update_product("P-9999", price=1.0) is None


def test_catalog_counts_read_queries(catalog):
    catalog.reset_counters()
    catalog.get_product("P-1001")
    catalog.list_products()
    assert catalog.query_count == 2


def test_catalog_down_raises(catalog):
    catalog.down = True
    with pytest.raises(DatabaseError):
        catalog.get_product("P-1001")
    with pytest.raises(DatabaseError):
        catalog.list_products()


def test_fake_cache_set_get(fake):
    assert fake.get("missing") is None
    assert fake.set("k", "v") is True
    assert fake.get("k") == b"v"
    assert fake.exists("k") == 1
    assert fake.delete("k") == 1
    assert fake.get("k") is None


def test_fake_cache_ttl_expiry(fake):
    fake.setex("k", 10, b"v")
    assert fake.ttl("k") == 10
    fake.advance_time(9)
    assert fake.get("k") == b"v"
    fake.advance_time(2)
    assert fake.get("k") is None
    assert fake.ttl("k") == -2
    fake.set("plain", b"v")
    assert fake.ttl("plain") == -1


def test_fake_cache_set_nx_is_atomic(fake):
    assert fake.set("lock", b"1", nx=True, ex=5) is True
    assert fake.set("lock", b"1", nx=True, ex=5) is None
    assert fake.delete("lock") == 1
    assert fake.set("lock", b"1", nx=True, ex=5) is True


def test_fake_cache_eviction_allkeys_lru(fake):
    from pathlib import Path

    seed_path = Path(__file__).resolve().parent.parent / "data" / "seed.json"
    products = json.loads(seed_path.read_text(encoding="utf-8"))
    small = cache_module.FakeCache(maxmemory_bytes=1200, policy="allkeys-lru")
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
    assert small.info()["evicted_keys"] >= 1
    assert small.used_memory <= 1200
    assert small.get(cache_module.product_key("P-1001")) is not None


def test_fake_cache_noeviction_raises():
    small = cache_module.FakeCache(maxmemory_bytes=500, policy="noeviction")
    with pytest.raises(ResponseError):
        for index in range(20):
            small.setex(f"k{index}", 300, b"x" * 200)


def test_fake_cache_counts_hits_and_misses(fake):
    fake.get("missing")
    fake.set("k", b"v")
    fake.get("k")
    fake.get("k")
    info = fake.info()
    assert info["keyspace_hits"] == 2
    assert info["keyspace_misses"] == 1


def test_read_through_hit_and_miss(catalog, fake):
    product, source = reads.get_product_cached(catalog, fake, "P-1001")
    assert source == "MISS" and product["price"] == 89.99
    assert catalog.query_count == 1
    product, source = reads.get_product_cached(catalog, fake, "P-1001")
    assert source == "HIT" and product["price"] == 89.99
    assert catalog.query_count == 1


def test_read_through_serves_stale_when_database_is_down(catalog, fake):
    reads.get_product_cached(catalog, fake, "P-1001")
    fake.advance_time(config.DEFAULT_TTL_SECONDS + 1)
    catalog.down = True
    product, source = reads.get_product_cached(catalog, fake, "P-1001")
    assert source == "STALE" and product["price"] == 89.99
    with pytest.raises(DatabaseError):
        reads.get_product_cached(catalog, fake, "P-1002")


def test_read_through_lock_serializes_rebuilds(catalog, fake):
    catalog.latency_ms = 50
    reads.get_product_cached(catalog, fake, "P-1001")
    fake.delete(cache_module.product_key("P-1001"))
    catalog.reset_counters()
    barrier = threading.Barrier(10)
    outcomes: list = []

    def read_once() -> None:
        barrier.wait(timeout=10)
        outcomes.append(reads.get_product_cached(catalog, fake, "P-1001"))

    threads = [threading.Thread(target=read_once) for _ in range(10)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert len(outcomes) == 10
    assert all(product["price"] == 89.99 for product, _ in outcomes)
    assert catalog.query_count <= 2


def test_api_health_and_list(client):
    resp = client.get("/health")
    assert resp.status_code == 200 and resp.json()["status"] == "ok"
    resp = client.get("/products")
    assert resp.status_code == 200 and len(resp.json()) == 8


def test_api_get_product_hit_miss_headers(client):
    first = client.get("/products/P-1001")
    assert first.headers["x-cache"] == "MISS"
    second = client.get("/products/P-1001")
    assert second.headers["x-cache"] == "HIT"
    assert second.json()["price"] == 89.99


def test_api_update_invalidates(client):
    client.get("/products/P-1001")
    client.get("/products")
    resp = client.put("/products/P-1001", json={"price": 119.99})
    assert resp.status_code == 200
    read = client.get("/products/P-1001")
    assert read.json()["price"] == 119.99
    assert read.headers["x-cache"] == "MISS"
    listing = client.get("/products")
    assert [p["price"] for p in listing.json() if p["id"] == "P-1001"] == [119.99]


def test_api_create_invalidates_list(client):
    client.get("/products")
    resp = client.post(
        "/products",
        json={"name": "Widget", "price": 9.99, "stock": 5, "category": "toys"},
    )
    assert resp.status_code == 201
    listing = client.get("/products")
    assert len(listing.json()) == 9


def test_api_unknown_route_uses_envelope(client):
    resp = client.get("/no-such-path")
    assert resp.status_code == 404
    assert resp.json() == {"error": {"code": "not_found", "message": "Not Found"}}


def test_api_unknown_product_uses_envelope(client):
    resp = client.get("/products/P-9999")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "not_found"


def test_api_serves_stale_and_fails_honestly(client, fake, catalog):
    client.get("/products/P-1001")
    fake.advance_time(config.DEFAULT_TTL_SECONDS + 1)
    client.post("/admin/db-down")
    stale = client.get("/products/P-1001")
    assert stale.status_code == 200 and stale.headers["x-cache"] == "STALE"
    missing = client.get("/products/P-1002")
    assert missing.status_code == 503
    assert missing.json()["error"]["code"] == "database_unavailable"
    client.post("/admin/db-up")
    assert client.get("/products/P-1001").status_code == 200


def test_api_cache_stats(client):
    client.get("/products/P-1001")
    client.get("/products/P-1001")
    stats = client.get("/cache-stats").json()
    assert stats["hits"] == 1
    assert stats["misses"] == 1
    assert stats["keys"] >= 2
