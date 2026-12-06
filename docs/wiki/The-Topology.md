# The Topology

Every key, every TTL, and every service in the ShelfLife
stack, in one place. The source of truth is
`shelflife/reads.py` for the read path,
`shelflife/config.py` for the settings, and
`docker-compose.yml` for the stack.

## Services

| Service | Image | Port | Does |
| --- | --- | --- | --- |
| `redis` | `redis:8.8.5-alpine` | 6379 | The cache |
| `api` | built from `services/Dockerfile` | 8000 | The catalog API |

Both publish on `127.0.0.1` only. The catalog database is
a SQLite file inside the API container, reseeded from
`data/seed.json` whenever it is empty.

## Keys

| Key | TTL | Holds |
| --- | --- | --- |
| `product:P-1001` | 300s | One product, fresh |
| `product:P-1001:stale` | 24h | One product, stale copy |
| `products:list` | 300s | The whole list, fresh |
| `products:list:stale` | 24h | The whole list, stale copy |
| `lock:product:P-1001` | 5s | The stampede lock for a rebuild |

## The read path, step by step

1. `GET product:P-1001`. A hit returns the cached value —
   the database is never touched.
2. On a miss, the reader takes the rebuild lock
   (`SET lock:product:P-1001 1 NX EX 5`). The reader that
   wins reads the database and writes the fresh copy (TTL
   300s) and the stale copy (TTL 24h).
3. Readers that lose the lock wait briefly, polling the
   cache. If the fresh copy appears, they return it. If
   nobody fills it in time, they read the database
   themselves.
4. If the database raises while rebuilding, the stale copy
   is served with `X-Cache: STALE`. If nothing is cached,
   the read fails with a 503.

## The write path, step by step

1. `PUT /products/P-1001` updates the database.
2. The write deletes four keys: the product's fresh and
   stale copies, and the list's fresh and stale copies.
3. The next read misses, rebuilds from the database, and
   serves the new value.

## Redis settings

Redis runs with `--maxmemory 64mb --maxmemory-policy
allkeys-lru`, set in the Compose file and mirrored in
`shelflife/config.py`. When the cache is full, the
least-recently-used key is evicted to make room.

Next: [Troubleshooting](Troubleshooting)
