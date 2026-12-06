# Lab 01 — First cache

Cache a product, read it back, and learn the one pattern
the whole series rests on: cache-aside.

## Goal

Ask for the same product twice and prove the database was
only hit once.

## The concept, in plain language

A cache is a fast shelf in front of a slow cupboard. The
database is the cupboard: it holds everything, but every
trip to it costs a query. The cache is the shelf: it holds
copies of the things people keep asking for, and a read
from the shelf costs almost nothing.

Cache-aside is the pattern, and it has three steps:

1. **Look on the shelf.** `GET product:P-1001` — if the
   copy is there, return it. That is a **hit**, and the
   database is never touched.
2. **On a miss, go to the cupboard.** Read the product
   from the database.
3. **Put a copy on the shelf.** Store it under the same
   key, so the next request hits.

The key is the address: `product:P-1001` for one product,
`products:list` for the whole list. The value is the
product as JSON. Nothing else is stored — the cache never
holds anything the database does not also hold, which is
why losing the cache is never losing data.

Two facts that matter everywhere in this series:

- **A hit means the database was not read.** The
  `X-Cache` header on every read says so: HIT, MISS, or
  STALE. `/cache-stats` counts hits and misses across the
  whole API.
- **The cache is not the source of truth.** It is a copy.
  Copies can be wrong — stale, missing, evicted — and the
  rest of this series is about each way a copy goes wrong.

The read path lives in `shelflife/reads.py`, in
`read_through`. The fresh-copy check is the first thing
it does.

## Break it

```bash
python labs/01-first-cache/break_it.py
```

The script changes one thing in `shelflife/reads.py`: the
read path stops consulting the cache. Every request goes
straight to the database, even when a fresh copy is sitting
on the shelf.

Prove it on the live stack. Restart the API so it picks up
the change, then ask for the same product twice and watch
the stats:

```bash
docker compose restart api
curl -s http://127.0.0.1:8000/products/P-1001 -o /dev/null
curl -s http://127.0.0.1:8000/products/P-1001 -o /dev/null
curl -s http://127.0.0.1:8000/cache-stats
```

Both requests answer `X-Cache: MISS`, and the miss count
climbs while the hit count stays at zero. The cache is
being filled — the rebuild still writes to it — but it is
never read. A cache nobody reads is a shelf nobody opens.

## Fix it

Open `shelflife/reads.py` and find `read_through`. Put the
lookup back at the top:

```python
fresh = cache.get(key)
if fresh is not None:
    return json.loads(fresh), "HIT"
```

The rule: **check the cache before the database, every
time.** Restart the API and ask twice: the first request
misses, the second hits, and the database was read once.

## Check your work

```bash
python labs/01-first-cache/verify.py
```

The checks run against the in-memory cache stand-in: two
reads of the same product hit the database once, the second
read is a hit, and the product is sitting in the cache
afterwards. If you get stuck,
`python labs/01-first-cache/fix_it.py` applies the fix for
you.

## What you learned

- Cache-aside: look first, read the database on a miss,
  store the copy.
- A hit means the database was not read at all.
- The cache holds copies, never the only copy of anything.
