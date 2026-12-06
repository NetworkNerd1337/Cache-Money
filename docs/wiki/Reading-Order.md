# Reading Order

Read the labs in order the first time through: each one
assumes the previous one. Lab 00 sets up the stack, Lab 01
teaches the read path, and every lab after it breaks one
piece of that path.

1. [Lab 00 — Setup](Lab-00-Setup): get the stack running.
2. [Lab 01 — First cache](Lab-01-First-Cache): cache-aside,
   the pattern everything rests on.
3. [Lab 02 — TTL and expiry](Lab-02-TTL-Expiry): copies
   need a lifetime.
4. [Lab 03 — Invalidation](Lab-03-Invalidation): writes
   must delete the copies they make stale.
5. [Lab 04 — Cache stampede](Lab-04-Cache-Stampede): one
   reader rebuilds, the rest wait.
6. [Lab 05 — Stale reads and consistency](Lab-05-Stale-Reads):
   serve stale before failing.
7. [Lab 06 — Eviction and memory](Lab-06-Eviction-Memory):
   a finite cache must make room.
8. [Capstone — Flash sale](Capstone-Flash-Sale): all five
   bugs at once.

After the labs, the reference pages:

- [The Catalog](The-Catalog): the data, the endpoints,
  and the rules in one place.
- [The Topology](The-Topology): every key, TTL, and
  service in the stack.
- [Troubleshooting](Troubleshooting): what to do when
  stuck.
- [FAQ](FAQ) and [Glossary](Glossary): the short
  answers and the vocabulary.

Next: [Contents](Contents)
