"""Stage 'Pin': clone the base repo at the fixed commit (no network later)."""
from __future__ import annotations
import subprocess
from pathlib import Path
from . import BASE_COMMIT, BASE_REPO


def run(cmd, cwd=None, check=True, **kw):
    return subprocess.run(cmd, cwd=cwd, check=check, text=True, capture_output=True, **kw)


def pin(dest: Path, repo: str = BASE_REPO, commit: str = BASE_COMMIT) -> Path:
    if not (dest / ".git").exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        run(["git", "init", "-q", str(dest)])
        run(["git", "remote", "add", "origin", repo], cwd=dest)
        run(["git", "fetch", "-q", "--depth", "1", "origin", commit], cwd=dest)
    run(["git", "checkout", "-q", "--force", commit], cwd=dest)
    head = run(["git", "rev-parse", "HEAD"], cwd=dest).stdout.strip()
    if head != commit:
        raise RuntimeError(f"expected {commit}, got {head}")
    return dest
