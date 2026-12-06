"""Docs checks: the wiki's Next chain is closed, every wiki link
resolves, the README's lab table matches the labs on disk, the
repo carries no attribution and no series ordinals.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIKI = ROOT / "docs" / "wiki"

LAB_DIRS = sorted(
    d.name
    for d in (ROOT / "labs").iterdir()
    if d.is_dir() and d.name[:2].isdigit()
)

# Series-position language: ordinals, counts, and "final" applied
# to the series itself. Per-series counts ("8 labs") are stable
# facts about one series and are not covered here.
ORDINAL_PATTERNS = [
    re.compile(
        r"\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth"
        r"|eleventh|twelfth|thirteenth)\s+(lab|series)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bthe\s+\w+\s+lab in the series\b", re.IGNORECASE),
    re.compile(r"\bseries in the lab collection\b", re.IGNORECASE),
    re.compile(r"\band final\b", re.IGNORECASE),
    re.compile(r"\bafter\s+\[Breaking Prod\]\(https://github\.com/NetworkNerd1337/Breaking-Prod\)", re.IGNORECASE),
]


def wiki_pages() -> dict[str, Path]:
    return {p.stem: p for p in WIKI.glob("*.md")}


def next_target(text: str) -> str | None:
    """The page a wiki page's Next link points at, or None."""
    match = re.search(r"^Next: \[.*?\]\(/?([^)/#]+?)(?:\.md)?\)", text, re.M)
    if match:
        return match.group(1)
    return None


def test_wiki_next_chain_is_closed():
    pages = wiki_pages()
    assert len(pages) == 19, f"expected 19 wiki pages, found {len(pages)}"
    targets = {}
    for stem, path in pages.items():
        target = next_target(path.read_text(encoding="utf-8"))
        assert target is not None, f"{stem} has no Next link"
        assert target in pages, f"{stem} links Next to missing page {target}"
        targets[stem] = target
    # Walk the chain from Home: it must visit every page exactly once.
    seen = ["Home"]
    while targets[seen[-1]] != "Home":
        seen.append(targets[seen[-1]])
        assert len(seen) <= len(pages), "Next chain loops without visiting all pages"
    assert sorted(seen) == sorted(pages), (
        f"Next chain misses pages: {sorted(set(pages) - set(seen))}"
    )


def test_wiki_links_resolve():
    pages = wiki_pages()
    for stem, path in pages.items():
        text = path.read_text(encoding="utf-8")
        for match in re.finditer(r"\[[^\]]*\]\(([^)]+)\)", text):
            target = match.group(1)
            if target.startswith("http") or target.startswith("#"):
                continue
            name = Path(target).stem
            resolved = (WIKI / target).resolve()
            assert name in pages or resolved.exists(), (
                f"{stem} links to missing target {target}"
            )


def test_readme_lab_table_matches_labs_on_disk():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for lab in LAB_DIRS:
        assert lab in readme, f"README does not mention lab {lab}"
    assert "capstone" in readme.lower()


def test_no_forbidden_attribution():
    forbidden = ["Muse", "Co-authored-by", "Built by Muse"]
    for path in ROOT.rglob("*"):
        if path.is_dir() or "__pycache__" in path.parts:
            continue
        if ".venv" in path.parts or ".git" in path.parts:
            continue
        if path.suffix not in {".md", ".py", ".txt", ".yml", ".sh", ".json"}:
            continue
        if "tests" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for word in forbidden:
            assert word not in text, f"{path} contains {word!r}"


def test_no_series_ordinals_or_counts():
    for path in ROOT.rglob("*"):
        if path.is_dir() or "__pycache__" in path.parts:
            continue
        if ".venv" in path.parts or ".git" in path.parts:
            continue
        if path.suffix not in {".md", ".py", ".yml"}:
            continue
        if "tests" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in ORDINAL_PATTERNS:
            match = pattern.search(text)
            assert match is None, (
                f"{path} uses series-position language: {match.group(0)!r}"
            )
