# Verification

How this series was verified, what the results were, and what
was not verified live.

## Pinned versions

| Package | Version |
| --- | --- |
| Python | 3.12.3 (local build), 3.13 (CI, Dockerfile) |
| Redis | 8.8.5-alpine (image `redis:8.8.5-alpine`) |
| redis-py | 8.2.0 |
| fastapi | 0.165.2 |
| uvicorn | 0.55.0 |
| httpx | 0.29.0 |
| pytest | 9.2.0 |
| PyYAML | 6.0.4 |

Every pinned version was checked before it was written in:
the Redis tag exists on Docker Hub, the Python packages
exist on PyPI at the pinned versions.

## Local verification

A fresh virtualenv was created and `pip install -r requirements.txt`
run. Then:

- **pytest: all 35 tests pass.** Baseline catalog tests (21:
  seed, catalog CRUD, FakeCache semantics, read-through
  behaviours, API endpoints), one drill per lab (break makes
  verify fail, fix makes it pass), the Lab 00 drill, the
  capstone drill (broken state fails 9 checks), the
  reset-all drill, and the docs checks (wiki Next chain,
  wiki links, README lab table, no forbidden attribution, no
  series ordinals).
- **Full read path on the stand-in:** two reads of one
  product hit the database once; a price changed in the
  database shows up after the TTL passes; a price updated
  through the API shows up immediately; ten simultaneous
  reads of an expired key hit the database once; a cached
  product serves stale while the database is down and a
  never-cached product fails with 503; a small cache evicts
  the cold keys while the hot key survives.
- **Live API:** Uvicorn was started on 127.0.0.1:8000 and
  the read endpoints were curled: `/health` (200),
  `/products` (8 seed products), `/cache-stats` (200),
  `/docs` (200). Writes were exercised through the
  TestClient against the FakeCache (201 on create, update
  invalidates).
- **Break/fix cycle:** every lab's break-it script was run,
  its verify script failed, its fix-it script was run, and
  its verify script passed. The capstone's broken state
  fails exactly nine checks and passes after the fix.
  The reset-all script was run after breaking two labs and
  both labs' verifies passed afterwards.
- **YAML:** every `.yml` file parses, including the Compose
  file and both workflows. **JSON:** `data/seed.json` parses
  (8 products). **Shell:** `bash -n` passes on `run.sh`.
- **Grep:** clean for attribution words, series ordinals,
  and leftover markers outside the tests.

## Bugs found during the build

1. **The FakeCache had no real LRU order.** The first
   draft stamped entries with the fake clock, which only
   moves when a lab moves it — so every entry looked
   equally recent and eviction picked by key name instead
   of by use. Fix: a monotonic access counter, bumped on
   every get and set, drives eviction order.
2. **The Lab 02 live demo was wrong.** The first draft
   changed the price through the API, which invalidates
   the cache — so the new price showed up immediately and
   the TTL bug was invisible. Fix: the demo changes the
   price directly in the database, bypassing the API, the
   way another service updating the price would.
3. **The Lab 06 live demo could not fail.** The first
   draft shrank the live limit to 1 MB, which holds the
   whole catalog many times over — nothing would evict or
   fail. Fix: the demo shrinks the limit to 2 KB, which
   holds about six products, so eight products plus the
   list overflow it.
4. **The Lab 06 and capstone drills could not find the
   Compose file.** The drills copy the catalog code, seed
   data, and lab scripts into a throwaway tree, but the
   Lab 06 and capstone verifies also read
   `docker-compose.yml` — which was never copied. Fix: the
   drills copy the Compose file too (the same bug the
   Lost in Transit build hit with Lab 00).
5. **The fix-it scripts imported the wrong thing.** The
   first draft of `fix_it.py` imported `REPLACEMENTS` from
   `break_it` and reimplemented `apply`; the sibling
   pattern imports `apply` from `break_it` directly. Fix:
   match the sibling exactly.

## What was not verified live

- **Docker Compose stack.** This machine has no Docker
  daemon, so the stack was never started here: no live
  Redis, no live API container. The Compose file, the
  Dockerfile, and the service commands follow the proven
  pattern from the Lost in Transit series (same Compose
  shape, same Dockerfile shape, same loopback-only
  ports). The Redis image tag and the Python base image
  tag were verified to exist. The first live run should
  be Lab 00 on a machine with Docker.
- **CI on GitHub.** The workflows are written from the
  proven pattern used by the earlier series (same actions
  versions, same wiki publish flow), but the CI run itself
  happens after the push.
- **The wiki on GitHub.** The pages live in `docs/wiki/`
  and the Next chain was verified locally; the publish
  happens through the wiki workflow after the push.

## Example outputs

Health check:

```json
{"status": "ok", "version": "1.0.0"}
```

Missing product:

```json
{"error": {"code": "not_found", "message": "Product not found"}}
```

Cache stats after two reads of one product:

```json
{"hits": 1, "misses": 1, "keys": 2, "used_memory": 1710, "evicted_keys": 0, "maxmemory": 0, "maxmemory_policy": "noeviction"}
```

(The `maxmemory` of 0 and `noeviction` policy in that
output are the stand-in's defaults — no limit configured
— not the stack's. The Compose stack runs Redis with a
64 MB limit and `allkeys-lru`.)
