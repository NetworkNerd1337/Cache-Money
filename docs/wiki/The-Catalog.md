# The Catalog

Everything about the ShelfLife catalog: the data, the
endpoints, and the rules the labs teach.

## The data

Eight products, one table, SQLite. The seed file is
`data/seed.json`; the API creates the database file on
first start and seeds it whenever it is empty.

| ID | Name | Price | Stock | Category |
| --- | --- | --- | --- | --- |
| P-1001 | Mechanical keyboard | 89.99 | 12 | peripherals |
| P-1002 | USB-C cable | 12.99 | 240 | accessories |
| P-1003 | Compiler textbook | 45.00 | 30 | books |
| P-1004 | Slide rule | 29.95 | 8 | office |
| P-1005 | Shortest-path puzzle | 34.75 | 15 | toys |
| P-1006 | Coffee mug | 14.50 | 60 | office |
| P-1007 | Web history poster | 19.99 | 25 | decor |
| P-1008 | Network cable tester | 54.40 | 10 | tools |

P-1001, the keyboard, is the hot key: the product on the
front page, the one in the sale email, the one every
request asks for. Labs 04 and the capstone stampede on it
on purpose.

## The endpoints

| Method | Path | Does | Cached |
| --- | --- | --- | --- |
| GET | `/health` | Liveness check | No |
| GET | `/` | API name and docs link | No |
| GET | `/products` | The whole list | Yes — `products:list` |
| GET | `/products/{id}` | One product | Yes — `product:{id}` |
| POST | `/products` | Create a product | Invalidates the list |
| PUT | `/products/{id}` | Update a product | Invalidates the product and the list |
| GET | `/cache-stats` | Hits, misses, keys, memory | No |
| POST | `/admin/db-down` | Lab switch: database down | No |
| POST | `/admin/db-up` | Lab switch: database up | No |

Every read answers with an `X-Cache` header — HIT, MISS,
or STALE — so a learner can see which path a request
took. Errors use one envelope, everywhere:

```json
{"error": {"code": "not_found", "message": "Product not found"}}
```

The `/admin/*` endpoints are lab simulation switches,
not part of the real API: they flip the database outage
Lab 05 teaches about.

## The rules, in one place

- The database is the source of truth. The cache only
  ever holds copies.
- A read checks the fresh copy, rebuilds from the
  database on a miss, and serves the stale copy when the
  database is down.
- A write updates the database and invalidates every
  copy it makes stale, in the same request.
- A miss is always safe. A stale read is a deliberate
  choice, labelled STALE. A failed write is never silent.

Next: [The Topology](The-Topology)
