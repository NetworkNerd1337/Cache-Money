# Maintaining This Wiki

This wiki is a mirror of `docs/wiki/` in the repository.
Never edit pages in the wiki editor: the next push
overwrites them. To change a page, edit the file under
`docs/wiki/` and open a pull request.

## Publishing

The `Publish Wiki` workflow mirrors `docs/wiki/` into the
GitHub wiki on every push to `main` that touches those
pages, and on manual dispatch. It needs the wiki's git
repository to exist, which happens when the first page is
created in the Wiki tab on GitHub.

## The sidebar and footer

`_Sidebar.md` is the navigation shown on every page, and
`_Footer.md` is the line at the bottom of every page. Neither one
has a Next link, and neither is part of the Next chain. When you
add a page, add it to the sidebar too.

## The Next chain

Every page ends with a `Next:` link, and the links form
one closed loop through all 19 pages:

Home → Lab 00 → Lab 01 → Lab 02 → Lab 03 → Lab 04 →
Lab 05 → Lab 06 → Capstone → The Catalog → The Topology →
Troubleshooting → FAQ → Glossary → Contributing → Roadmap
→ Reading Order → Contents → Maintaining This Wiki → Home

When adding a page, splice it into the chain: point the
previous page at it, and point it at the page the previous
page used to point at. The docs checks in
`tests/test_docs.py` verify the chain is closed and every
link resolves, run the tests before pushing.

## Style

- Plain language, no jargon without an explanation.
- Lab pages follow the lab READMEs: concept, break it,
  fix it, check your work.
- Code samples are the exact commands from the lab
  READMEs, so a learner can copy them.

Next: [Home](Home)
