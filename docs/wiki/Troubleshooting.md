# Troubleshooting

Stuck? Start here.

## The API answers 503 on every read

The database is down — either the admin switch is on, or
the SQLite file is missing. Check with
`curl -s http://127.0.0.1:8000/cache-stats`: if the cache
holds the products, reads should still answer STALE. Bring
the database back with
`curl -s -X POST http://127.0.0.1:8000/admin/db-up`, or
restart the API container to reseed.

## A price change does not show up

Two causes, two labs. If the copy's TTL has not run out
yet, wait it out — or check `TTL product:P-1001` in
`redis-cli`. If the copy never expires, the TTL is missing
(Lab 02). If the change went through the API and the copy
is still there, the write did not invalidate (Lab 03).
Check which one with `redis-cli TTL` and
`redis-cli EXISTS`.

## Every request is a MISS

The read path is not consulting the cache (Lab 01), or
the cache is empty because the API restarted without
Redis. Check `/cache-stats`: if `keys` is 0 after a read,
the cache is not being written to; if `hits` is 0 after
two identical reads, the cache is not being read.

## Redis refuses writes: OOM command not allowed

The cache is full and the policy is `noeviction` (Lab 06).
Check `redis-cli INFO memory` for `used_memory` and
`maxmemory`, and `CONFIG GET maxmemory-policy`. Put the
policy back to `allkeys-lru` and restart the API — or
raise the limit, if the working set genuinely needs it.

## `docker compose up` fails: port already in use

Something is already listening on 6379 or 8000 — usually
a previous copy of the stack, or a local Redis. Find it
with `docker compose ps` and `docker compose down`, or
check for a local server with `redis-cli ping` and
`curl -s http://127.0.0.1:8000/health` before the stack
is up.

## A verify script fails after a fix

Run the lab's `fix_it.py` again, then the verify. If it
still fails, reset everything with
`python labs/reset-all.py` and start the lab over — a
break from an earlier lab may still be applied. The drills
in `tests/test_labs.py` prove each break fails and each
fix passes, so a failing verify on a clean tree means the
code was edited by hand somewhere the lab did not expect.

## The API starts but Redis is unreachable

With no `REDIS_URL` set, or a Redis that does not answer,
the API warns and runs on the in-memory stand-in. That is
the degraded mode the labs teach about — the endpoints
work, but nothing is shared between restarts. Start the
stack with `docker compose up -d` and check
`docker compose exec redis redis-cli ping`.

Next: [FAQ](FAQ)
