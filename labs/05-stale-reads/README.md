# Lab 05 — Stale reads and consistency

Let the database go down and prove the storefront still
answers — from the stale copy.

## Goal

Take the database down with the admin switch, and show
that a cached product still answers while a never-cached
product honestly fails.

## The concept, in plain language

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
(Lab 03), so the next read goes to the database. Invalidation
and stale serving are the two halves of consistency: the
first makes writes visible, the second makes reads survive.

The stale fallback lives in `shelflife/reads.py`, in
`_serve_stale`, called whenever the database raises while
a read is rebuilding.

## Break it

```bash
python labs/05-stale-reads/break_it.py
```

The script changes one thing in `shelflife/reads.py`: the
stale fallback is gone. A database failure is a failure,
even when a stale copy is sitting right there.

Prove it on the live stack. Restart the API, warm the
cache, expire the fresh copy, then take the database down:

```bash
docker compose restart api
curl -s http://127.0.0.1:8000/products/P-1001 -o /dev/null
docker compose exec redis redis-cli DEL product:P-1001
curl -s -X POST http://127.0.0.1:8000/admin/db-down
curl -s -D - http://127.0.0.1:8000/products/P-1001 -o /dev/null | head -1
curl -s -X POST http://127.0.0.1:8000/admin/db-up
```

(The `DEL` expires the fresh copy the way a TTL would —
the stale copy is still there, a day long. The admin
endpoints are lab switches, not part of the real API.)

With the break, the product request answers 503. The
stale copy exists, the API knows it exists, and the
customer gets an error page anyway. That is the whole
outage: the database went down, and the storefront went
down with it, for no reason.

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
when there is nothing to serve.** Restart the API and
repeat the demo: the product answers 200 with
`X-Cache: STALE`, and a product that was never cached
still answers 503.

## Check your work

```bash
python labs/05-stale-reads/verify.py
```

The checks run against the in-memory cache stand-in: a
cached product serves stale while the database is down, a
never-cached product fails honestly, and your own write is
visible on the next read. If you get stuck,
`python labs/05-stale-reads/fix_it.py` applies the fix for
you.

## What you learned

- Keep a stale copy: it is the insurance policy for a
  database outage.
- Serve stale before failing, and say so in the header.
- Fail honestly when nothing is cached — a 503 beats a
  made-up answer.
- Read-your-writes works because writes invalidate (Lab
  03); stale serving works because reads fall back.
