#!/usr/bin/env python3
"""ShelfLife settings, in one place.

The labs change these values — Lab 02 breaks the TTL, Lab 06
breaks the eviction policy — so they live here instead of
scattered through the code. The Compose file's Redis command
must agree with REDIS_MAXMEMORY and REDIS_MAXMEMORY_POLICY;
Lab 06's verify checks exactly that.
"""

# How long a cached product stays fresh, in seconds.
DEFAULT_TTL_SECONDS = 300

# How long the stale copy lives. The stale copy is the
# insurance policy Lab 05 is about: it outlives the fresh
# copy by a day, so there is almost always something to serve
# when the database is down.
STALE_TTL_SECONDS = 86400

# The stampede lock (Lab 04): how long a rebuild holds the
# lock, and how long a waiter polls the cache before giving
# up and reading the database itself.
LOCK_TTL_SECONDS = 5
LOCK_WAIT_ATTEMPTS = 20
LOCK_WAIT_INTERVAL_SECONDS = 0.025

# The cache's size limit and what happens when it is full
# (Lab 06). allkeys-lru evicts the least-recently-used key,
# whatever it is. noeviction refuses new writes instead.
REDIS_MAXMEMORY = "64mb"
REDIS_MAXMEMORY_POLICY = "allkeys-lru"
