# Capstone — Flash sale

Everything at once: the keyboard is on sale, the traffic
spikes, and five things are wrong with the cache.

## Goal

Find all five bugs, fix them, and get the storefront
through the sale.

## The morning

The keyboard is the sale's headline product: 89.99 down
to 59.99, emailed to every customer, on the front page.
Traffic is ten times normal. And the cache is misbehaving
in five ways at once — one from each of Labs 02, 03, 04,
05, and 06:

1. **The sale price never shows.** The price was changed
   in the database, but the cached copy never expires.
2. **The update does not invalidate.** The price was
   changed through the API too, and the old copy is still
   being served.
3. **The hot key stampedes.** Every request for the
   keyboard hits the database at once.
4. **A database blip takes the storefront down.** The
   database flickers, and instead of serving the stale
   copy the API fails.
5. **The cache is full and refuses writes.** The sale
   traffic filled the cache, and the policy says no
   eviction — so new writes fail.

Your job: find each one, fix it, and prove the storefront
holds.

## Break it

```bash
python capstone/break_it.py
```

The script plants all five bugs at once. Then work
through them the way you worked through the labs: read
the symptom, find the code, fix it, prove it.

A suggested order — but the sale does not care what
order you fix things in:

- **Start with the price.** `GET /products/P-1001`
  shows 89.99 when the database says 59.99. Is the copy
  expired? Is it invalidated? Both bugs hide behind the
  same symptom — check the TTL first, then the write path.
- **Then the stampede.** Expire the keyboard's key and
  fire ten requests at once. How many database queries
  does that cause? One is right; ten is the stampede.
- **Then the outage.** Flip the database down with the
  admin switch and ask for a cached product. A 503 means
  the stale fallback is gone.
- **Then the full cache.** Check the eviction policy in
  `shelflife/config.py` and the Compose file. A cache that
  refuses writes is a cache that breaks the storefront.

## Fix it

Each bug is one of the lab fixes:

- Lab 02: the fresh copy gets a TTL again.
- Lab 03: the write endpoints invalidate again.
- Lab 04: the stampede lock is back.
- Lab 05: the stale fallback serves again.
- Lab 06: the eviction policy is `allkeys-lru` again.

Or run `python capstone/fix_it.py` — but try it by hand
first. The point of the capstone is the diagnosing, not
the typing.

## Check your work

```bash
python capstone/verify.py
```

The checks run against the in-memory cache stand-in: the
TTL is back, the update shows up, ten simultaneous reads
hit the database once, the stale copy serves while the
database is down, and a small cache evicts the cold keys
while the hot key survives. Nine checks; the broken
capstone fails most of them.

## What you learned

- Five small bugs, one outage: the capstone is what
  happens when caching mistakes compound.
- Diagnose by symptom: a stale price, a stampede, a 503,
  a failed write — each one points at a different piece
  of the read path.
- The read path is one function, and every lab was a
  piece of it. You know it now.
