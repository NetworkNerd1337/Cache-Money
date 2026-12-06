# Lab 06 — Eviction and memory

Fill the cache past its limit and learn what gets thrown
away — and what should not be.

## Goal

Fill a small cache past its memory limit and prove the
least-recently-used keys are evicted while the hot key
survives.

## The concept, in plain language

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

Three facts that matter everywhere in this series:

- **Eviction is silent.** Nothing tells the API a key
  was evicted. The next read simply misses and rebuilds
  from the database — which is correct, because a miss is
  always safe. Eviction is only a problem when the keys
  being evicted are the hot ones, and then the symptom is
  a database under load, not an error.
- **Memory is charged per entry, not per value.** A key
  costs its name plus its value plus overhead. Short keys
  and small values fit more entries in the same budget —
  one more reason the key scheme (`product:P-1001`) is
  short and regular.
- **Sizing is a guess you measure.** Start from the
  working set — the keys your traffic actually touches —
  add headroom for a spike, and watch `evicted_keys` in
  `INFO`. A cache that evicts constantly is too small; a
  cache that never evicts is bigger than it needs to be.
  Either way the number, not the feeling, decides.

The settings live in two places that must agree:
`shelflife/config.py` (`REDIS_MAXMEMORY`,
`REDIS_MAXMEMORY_POLICY`) and the Redis command in
`docker-compose.yml`. Lab 06's verify checks both.

## Break it

```bash
python labs/06-eviction-memory/break_it.py
```

The script changes one thing in `shelflife/config.py`:
the eviction policy becomes `noeviction`.

Prove it on the live stack. Restart the API, then shrink
the live limit for the demo and fill the cache:

```bash
docker compose restart api
docker compose exec redis redis-cli CONFIG SET maxmemory 2kb
docker compose exec redis redis-cli CONFIG SET maxmemory-policy noeviction
for id in P-1001 P-1002 P-1003 P-1004 P-1005 P-1006 P-1007 P-1008; do
  curl -s http://127.0.0.1:8000/products/$id -o /dev/null
done
curl -s http://127.0.0.1:8000/products/P-1008 -w "\nHTTP %{http_code}\n"
docker compose exec redis redis-cli INFO stats | grep evicted_keys
```

(The `CONFIG SET` commands shrink the live limit for the
demo — the Compose file still says 64 MB, so a restart
restores it. Two kilobytes holds about six products, so
eight products plus the list do not fit.)

With `noeviction`, the cache fills up and then refuses to
take more: the later reads fail with an out-of-memory
error, and the product request that needed a fresh copy
fails with it. `evicted_keys` stays at zero — nothing was
evicted, because the policy forbids it. The cache did not
protect the storefront — it became the thing that broke
it.

## Fix it

Open `shelflife/config.py` and put the policy back:

```python
REDIS_MAXMEMORY_POLICY = "allkeys-lru"
```

The rule: **a cache must make room for new writes, and
the least-recently-used key is the one to sacrifice.**
Restart the API and repeat the demo: the cache fills, the
coldest keys are evicted, the hot key survives, and every
request still answers.

## Check your work

```bash
python labs/06-eviction-memory/verify.py
```

The checks run against the in-memory cache stand-in: the
configured policy is `allkeys-lru`, the Compose file
agrees with it, and a small cache evicts the cold keys
while the hot key survives. If you get stuck,
`python labs/06-eviction-memory/fix_it.py` applies the
fix for you.

## What you learned

- A cache is finite: `maxmemory` sets the budget,
  `maxmemory-policy` decides what happens past it.
- `allkeys-lru` evicts the coldest key; `noeviction`
  refuses the write instead.
- Eviction is silent — a miss is always safe, so the
  symptom is load, not errors.
- Size from the working set, and let `evicted_keys`
  tell you when the budget is wrong.
