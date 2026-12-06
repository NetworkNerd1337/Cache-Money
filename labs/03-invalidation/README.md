# Lab 03 — Invalidation

Change a price through the API and prove the old copy
disappears the moment the write lands.

## Goal

Update a product and watch the next read show the new
price immediately — no waiting out a TTL.

## The concept, in plain language

A TTL is a safety net, not a strategy. It bounds staleness
at 300 seconds, which means a customer can see yesterday's
price for five minutes after a change. Invalidation is the
strategy: when a write changes the truth, delete every
cached copy the write makes stale, right then, in the same
request.

A product write makes four copies stale:

- `product:P-1001` — the product's fresh copy
- `product:P-1001:stale` — the product's stale copy
- `products:list` — the list's fresh copy
- `products:list:stale` — the list's stale copy

Miss any one of them and something still serves the old
value: the product page shows the new price while the list
still shows the old one, or the stale fallback in Lab 05
serves a price that was changed an hour ago. The list is
the one people forget — a product page is obviously one
product, but the list is a copy of every product, and a
change to any one of them makes the whole list stale.

The rule behind it has a name: **cache invalidation is one
of the two hard problems in computer science** (the other
is naming things, and off-by-one errors). The difficulty is
not the delete — it is knowing every copy a write touches.
That is why the copies live in one helper,
`invalidate_catalog` in `shelflife/api.py`, instead of
scattered through the endpoints: one place to get right,
one place to check.

## Break it

```bash
python labs/03-invalidation/break_it.py
```

The script changes one thing in `shelflife/api.py`: the
write endpoints stop invalidating. The database is updated,
the cache is not told.

Prove it on the live stack. Restart the API, read the
keyboard and the list, then change the price:

```bash
docker compose restart api
curl -s http://127.0.0.1:8000/products/P-1001 -o /dev/null
curl -s http://127.0.0.1:8000/products -o /dev/null
curl -s -X PUT http://127.0.0.1:8000/products/P-1001 \
  -H 'Content-Type: application/json' -d '{"price": 119.99}'
curl -s http://127.0.0.1:8000/products/P-1001 | python3 -c "import json,sys; print(json.load(sys.stdin)['price'])"
curl -s http://127.0.0.1:8000/products | python3 -c "import json,sys; print([p['price'] for p in json.load(sys.stdin) if p['id'] == 'P-1001'])"
```

The PUT answers 119.99 — the database has the new price.
But both reads still answer 89.99. The copies on the
shelf are stale, and nothing deleted them. They will sit
there until their TTLs run out — up to five minutes for
the fresh copies, a day for the stale ones.

## Fix it

Open `shelflife/api.py` and put the invalidation calls
back in the write endpoints:

```python
invalidate_catalog(app.state.cache, product_id)  # in update_product
invalidate_catalog(app.state.cache)              # in create_product
```

The rule: **every write invalidates every copy it makes
stale, in the same request.** Restart the API and repeat
the demo: the PUT lands, and both reads show 119.99
immediately.

## Check your work

```bash
python labs/03-invalidation/verify.py
```

The checks run against the in-memory cache stand-in: a
price updated through the API shows up on the next product
read and the next list read, and a newly created product
appears in the list. If you get stuck,
`python labs/03-invalidation/fix_it.py` applies the fix
for you.

## What you learned

- Invalidation, not TTL, is how a write shows up
  immediately.
- One write can make many copies stale — the product and
  the list, fresh and stale.
- Keep the copies in one helper, so there is one place to
  get right.
