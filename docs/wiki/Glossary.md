# Glossary

**Cache** — A fast store that holds copies of things the
database already holds, so reads do not have to hit the
database every time.

**Cache-aside** — The pattern this series teaches: the
application checks the cache, reads the database on a
miss, and stores the copy. Also called lazy loading.

**Hit** — A read that found the value in the cache. The
database was not touched.

**Miss** — A read that did not find the value in the
cache, so the database was read and the cache refilled.

**TTL (time to live)** — How long a cached copy is
allowed to live, in seconds. When it runs out the copy is
thrown away.

**Fresh copy** — The cached value the API serves day to
day. It carries the 300-second TTL.

**Stale copy** — The previous fresh copy, kept for a day.
Served only when the fresh copy is gone and the database
is down. Labelled STALE so nobody is misled.

**Invalidation** — Deleting cached copies when a write
changes the truth, so the next read rebuilds from the
database.

**Hot key** — A key everybody wants at the same time. The
keyboard, `product:P-1001`, is this store's hot key.

**Stampede (thundering herd)** — What happens when a hot
key expires under load: every reader misses at once and
every one hits the database.

**Lock** — A short-lived cache key that lets one reader
rebuild while the rest wait for the cache. Set with `NX`
(only if it does not exist) and a short expiry.

**Eviction** — Deleting keys to make room when the cache
is full. The policy decides which key goes.

**LRU (least recently used)** — The eviction rule that
removes the key nobody has touched for longest.

**maxmemory** — Redis's memory limit. Past it, the
eviction policy decides what happens.

**noeviction** — The policy that refuses new writes past
the memory limit instead of evicting.

**Working set** — The keys your traffic actually touches.
The cache only needs to be big enough to hold it, plus
headroom.

**Read-your-writes** — The guarantee that after you change
something, your next read shows the change.

**Stale-while-revalidate** — Serving the stale copy while
a fresh one is rebuilt in the background. This series
serves stale on database failure, which is the simpler
version of the same idea.

Next: [Contributing](Contributing)
