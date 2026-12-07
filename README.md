# Cache Money

![Python](https://img.shields.io/badge/Python-3.12%2B-blue)
![Redis](https://img.shields.io/badge/Redis-8.8-DC382D)
![License](https://img.shields.io/badge/License-Apache--2.0-blue)

Caching, learned by breaking it. One small catalog, eight
labs, one real thing broken and fixed in each.

The reference app is **ShelfLife**: a small online-store
product catalog. A FastAPI API reads products through a
Redis cache, backed by a SQLite database. Docker Compose,
pure Python, runs on any laptop. Each lab breaks one thing
about how caching works (the lookup, the TTL, the
invalidation, the stampede, the stale copy, the eviction)
and you fix it, then prove it with a script.

## Quick start

```bash
git clone https://github.com/NetworkNerd1337/Cache-Money.git
cd Cache-Money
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

The first request answers `X-Cache: MISS`, the second
`X-Cache: HIT`. Lab 00 walks through all of this in
detail.

For the verify scripts and the tests:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## The labs

| Lab | Title | What breaks |
| --- | --- | --- |
| 00-setup | Setup | Nothing (get the stack running) |
| 01-first-cache | First cache | The read path never consults the cache, so every request hits the database |
| 02-ttl-expiry | TTL and expiry | The fresh copy is written with no TTL, so a price change never shows up |
| 03-invalidation | Invalidation | Writes stop invalidating, so the old copies keep serving |
| 04-cache-stampede | Cache stampede | The rebuild lock is gone, so ten readers hit the database at once |
| 05-stale-reads | Stale reads and consistency | The stale fallback is gone, so a database blip takes the storefront down |
| 06-eviction-memory | Eviction and memory | The policy becomes noeviction, so a full cache refuses new writes |
| capstone | Flash sale | All five bugs at once, on the biggest sale day |

## How a lab works

```mermaid
flowchart LR
    classDef charcoal fill:#1A1A1A,stroke:#C9A86A,color:#F5F1E8
    classDef green fill:#1A1A1A,stroke:#4ADE80,color:#4ADE80
    classDef bronze fill:#1A1A1A,stroke:#C9A86A,color:#C9A86A
    classDef blue fill:#1A1A1A,stroke:#38BDF8,color:#38BDF8
    A[Break it]:::green --> B[See it fail]:::blue
    B --> C[Fix it]:::bronze
    C --> D[Prove it]:::green
    D -->|verify.py green| A
    class A,B,C,D charcoal
```

1. **Break it**: run the lab's `break_it.py`. It changes one
   small piece of the catalog, the way a real mistake would.
2. **See it fail**: ask for a product, watch the `X-Cache`
   header and `/cache-stats`, and see the wrong behaviour
   with your own eyes. Every lab README shows the exact
   commands.
3. **Fix it**: edit the code, following the fix-it steps.
4. **Prove it**: run the lab's `verify.py`. All checks green
   means the lab is done. The verify scripts run against a
   small in-memory stand-in for Redis
   (`shelflife/cache.py`), so they work without Docker.

Stuck? A lab's `fix_it.py` applies the fix for you, try it by
hand first. To undo every lab's break at once:
`python labs/reset-all.py`.

## Answers

**Spoiler warning.** Every lab folder has a `fix_it.py` that applies the finished fix for that lab, and `capstone/fix_it.py` fixes every fault in the capstone. They live on the `main` branch, not a separate one, and the repo's CI runs them.

Opening one gives away that lab's answer, and running one skips the exercise. `break_it.py` only sets up the fault, so it is safe to run. Each lab's README walks through its own steps, so reading ahead in a lab can give those away too.

Try each lab on your own first. Using these when you are truly stuck is fine.

## The series

This is one of six labs in the Application Platform Series. Same formula every time: one thing, built up lab by lab, on your laptop, for $0. Pick any of them, start at Lab 00, and go in order inside that repo. You don't need to have done the others first.

- [404 Not Found](https://github.com/NetworkNerd1337/404-Not-Found): APIs and backends with FastAPI (versioning, pagination, rate limits)
- [Lost in Transit](https://github.com/NetworkNerd1337/Lost-in-Transit): message queues with RabbitMQ (dead letters, retries, durability)
- **Cache Money** (this repo): caching with Redis (TTLs, stampedes, stale reads)
- [Trust No One](https://github.com/NetworkNerd1337/Trust-No-One): identity, auth and secrets with Keycloak and Vault
- [Hack Yourself](https://github.com/NetworkNerd1337/Hack-Yourself): web app security, attacking and then patching a vulnerable shop
- [Run It Again](https://github.com/NetworkNerd1337/Run-It-Again): configuration management with Ansible (idempotency, drift, roles)

More series live on the [Learning Labs](https://ryanthomashuff.com/learning-labs/) page.

## The catalog at a glance

| Key | TTL | Holds |
| --- | --- | --- |
| `product:P-1001` | 300s | One product, fresh |
| `product:P-1001:stale` | 24h | One product, stale copy |
| `products:list` | 300s | The whole list, fresh |
| `products:list:stale` | 24h | The whole list, stale copy |
| `lock:product:P-1001` | 5s | The stampede lock for a rebuild |

The database is the source of truth; the cache only ever
holds copies. A read checks the fresh copy, rebuilds from
the database on a miss (one reader holds the lock, the
rest wait), and serves the stale copy when the database is
down. A write updates the database and invalidates every
copy it makes stale.

## FAQ

**Do I need Docker?**
Yes, for the live stack: Redis runs in a container. The
verify scripts and the tests do not need it. They run
against the in-memory cache stand-in.

**Do I need to know Redis already?**
No. Lab 00 assumes nothing, and each lab explains the concept
in plain language before it breaks anything. Some Python helps.

**How long does a lab take?**
About 30 to 45 minutes each. The capstone takes a bit longer; it
is five bugs at once.

**What if I break something I cannot fix?**
Run the lab's `fix_it.py`, or `python labs/reset-all.py` to
restore the whole catalog. `docker compose down` wipes the
catalog database and starts fresh from the seed.

**Where do I start?**
Lab 00, then the labs. The capstone pulls the other labs
together.

## License

Apache-2.0. See [LICENSE](LICENSE).
