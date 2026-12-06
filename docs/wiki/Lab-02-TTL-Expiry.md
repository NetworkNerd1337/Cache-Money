# Lab 02 — TTL and expiry

Give cached copies a lifetime, and learn what happens when
a copy outlives the truth.

## The concept

A cached copy is a photograph: it shows the product as it
was when the photograph was taken, not as it is now. A TTL
— time to live — is how long the photograph is allowed to
hang on the wall. When the TTL runs out the copy is thrown
away, and the next request takes a fresh photograph.

ShelfLife sets a 300-second TTL on every fresh copy
(`DEFAULT_TTL_SECONDS` in `shelflife/config.py`). The stale
copy gets a day (`STALE_TTL_SECONDS`) — it is the insurance
policy Lab 05 is about, and it is not the copy the API
serves day to day.

A TTL is a promise about staleness: with a 300-second TTL,
a price change takes at most 300 seconds to show up —
unless something invalidates the copy sooner, which is
Lab 03. No TTL means stale forever. A copy written without
an expiry never goes away on its own. That is the most
common caching bug there is: someone wrote the value and
forgot the TTL.

The TTL is set in `shelflife/reads.py`, in `_populate`,
where the fresh copy is written with `setex` — set with
expiry — instead of a plain `set`.

## Break it

```bash
python labs/02-ttl-expiry/break_it.py
```

The script changes one thing in `shelflife/reads.py`: the
fresh copy is written with a plain `set` instead of
`setex`. It has no TTL, so it never expires. Restart the
API, ask for the keyboard, and check the copy's TTL:

```bash
docker compose exec redis redis-cli TTL product:P-1001
```

`TTL` answers -1: the key has no expiry. Change the price
directly in the database — bypassing the API, so no
invalidation happens — and ask again: the API still
answers 89.99. Wait as long as you like: the photograph
does not fade.

## Fix it

Open `shelflife/reads.py` and find `_populate`. Write the
fresh copy with an expiry again:

```python
cache.setex(key, config.DEFAULT_TTL_SECONDS, payload)
```

The rule: **every fresh copy gets a TTL.**

## Check your work

```bash
python labs/02-ttl-expiry/verify.py
```

The checks run against the in-memory cache stand-in: the
fresh copy carries a TTL, and a price changed in the
database shows up after the TTL passes.

Next: [Lab 03 — Invalidation](Lab-03-Invalidation)
