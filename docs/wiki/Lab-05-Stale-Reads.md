# Lab 05 — Stale reads and consistency

Let the database go down and prove the storefront still
answers — from the stale copy.

## The concept

Every cache holds two kinds of copies: the fresh copy,
which is current until its TTL runs out, and the stale
copy, which is the previous fresh copy kept around for a
day. The fresh copy is what the API serves. The stale copy
is the insurance policy: it exists for the day the
database is down.

When the database is down, a read has three possible
answers, in order:

1. **Fresh copy? Serve it.** Nothing is wrong — the
   database being down does not matter for a product
   that is cached and current.
2. **No fresh copy, but a stale copy? Serve it, and say
   so.** The price might be an hour old, but an hour-old
   price is better than an error page. The `X-Cache:
   STALE` header says exactly what happened, so nobody
   is misled.
3. **Nothing cached at all? Fail honestly.** A 503 that
   says the database is down is better than inventing an
   answer. The customer can retry; a made-up price cannot
   be un-shown.

That middle answer is the one people forget to build.
The instinct is to treat the database as the only source
of answers, so a database outage becomes a storefront
outage. But the cache already holds the answers — the
whole point of keeping the stale copy is that it is there
when the fresh path breaks.

The same shape solves a second problem: **read-your-
writes.** After you change a price, your next read must
show the new price — your own write must be visible to
you. That works because the write invalidated the copies
(Lab 03), so the next read goes to the database.

The stale fallback lives in `shelflife/reads.py`, in
`_serve_stale`, called whenever the database raises while
a read is rebuilding.

## Break it

```bash
python labs/05-stale-reads/break_it.py
```

The script changes one thing in `shelflife/reads.py`: the
stale fallback is gone. A database failure is a failure,
even when a stale copy is sitting right there. Restart the
API, warm the cache, expire the fresh copy, then take the
database down with `POST /admin/db-down`: the product
request answers 503. The stale copy exists, the API knows
it exists, and the customer gets an error page anyway.

## Fix it

Open `shelflife/reads.py` and find `_serve_stale`. Put the
fallback back:

```python
cached = cache.get(stale)
if cached is not None:
    return json.loads(cached), "STALE"
raise DatabaseError("the database is down and nothing is cached")
```

The rule: **serve stale before failing, and fail honestly
when there is nothing to serve.**

## Check your work

```bash
python labs/05-stale-reads/verify.py
```

The checks run against the in-memory cache stand-in: a
cached product serves stale while the database is down, a
never-cached product fails honestly, and your own write is
visible on the next read.

Next: [Lab 06 — Eviction and memory](Lab-06-Eviction-Memory)
