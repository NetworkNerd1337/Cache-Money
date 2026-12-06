# Lab 04 — Cache stampede

Let a hot key expire under load and watch every request
hit the database at once.

## The concept

A hot key is a key everybody wants at the same time. The
keyboard is this store's hot key: it is the product on the
front page, the one in the sale email, the one every
request asks for.

When a hot key's TTL expires, the next request misses —
and so does the one behind it, and the one behind that.
Each of them reads the database and refills the cache. Ten
requests arriving together mean ten identical database
queries for the same product, in the same second. That is
a **cache stampede**, also called a thundering herd: the
cache was protecting the database, the protection lapsed
for a moment, and the database took the full load at once.

The fix is a **lock**. The reader that wins the lock
rebuilds the cache; the readers that lose it wait briefly
and then read the cache instead of the database. One
database query, ten happy readers. The lock itself is a
cache key — `lock:product:P-1001` — set with `NX` (only if
it does not already exist) and a short expiry, so a reader
that dies holding the lock does not block everyone forever.

The stampede is a timing problem, not a volume problem.
Ten requests spread over a minute never stampede — the
first one refills the cache and the rest hit. Ten requests
in the same instant do. The lock must expire on its own,
and waiters must give up and read the database rather than
wait forever: a slow request is better than a request that
never answers.

The lock lives in `shelflife/reads.py`, in `read_through`:
the `SET lock … NX EX` call, the wait loop, and the
give-up-and-read-the-database branch.

## Break it

```bash
python labs/04-cache-stampede/break_it.py
```

The script changes one thing in `shelflife/reads.py`: the
lock is gone. Every reader goes straight to the database.
Restart the API, warm the cache, expire the keyboard's
entry, and hammer it with ten requests at once: ten
requests, ten misses, ten database queries — for one
product, in one second. Under a real flash sale the number
is not ten, it is ten thousand.

## Fix it

Open `shelflife/reads.py` and find `read_through`. Put the
lock back:

```python
acquired = cache.set(lock, b"1", nx=True, ex=config.LOCK_TTL_SECONDS)
```

The rule: **one reader rebuilds, the rest wait for the
cache.**

## Check your work

```bash
python labs/04-cache-stampede/verify.py
```

The checks run against the in-memory cache stand-in: ten
simultaneous reads of an expired key hit the database
once, every reader gets the right price, and the next read
afterwards is a hit.

Next: [Lab 05 — Stale reads and consistency](Lab-05-Stale-Reads)
