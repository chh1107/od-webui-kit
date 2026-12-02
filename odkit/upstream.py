"""Fetch third-party skill repositories at their pinned commits."""

from __future__ import annotations

import subprocess
from pathlib import Path

from .curation import Upstream


class FetchError(RuntimeError):
    pass


def _git(*args: str, cwd: Path | None = None) -> str:
    try:
        res = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True)
    except FileNotFoundError as exc:
        raise FetchError("git is not installed") from exc
    except subprocess.CalledProcessError as exc:
        raise FetchError(f"git {' '.join(args)} failed: {exc.stderr.strip()}") from exc
    return res.stdout.strip()


def head(path: Path) -> str | None:
    if not (path / ".git").exists():
        return None
    try:
        return _git("rev-parse", "HEAD", cwd=path)
    except FetchError:
        return None


def status(up: Upstream) -> str:
    """'ok', 'missing' or 'mismatch:<sha>'."""
    sha = head(up.path)
    if sha is None:
        return "missing"
    return "ok" if sha.startswith(up.commit) or up.commit.startswith(sha) else f"mismatch:{sha}"


def fetch(up: Upstream) -> str:
    """Ensure ``up.path`` is a checkout of ``up.repo`` at ``up.commit``. Returns the commit."""
    if not (up.path / ".git").exists():
        up.path.parent.mkdir(parents=True, exist_ok=True)
        _git("init", "-q", str(up.path))
        _git("remote", "add", "origin", up.repo, cwd=up.path)
    if status(up) != "ok":
        # Shallow fetch of exactly the pinned commit (GitHub allows fetching by SHA).
        try:
            _git("fetch", "-q", "--depth", "1", "origin", up.commit, cwd=up.path)
        except FetchError:
            _git("fetch", "-q", "origin", cwd=up.path)
        _git("checkout", "-q", "--detach", up.commit, cwd=up.path)
    return _git("rev-parse", "HEAD", cwd=up.path)


def latest(up: Upstream) -> str:
    """Commit of the remote default branch (for `fetch.py --latest`)."""
    out = _git("ls-remote", up.repo, "HEAD")
    if not out:
        raise FetchError(f"could not resolve HEAD of {up.repo}")
    return out.split()[0]
