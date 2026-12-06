#!/usr/bin/env python3
"""Talking to Redis, and a small in-memory stand-in for it.

The real path is `redis-py`: `connect()` opens a client and
the API uses the handful of commands the labs teach — get,
set, setex, delete, exists, ttl, expire, keys, info, dbsize.

The stand-in is `FakeCache`. It implements that same slice
of the Redis API — same argument shapes, same return values
(`set` with `nx=True` returns True or None, `ttl` returns -2
for a missing key and -1 for a key with no expiry, a write
past a `noeviction` limit raises the same `ResponseError`
real Redis raises) — so the labs' verify scripts and the test
suite can run without a Redis server. A lab that needs the
live stack says so in its README; everything else runs
against the fake.

The fake models the Redis behaviours the labs teach, and no
others:

- expiry: keys set with a TTL disappear when the fake clock
  passes it. `advance_time()` moves the clock.
- hits and misses: `get` counts them, the way `INFO` reports
  `keyspace_hits` and `keyspace_misses`.
- eviction: with a `maxmemory` budget and a policy, a write
  that would push the cache over budget evicts keys first.
  `allkeys-lru` evicts the least-recently-used key, whatever
  it is; `volatile-lru` evicts only keys that have a TTL;
  `noeviction` refuses the write with an OOM error instead.
- locks: `set` with `nx=True` is atomic — the check and the
  set happen under one lock — so two threads racing for the
  same lock cannot both win. That is what Lab 04 proves.
- memory: every entry costs its key plus its value plus a
  fixed 64-byte overhead, the way Redis charges per entry.

The fake is a teaching model, not a Redis. It does not do
persistence, replication, clustering, or pub/sub.
"""

import fnmatch
import os
import threading

import redis
from redis.exceptions import ResponseError

DEFAULT_URL = "redis://127.0.0.1:6379/0"

ENTRY_OVERHEAD_BYTES = 64

LIST_KEY = "products:list"
LIST_STALE_KEY = "products:list:stale"


def product_key(product_id: str) -> str:
    """The fresh cache entry for one product."""
    return f"product:{product_id}"


def stale_key(product_id: str) -> str:
    """The stale copy of one product — the Lab 05 insurance policy."""
    return f"product:{product_id}:stale"


def lock_key(key: str) -> str:
    """The stampede lock for a cache key (Lab 04)."""
    return f"lock:{key}"


def maxmemory_bytes(text: str) -> int:
    """Parse a Redis maxmemory value like "64mb" into bytes."""
    units = {"b": 1, "kb": 1024, "mb": 1024**2, "gb": 1024**3}
    text = text.strip().lower()
    for suffix, factor in units.items():
        if text.endswith(suffix):
            return int(float(text[: -len(suffix)]) * factor)
    return int(text)


def connect(url: str | None = None):
    """Open a Redis client.

    The URL comes from `REDIS_URL` when set, so the Compose
    stack can point the API at the `redis` container. The
    short timeouts mean a missing Redis fails fast instead of
    hanging the API — the read path then falls back to the
    database, which is the honest behaviour.
    """
    return redis.Redis.from_url(
        url or os.environ.get("REDIS_URL", DEFAULT_URL),
        socket_connect_timeout=2,
        socket_timeout=2,
        decode_responses=False,
    )


class _Entry:
    def __init__(self, value: bytes, expire_at_ms: int | None, seq: int):
        self.value = value
        self.expire_at_ms = expire_at_ms
        # Monotonic access order: the fake clock only moves when a
        # lab moves it, so recency is a counter, not a time.
        self.seq = seq


