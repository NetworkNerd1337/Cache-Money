# Roadmap

Where this series goes next. Items are in rough order;
nothing here is promised on a date.

## Done

- The reference catalog: ShelfLife on Redis, in-memory
  cache stand-in for the verify scripts and tests.
- Labs 00 to 06 and the capstone, each with break-it, fix-it,
  and verify scripts.
- CI drills that prove every break fails and every fix
  passes.
- The wiki: one page per lab plus reference pages.

## Next

- **A cache warming lab.** Preloading the hot keys on
  deploy, so the customers after a restart do not all miss
  at once, the stampede Lab 04 teaches, prevented instead
  of survived.
- **A write-through lab.** Updating the cache in the same
  request as the database, versus invalidating: when the
  extra write is worth it, and what happens when it fails
  halfway.
- **A second cache.** A local in-process cache in front of
  Redis: two levels, two TTLs, and what invalidation looks
  like when the copies live in two places.
- **A Redis Cluster lab.** What changes when the cache is
  three nodes instead of one: key hashing, a node going
  down, and why the stampede lock needs care across nodes.
- **A second data set.** A second seed file (a different
  shop, or bigger catalog) so learners can re-run the labs
  against unfamiliar data.

## Not planned

- A real payment provider. The catalog sells nothing for
  real: the series teaches caching, not commerce.
- Persistence. Redis runs with no append-only file on
  purpose: the cache is a copy, and a restart refilling it
  from the database is the correct behaviour.
- Deployment. The stack runs on `127.0.0.1` and that is
  enough.

Next: [Reading Order](Reading-Order)
