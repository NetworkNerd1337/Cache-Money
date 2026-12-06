# Lab 00 — Setup

Get the stack running and prove a request hits the cache.

## Goal

Start Redis and the ShelfLife API with Docker Compose,
and watch one product request go through the cache.

## The stack

Two services, both on `127.0.0.1` only:

| Service | Image | Port | Does |
| --- | --- | --- | --- |
| `redis` | `redis:8.8.5-alpine` | 6379 | The cache |
| `api` | built from `services/Dockerfile` | 8000 | The catalog API |

Redis runs with a 64 MB limit and `allkeys-lru` eviction
— the settings Lab 06 teaches. The catalog database is a
SQLite file the API creates on first start, seeded from
`data/seed.json` whenever it is empty, so
`docker compose down` starts fresh.

## Do it

Create the virtualenv and install the dependencies (the
verify scripts and the tests need them too):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Start the stack:

```bash
docker compose up -d
```

Wait for Redis (poll, do not guess):

```bash
for _ in $(seq 1 30); do
  if docker compose exec redis redis-cli ping 2>/dev/null | grep -q PONG; then
    echo "redis is up"
    break
  fi
  sleep 2
done
```

Then ask for a product twice and watch the cache:

```bash
curl -s http://127.0.0.1:8000/products/P-1001 -D - -o /dev/null | grep -i x-cache
curl -s http://127.0.0.1:8000/products/P-1001 -D - -o /dev/null | grep -i x-cache
curl -s http://127.0.0.1:8000/cache-stats
```

The first request answers `X-Cache: MISS` — the product
was not cached, so the API read the database and filled
the cache. The second answers `X-Cache: HIT` — the database
was never touched. `/cache-stats` shows the hits and misses
counting up.

## No Docker? No problem — mostly

The API also runs on its own, outside Docker:

```bash
./run.sh
```

With no `REDIS_URL` set it runs on the in-memory cache
stand-in, so the endpoints work and the verify scripts and
tests run. The live Redis, the `redis-cli` commands, and
the management-style inspection in the later labs need the
real stack — that is Lab 00's one Docker-only part.

## Check your work

```bash
python labs/00-setup/verify.py
```

The checks prove the stack files are right, the cache
answers, and the API lists the 8 seed products. This lab
has no break-it script — there is nothing to break yet.
