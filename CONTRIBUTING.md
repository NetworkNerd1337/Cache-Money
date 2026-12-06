# Contributing

This series is a teaching repo: every change should make the labs
clearer, more correct, or more fun to break and fix.

## What belongs here

- Fixes to lab instructions that are wrong or unclear.
- Fixes to the reference catalog where its behaviour contradicts what a lab teaches.
- New check-your-work cases in a lab's `verify.py`.
- Improvements to the wiki that help a learner who is stuck.

## What does not belong here

- New labs outside the 8-lab structure, unless they replace an
  existing one.
- Features in the reference catalog that no lab teaches. The
  app is deliberately small.
- Production hardening (real auth, clustering, deployment). The catalog is a teaching tool, not a product.

## How to contribute

1. Open an issue describing the problem, or the lab you want to
   improve. Small, specific issues get answered fastest.
2. Fork the repo and work on a branch.
3. Run the tests before you open a pull request:

   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest tests/ -q -p no:cacheprovider
   ```

4. Keep the lab loop intact: after your change, every lab's
   break-it script must still make its verify script fail, and
   every fix-it script must still make it pass. The drills in
   `tests/test_labs.py` check exactly that — if they go red, the
   change broke a lab.

## Style

- Plain language, no jargon without an explanation.
- Every lab README follows the same shape: goal, concept,
  break it, fix it, check your work, what you learned.
- No attribution to any AI assistant anywhere: no credit lines
  naming one, in any file or commit message. The repo reads as
  Ryan's project.
