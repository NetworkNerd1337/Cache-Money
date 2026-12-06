# FAQ

## Do I need Docker?

Yes, for the live stack: Redis runs in a container. The
verify scripts and the tests do not need it — they run
against the in-memory cache stand-in.

## Do I need to know Redis already?

No. Lab 00 assumes nothing, and each lab explains the
concept in plain language before it breaks anything. Some
Python helps.

## How long does a lab take?

About 30–45 minutes each. The capstone takes a bit longer
— it is five bugs at once.

## What if I break something I cannot fix?

Run the lab's `fix_it.py`, or `python labs/reset-all.py`
to restore the whole catalog. `docker compose down` wipes
the catalog database and starts fresh from the seed.

## Where do I start?

Lab 00, then the labs. The capstone pulls the other labs
together.

## Why does the API run without Redis?

The cache is an accelerator, not a requirement. With no
`REDIS_URL` set the API runs on the in-memory stand-in,
so the endpoints work and the verify scripts and tests
run. The database is the source of truth — the cache only
ever makes reads faster.

## Why keep a stale copy at all?

Because the database goes down and the fresh copy
expires, and those two things happen together more often
than anyone plans for. The stale copy is a day old at
worst, and a day-old price beats an error page. Lab 05
is the whole argument.

## Is the cache ever the source of truth?

No. Not in this series, not in a real system built this
way. The cache holds copies. Copies can be wrong — stale,
missing, evicted — and every lab is about one way a copy
goes wrong. If a value exists only in the cache, it is
already lost.

## What does `X-Cache: STALE` mean?

The fresh copy was gone and the database was down, so the
API served the stale copy and said so. The value might be
out of date. It is an honest answer to a bad situation,
not a silent one.

Next: [Glossary](Glossary)
