# Cache Money

Caching, learned by breaking it. One small catalog, eight
labs, one real thing broken and fixed in each.

The reference app is **ShelfLife**: a small online-store
product catalog. A FastAPI API reads products through a
Redis cache, backed by a SQLite database. Docker Compose,
pure Python, runs on any laptop.

## Quick start

```bash
git clone https://github.com/NetworkNerd1337/Cache-Money.git
cd Cache-Money
docker compose up -d
```

Wait for Redis (poll, do not guess), then ask for a
product twice:

```bash
for _ in $(seq 1 30); do
  if docker compose exec redis redis-cli ping 2>/dev/null | grep -q PONG; then
    echo "redis is up"
    break
  fi
  sleep 2
done
curl -s http://127.0.0.1:8000/products/P-1001 -D - -o /dev/null | grep -i x-cache
curl -s http://127.0.0.1:8000/products/P-1001 -D - -o /dev/null | grep -i x-cache
```

The first request answers `X-Cache: MISS`, the second
`X-Cache: HIT`. Lab 00 walks through all of this in
detail.

## The labs

| Lab | Title | What breaks |
| --- | --- | --- |
| 00 | [Setup](Lab-00-Setup) | Nothing (get the stack running) |
| 01 | [First cache](Lab-01-First-Cache) | The read path never consults the cache, so every request hits the database |
| 02 | [TTL and expiry](Lab-02-TTL-Expiry) | The fresh copy is written with no TTL, so a price change never shows up |
| 03 | [Invalidation](Lab-03-Invalidation) | Writes stop invalidating, so the old copies keep serving |
| 04 | [Cache stampede](Lab-04-Cache-Stampede) | The rebuild lock is gone, so ten readers hit the database at once |
| 05 | [Stale reads and consistency](Lab-05-Stale-Reads) | The stale fallback is gone, so a database blip takes the storefront down |
| 06 | [Eviction and memory](Lab-06-Eviction-Memory) | The policy becomes noeviction, so a full cache refuses new writes |
| Capstone | [Flash sale](Capstone-Flash-Sale) | All five bugs at once, on the biggest sale day |

## How a lab works

1. **Break it**: run the lab's `break_it.py`.
2. **See it fail**: ask for a product, watch the `X-Cache`
   header and `/cache-stats`.
3. **Fix it**: edit the code, following the fix-it steps.
4. **Prove it**: run the lab's `verify.py`. All checks green
   means the lab is done. The verify scripts run against a
   small in-memory stand-in for Redis, so they work
   without Docker.

Stuck? A lab's `fix_it.py` applies the fix for you. To undo
every lab's break at once: `python labs/reset-all.py`.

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

Next: [Lab 00: Setup](Lab-00-Setup)