class FakeCache:
    """An in-memory Redis that speaks the labs' slice of the API."""

    def __init__(self, maxmemory_bytes: int = 0, policy: str = "noeviction"):
        self.maxmemory = maxmemory_bytes
        self.policy = policy
        self._entries: dict[bytes, _Entry] = {}
        self._key_sizes: dict[bytes, int] = {}
        self._hits = 0
        self._misses = 0
        self._evicted = 0
        self._lock = threading.RLock()
        self._now_ms = 0
        self._seq = 0

    def _touch(self, entry: _Entry) -> None:
        """Mark an entry as just used, for LRU order."""
        self._seq += 1
        entry.seq = self._seq

    # -- time -----------------------------------------------------------

    def advance_time(self, seconds: float) -> None:
        """Move the fake clock and drop expired keys."""
        with self._lock:
            self._now_ms += int(seconds * 1000)
            self._sweep_expired()

    def _sweep_expired(self) -> None:
        expired = [
            key
            for key, entry in self._entries.items()
            if entry.expire_at_ms is not None
            and entry.expire_at_ms <= self._now_ms
        ]
        for key in expired:
            del self._entries[key]
            del self._key_sizes[key]

    # -- memory -----------------------------------------------------------

    @property
    def used_memory(self) -> int:
        return sum(self._key_sizes.values())

    def _evict(self, exclude: bytes | None = None) -> None:
        """Evict least-recently-used keys until under budget."""
        if self.policy == "noeviction":
            return
        while self.maxmemory and self.used_memory > self.maxmemory:
            candidates = [
                (entry.seq, key)
                for key, entry in self._entries.items()
                if key != exclude
                and (
                    self.policy == "allkeys-lru"
                    or entry.expire_at_ms is not None
                )
            ]
            if not candidates:
                return
            _, victim = min(candidates)
            del self._entries[victim]
            del self._key_sizes[victim]
            self._evicted += 1

    def _store(self, key: bytes, value: bytes, expire_at_ms: int | None) -> None:
        """Store a key, evicting first if the policy says so."""
        size = len(key) + len(value) + ENTRY_OVERHEAD_BYTES
        if self.maxmemory:
            projected = self.used_memory - self._key_sizes.get(key, 0) + size
            if projected > self.maxmemory and self.policy == "noeviction":
                raise ResponseError(
                    "OOM command not allowed when used memory > 'maxmemory'."
                )
        self._entries[key] = _Entry(value, expire_at_ms, self._seq)
        self._key_sizes[key] = size
        self._touch(self._entries[key])
        self._evict(exclude=key)

    # -- commands ---------------------------------------------------------

    def ping(self) -> bool:
        return True

    def get(self, key) -> bytes | None:
        key = key.encode("utf-8") if isinstance(key, str) else key
        with self._lock:
            self._sweep_expired()
            entry = self._entries.get(key)
            if entry is None:
                self._misses += 1
                return None
            self._touch(entry)
            self._hits += 1
            return entry.value

    def set(self, key, value, ex=None, px=None, nx=False, xx=False):
        key = key.encode("utf-8") if isinstance(key, str) else key
        value = value.encode("utf-8") if isinstance(value, str) else value
        with self._lock:
            self._sweep_expired()
            exists = key in self._entries
            if nx and exists:
                return None
            if xx and not exists:
                return None
            expire_at_ms = None
            if ex is not None:
                expire_at_ms = self._now_ms + int(ex * 1000)
            elif px is not None:
                expire_at_ms = self._now_ms + int(px)
            self._store(key, value, expire_at_ms)
            return True

    def setex(self, key, seconds, value) -> bool:
        return self.set(key, value, ex=seconds)

    def delete(self, *keys) -> int:
        removed = 0
        with self._lock:
            for key in keys:
                key = key.encode("utf-8") if isinstance(key, str) else key
                if key in self._entries:
                    del self._entries[key]
                    del self._key_sizes[key]
                    removed += 1
        return removed

    def exists(self, *keys) -> int:
        with self._lock:
            self._sweep_expired()
            found = 0
            for key in keys:
                key = key.encode("utf-8") if isinstance(key, str) else key
                if key in self._entries:
                    found += 1
            return found

    def incr(self, key) -> int:
        key = key.encode("utf-8") if isinstance(key, str) else key
        with self._lock:
            self._sweep_expired()
            current = self._entries.get(key)
            value = int(current.value) if current is not None else 0
            value += 1
            self._store(key, str(value).encode("utf-8"), None)
            return value

    def ttl(self, key) -> int:
        key = key.encode("utf-8") if isinstance(key, str) else key
        with self._lock:
            self._sweep_expired()
            entry = self._entries.get(key)
            if entry is None:
                return -2
            if entry.expire_at_ms is None:
                return -1
            return max(0, (entry.expire_at_ms - self._now_ms) // 1000)

    def expire(self, key, seconds) -> bool:
        key = key.encode("utf-8") if isinstance(key, str) else key
        with self._lock:
            self._sweep_expired()
            entry = self._entries.get(key)
            if entry is None:
                return False
            entry.expire_at_ms = self._now_ms + int(seconds * 1000)
            return True

    def keys(self, pattern="*") -> list[bytes]:
        with self._lock:
            self._sweep_expired()
            return [
                key
                for key in self._entries
                if fnmatch.fnmatch(key.decode("utf-8"), pattern)
            ]

    def flushdb(self) -> bool:
        with self._lock:
            self._entries.clear()
            self._key_sizes.clear()
            return True

    def dbsize(self) -> int:
        with self._lock:
            self._sweep_expired()
            return len(self._entries)

    def info(self, section=None) -> dict:
        with self._lock:
            return {
                "used_memory": self.used_memory,
                "maxmemory": self.maxmemory,
                "maxmemory_policy": self.policy,
                "evicted_keys": self._evicted,
                "keyspace_hits": self._hits,
                "keyspace_misses": self._misses,
                "total_keys": len(self._entries),
            }


def cache_stats(cache) -> dict:
    """The numbers /cache-stats reports, from either client."""
    info = cache.info()
    return {
        "hits": info.get("keyspace_hits", 0),
        "misses": info.get("keyspace_misses", 0),
        "keys": cache.dbsize(),
        "used_memory": info.get("used_memory", 0),
        "evicted_keys": info.get("evicted_keys", 0),
        "maxmemory": info.get("maxmemory", 0),
        "maxmemory_policy": info.get("maxmemory_policy", "unknown"),
    }
