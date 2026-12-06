#!/usr/bin/env python3
"""The read path: cache-aside, with a TTL, a stampede lock,
and a stale fallback. Every lab in this series breaks one
piece of this file, so each piece is labelled where it lives.

The shape, for one key:

1. **Check the cache.** A hit returns the cached value and
   never touches the database. (Lab 01 breaks this.)
2. **Take the rebuild lock.** The reader that wins the lock
   reads the database and refills the cache. Readers that
   lose it wait briefly for the cache to fill, then read the
   database themselves. Without the lock every reader hits
   the database at once — the stampede Lab 04 is about.
3. **Populate with a TTL.** The fresh copy expires after
   `DEFAULT_TTL_SECONDS`; the stale copy lives a day. A
   fresh copy with no TTL is stale forever, which is the
   Lab 02 bug.
4. **Serve stale on failure.** If the database is down and
   a stale copy exists, serve it and say so. If nothing is
   cached, the failure stands. (Lab 05 breaks this.)

The return value is always `(value, source)`, where source
is one of "HIT", "MISS", or "STALE". The API puts it in the
`X-Cache` header, so a learner can see which path a request
took.
"""

import json
import time

from . import cache as cache_module
from . import config
from .store import DatabaseError


def _populate(cache, key, stale, value) -> None:
    """Write the fresh copy (with a TTL) and the stale copy."""
    payload = json.dumps(value).encode("utf-8")
    cache.setex(key, config.DEFAULT_TTL_SECONDS, payload)
    cache.setex(stale, config.STALE_TTL_SECONDS, payload)


def _serve_stale(cache, stale):
    """Serve the stale copy, or raise when there is none."""
    cached = cache.get(stale)
    if cached is not None:
        return json.loads(cached), "STALE"
    raise DatabaseError("the database is down and nothing is cached")


def read_through(catalog, cache, key, stale, loader):
    """Read one key through the cache.

    `loader` is a zero-argument callable that reads the value
    from the database (and returns None when it does not
    exist). Works on a real Redis client and on the FakeCache
    — both speak the same commands.
    """
    fresh = cache.get(key)
    if fresh is not None:
        return json.loads(fresh), "HIT"

    lock = cache_module.lock_key(key)
    acquired = cache.set(lock, b"1", nx=True, ex=config.LOCK_TTL_SECONDS)
    if acquired:
        try:
            value = loader()
        except DatabaseError:
            cache.delete(lock)
            return _serve_stale(cache, stale)
        if value is None:
            cache.delete(lock)
            return None, "MISS"
        _populate(cache, key, stale, value)
        cache.delete(lock)
        return value, "MISS"

    # Someone else is rebuilding. Wait for the cache to fill,
    # then read it instead of the database.
    for _ in range(config.LOCK_WAIT_ATTEMPTS):
        time.sleep(config.LOCK_WAIT_INTERVAL_SECONDS)
        fresh = cache.get(key)
        if fresh is not None:
            return json.loads(fresh), "HIT"

    # Nobody filled it in time: read the database ourselves.
    try:
        value = loader()
    except DatabaseError:
        return _serve_stale(cache, stale)
    if value is None:
        return None, "MISS"
    _populate(cache, key, stale, value)
    return value, "MISS"


def get_product_cached(catalog, cache, product_id: str):
    """One product, through the cache."""
    return read_through(
        catalog,
        cache,
        cache_module.product_key(product_id),
        cache_module.stale_key(product_id),
        lambda: catalog.get_product(product_id),
    )


def list_products_cached(catalog, cache):
    """The whole product list, through the cache."""
    return read_through(
        catalog,
        cache,
        cache_module.LIST_KEY,
        cache_module.LIST_STALE_KEY,
        catalog.list_products,
    )
