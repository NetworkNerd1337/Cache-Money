# Lab 02 — TTL and expiry

Give cached copies a lifetime, and learn what happens when
a copy outlives the truth.

## Goal

Change a price in the database and prove the API shows the
new price once the old cached copy expires.

## The concept, in plain language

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

Two facts that matter everywhere in this series:

- **A TTL is a promise about staleness.** With a 300-second
  TTL, a price change takes at most 300 seconds to show up
  — unless something invalidates the copy sooner, which is
  Lab 03. The TTL is the worst case, not the usual case.
- **No TTL means stale forever.** A copy written without
  an expiry never goes away on its own. The database can
  change a hundred times and the API will keep serving the
  photograph from the day the copy was taken. That is the
  bug in this lab, and it is the most common caching bug
  there is: someone wrote the value and forgot the TTL.

The TTL is set in `shelflife/reads.py`, in `_populate`,
where the fresh copy is written with `setex` — set with
expiry — instead of a plain `set`.

## Break it

```bash
python labs/02-ttl-expiry/break_it.py
```

The script changes one thing in `shelflife/reads.py`: the
fresh copy is written with a plain `set` instead of
`setex`. It has no TTL, so it never expires.

Prove it on the live stack. Restart the API, ask for the
keyboard, then check the copy's TTL:

```bash
docker compose restart api
curl -s http://127.0.0.1:8000/products/P-1001 | python3 -c "import json,sys; print(json.load(sys.stdin)['price'])"
docker compose exec redis redis-cli TTL product:P-1001
```

`TTL` answers -1: the key has no expiry. Now change the
price directly in the database — bypassing the API, the
way another service updating the price would, so no
invalidation happens:

```bash
docker compose exec api python -c "from shelflife.store import Catalog; c = Catalog(); c.init_db(); c.update_product('P-1001', price=109.99)"
curl -s http://127.0.0.1:8000/products/P-1001 | python3 -c "import json,sys; print(json.load(sys.stdin)['price'])"
```

The API still answers 89.99 — the update went to the
database, but the copy on the shelf never expires, so the
new price can never show up. Wait as long as you like: the
photograph does not fade.

## Fix it

Open `shelflife/reads.py` and find `_populate`. Write the
fresh copy with an expiry again:

```python
cache.setex(key, config.DEFAULT_TTL_SECONDS, payload)
```

The rule: **every fresh copy gets a TTL.** Restart the
API, change the price, and wait out the TTL — or watch
`TTL product:P-1001` count down in `redis-cli` — and the
new price appears when the old copy expires.

## Check your work

```bash
python labs/02-ttl-expiry/verify.py
```

The checks run against the in-memory cache stand-in: the
fresh copy carries a TTL, and a price changed in the
database shows up after the TTL passes. If you get stuck,
`python labs/02-ttl-expiry/fix_it.py` applies the fix for
you.

## What you learned

- A TTL bounds how stale a copy can get.
- `setex` writes a value with an expiry; a plain `set`
  lives forever.
- A copy without a TTL is a photograph that never fades.
