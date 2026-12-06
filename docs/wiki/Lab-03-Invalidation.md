# Lab 03 — Invalidation

Change a price through the API and prove the old copy
disappears the moment the write lands.

## The concept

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
value. The list is the one people forget — a product page
is obviously one product, but the list is a copy of every
product, and a change to any one of them makes the whole
list stale.

The difficulty is not the delete — it is knowing every
copy a write touches. That is why the copies live in one
helper, `invalidate_catalog` in `shelflife/api.py`, instead
of scattered through the endpoints: one place to get
right, one place to check.

## Break it

```bash
python labs/03-invalidation/break_it.py
```

The script changes one thing in `shelflife/api.py`: the
write endpoints stop invalidating. The database is
updated, the cache is not told. Restart the API, read the
keyboard and the list, then change the price: the PUT
answers 119.99, but both reads still answer 89.99. The
copies sit there until their TTLs run out — up to five
minutes for the fresh copies, a day for the stale ones.

## Fix it

Open `shelflife/api.py` and put the invalidation calls
back in the write endpoints:

```python
invalidate_catalog(app.state.cache, product_id)  # in update_product
invalidate_catalog(app.state.cache)              # in create_product
```

The rule: **every write invalidates every copy it makes
stale, in the same request.**

## Check your work

```bash
python labs/03-invalidation/verify.py
```

The checks run against the in-memory cache stand-in: a
price updated through the API shows up on the next product
read and the next list read, and a newly created product
appears in the list.

Next: [Lab 04 — Cache stampede](Lab-04-Cache-Stampede)
