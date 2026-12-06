"""Lab drills: for each lab, the break script must make the verify
script fail, and the fix script must make it pass again.

Each drill works on a throwaway copy of the catalog code, the
seed data, and the lab scripts, so the repo itself is never broken
by the tests. The scripts run in subprocesses with the same Python
that runs pytest, so they see the same installed packages.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
LABS = [
    "01-first-cache",
    "02-ttl-expiry",
    "03-invalidation",
    "04-cache-stampede",
    "05-stale-reads",
    "06-eviction-memory",
]
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache")


def run_script(script: Path, root: Path) -> subprocess.CompletedProcess:
    """Run a lab script against a copied tree and return the result."""
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run(
        [sys.executable, str(script), "--root", str(root)],
        capture_output=True,
        text=True,
        cwd=root,
        env=env,
        timeout=120,
    )


def copy_tree(tmp_path: Path, *names: str) -> Path:
    dest = tmp_path / "repo"
    for name in names:
        shutil.copytree(ROOT / name, dest / name, ignore=IGNORE)
    return dest


@pytest.mark.parametrize("lab", LABS)
def test_lab_drill(tmp_path, lab):
    dest = copy_tree(tmp_path, "shelflife", "data", "labs")
    # Lab 06's verify also reads the Compose file, so copy it too.
    if lab == "06-eviction-memory":
        shutil.copy(ROOT / "docker-compose.yml", dest / "docker-compose.yml")
    verify = dest / "labs" / lab / "verify.py"
    break_it = dest / "labs" / lab / "break_it.py"
    fix_it = dest / "labs" / lab / "fix_it.py"

    result = run_script(verify, dest)
    assert result.returncode == 0, f"clean verify failed:\n{result.stdout}"

    result = run_script(break_it, dest)
    assert result.returncode == 0, f"break_it failed:\n{result.stdout}\n{result.stderr}"

    result = run_script(verify, dest)
    assert result.returncode != 0, (
        f"verify passed on the broken catalog — the break did nothing:\n{result.stdout}"
    )

    result = run_script(fix_it, dest)
    assert result.returncode == 0, f"fix_it failed:\n{result.stdout}\n{result.stderr}"

    result = run_script(verify, dest)
    assert result.returncode == 0, f"verify failed after fix:\n{result.stdout}"


def test_lab_00_verify(tmp_path):
    """Lab 00 has no break — its verify just proves the setup works."""
    dest = copy_tree(tmp_path, "shelflife", "data", "labs")
    # Lab 00's verify also reads the Compose file, so copy it too.
    shutil.copy(ROOT / "docker-compose.yml", dest / "docker-compose.yml")
    result = run_script(dest / "labs" / "00-setup" / "verify.py", dest)
    assert result.returncode == 0, f"lab 00 verify failed:\n{result.stdout}"


def test_capstone_drill(tmp_path):
    dest = copy_tree(tmp_path, "shelflife", "data", "labs", "capstone")
    # The capstone verify also reads the Compose file, so copy it too.
    shutil.copy(ROOT / "docker-compose.yml", dest / "docker-compose.yml")
    verify = dest / "capstone" / "verify.py"
    break_it = dest / "capstone" / "break_it.py"
    fix_it = dest / "capstone" / "fix_it.py"

    result = run_script(verify, dest)
    assert result.returncode == 0, f"clean capstone verify failed:\n{result.stdout}"

    result = run_script(break_it, dest)
    assert result.returncode == 0, f"capstone break_it failed:\n{result.stdout}\n{result.stderr}"

    result = run_script(verify, dest)
    assert result.returncode != 0, (
        f"capstone verify passed on the broken catalog:\n{result.stdout}"
    )
    assert result.stdout.count("[FAIL]") >= 5, (
        f"expected at least 5 failing checks on the broken capstone:\n{result.stdout}"
    )

    result = run_script(fix_it, dest)
    assert result.returncode == 0, f"capstone fix_it failed:\n{result.stdout}\n{result.stderr}"

    result = run_script(verify, dest)
    assert result.returncode == 0, f"verify failed after fix:\n{result.stdout}"


def test_reset_all_restores_the_catalog(tmp_path):
    dest = copy_tree(tmp_path, "shelflife", "data", "labs")
    # Lab 06's verify also reads the Compose file, so copy it too.
    shutil.copy(ROOT / "docker-compose.yml", dest / "docker-compose.yml")
    assert run_script(dest / "labs" / "01-first-cache" / "break_it.py", dest).returncode == 0
    assert run_script(dest / "labs" / "06-eviction-memory" / "break_it.py", dest).returncode == 0
    result = subprocess.run(
        [sys.executable, str(dest / "labs" / "reset-all.py")],
        capture_output=True,
        text=True,
        cwd=dest,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        timeout=120,
    )
    assert result.returncode == 0, f"reset-all failed:\n{result.stdout}\n{result.stderr}"
    result = run_script(dest / "labs" / "01-first-cache" / "verify.py", dest)
    assert result.returncode == 0, f"lab 01 verify failed after reset:\n{result.stdout}"
    result = run_script(dest / "labs" / "06-eviction-memory" / "verify.py", dest)
    assert result.returncode == 0, f"lab 06 verify failed after reset:\n{result.stdout}"
