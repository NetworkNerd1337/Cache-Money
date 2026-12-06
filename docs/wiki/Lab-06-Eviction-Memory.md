# Lab 06 — Eviction and memory

Fill the cache past its limit and learn what gets thrown
away — and what should not be.

## The concept

A cache is finite. Redis holds as much as its memory
allows, and when it is full, every new write has to make
room. The `maxmemory-policy` setting decides how:

- **`allkeys-lru`** — evict the least-recently-used key,
  whatever it is. The keyboard everybody keeps asking for
  stays; the slide rule nobody has touched in a week goes.
  This is the policy ShelfLife runs with.
- **`volatile-lru`** — evict the least-recently-used key
  that has a TTL. Keys written with no expiry are never
  evicted, so a cache full of permanent keys still refuses
  new writes.
- **`noeviction`** — evict nothing. Writes past the limit
  fail with an out-of-memory error instead. The cache
  protects itself by refusing to grow.

Eviction is silent. Nothing tells the API a key was
evicted. The next read simply misses and rebuilds from the
database — which is correct, because a miss is always
safe. Eviction is only a problem when the keys being
evicted are the hot ones, and then the symptom is a
database under load, not an error.

Memory is charged per entry, not per value. A key costs
its name plus its value plus overhead. Sizing is a guess
you measure: start from the working set — the keys your
traffic actually touches — add headroom for a spike, and
watch `evicted_keys` in `INFO`. A cache that evicts
constantly is too small; a cache that never evicts is
bigger than it needs to be.

The settings live in two places that must agree:
`shelflife/config.py` (`REDIS_MAXMEMORY`,
`REDIS_MAXMEMORY_POLICY`) and the Redis command in
`docker-compose.yml`. Lab 06's verify checks both.

## Break it

```bash
python labs/06-eviction-memory/break_it.py
```

The script changes one thing in `shelflife/config.py`:
the eviction policy becomes `noeviction`. Shrink the live
limit with `CONFIG SET maxmemory 2kb` and read all eight
products: the cache fills up, and the later reads fail
with an out-of-memory error. `evicted_keys` stays at zero
— nothing was evicted, because the policy forbids it.

## Fix it

Open `shelflife/config.py` and put the policy back:

```python
REDIS_MAXMEMORY_POLICY = "allkeys-lru"
```

The rule: **a cache must make room for new writes, and
the least-recently-used key is the one to sacrifice.**

## Check your work

```bash
python labs/06-eviction-memory/verify.py
```

The checks run against the in-memory cache stand-in: the
configured policy is `allkeys-lru`, the Compose file
agrees with it, and a small cache evicts the cold keys
while the hot key survives.

Next: [Capstone — Flash sale](Capstone-Flash-Sale)
