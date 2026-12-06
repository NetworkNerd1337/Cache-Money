#!/usr/bin/env python3
"""Shared helpers for the lab break-it / fix-it scripts.

Every lab's break_it.py lists its replacements as tuples of
``(name, relative_path, correct_text, broken_text)``. "Break" swaps
the correct text for the broken text; "fix" swaps it back. Both
directions are idempotent: running break twice, or fix twice,
reports that the change is already applied instead of failing.

A replacement must match exactly once in its file. If it matches
zero times the change is already applied; if it matches more than
once the script refuses to guess and exits non-zero.
"""

from pathlib import Path


def repo_root() -> Path:
    """The repository root: the parent of the labs/ directory."""
    return Path(__file__).resolve().parent.parent


def apply_replacements(
    root: Path,
    replacements: list,
    direction: str,
    names: list[str] | None = None,
) -> None:
    """Apply replacements in one direction.

    direction is "break" (correct -> broken) or "fix" (broken -> correct).
    names, when given, limits the run to the named replacements.
    """
    if direction not in ("break", "fix"):
        raise ValueError(f"unknown direction: {direction}")
    for name, rel, correct, broken in replacements:
        if names is not None and name not in names:
            continue
        old, new = (correct, broken) if direction == "break" else (broken, correct)
        path = Path(root) / rel
        text = path.read_text(encoding="utf-8")
        count = text.count(old)
        if count == 0:
            print(
                f"[{name}] already {'broken' if direction == 'break' else 'fixed'}: {rel}"
            )
            continue
        if count > 1:
            raise SystemExit(
                f"[{name}] expected 1 occurrence in {rel}, found {count}; refusing to guess"
            )
        path.write_text(text.replace(old, new, 1), encoding="utf-8")
        print(f"[{name}] {'broke' if direction == 'break' else 'fixed'}: {rel}")
