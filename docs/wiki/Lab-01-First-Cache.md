# Lab 01 — First cache

Cache a product, read it back, and learn the one pattern
the whole series rests on: cache-aside.

## The concept

A cache is a fast shelf in front of a slow cupboard. The
database is the cupboard: it holds everything, but every
trip to it costs a query. The cache is the shelf: it holds
copies of the things people keep asking for, and a read
from the shelf costs almost nothing.

Cache-aside has three steps:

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

A hit means the database was not read. The `X-Cache`
header on every read says so: HIT, MISS, or STALE.
`/cache-stats` counts hits and misses across the whole
API. The read path lives in `shelflife/reads.py`, in
`read_through`.

## Break it

```bash
python labs/01-first-cache/break_it.py
```

The script changes one thing in `shelflife/reads.py`: the
read path stops consulting the cache. Every request goes
straight to the database, even when a fresh copy is sitting
on the shelf. Restart the API and ask for the same product
twice: both answer `X-Cache: MISS`, and the miss count
climbs while the hit count stays at zero. The cache is
being filled, but it is never read.

## Fix it

Open `shelflife/reads.py` and find `read_through`. Put the
lookup back at the top:

```python
fresh = cache.get(key)
if fresh is not None:
    return json.loads(fresh), "HIT"
```

The rule: **check the cache before the database, every
time.**

## Check your work

```bash
python labs/01-first-cache/verify.py
```

The checks run against the in-memory cache stand-in: two
reads of the same product hit the database once, the second
read is a hit, and the product is sitting in the cache
afterwards.

Next: [Lab 02 — TTL and expiry](Lab-02-TTL-Expiry)
