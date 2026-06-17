"""Input handling for /onboard skill."""

from __future__ import annotations

import re
import tempfile
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


SAFE_PATH_RE = re.compile(r"^[a-zA-Z0-9_.~/:@-]+$")
GITHUB_URL_RE = re.compile(r"^https?://github\.com/[\w.-]+/[\w.-]+")


class InputError(Exception):
    pass


@dataclass
class OnboardInput:
    repo_path: Path
    is_git: bool = True
    cloned_from: Optional[str] = None
    repo_name: str = ""


def parse_input(raw: str) -> OnboardInput:
    """Parse and validate onboard input — local path or GitHub URL."""
    raw = raw.strip()
    if not raw:
        raise InputError("No repo path or URL provided")

    if not SAFE_PATH_RE.match(raw):
        raise InputError(f"Input contains invalid characters: {raw}")

    if GITHUB_URL_RE.match(raw):
        return _clone_url(raw)

    path = Path(raw).expanduser().resolve()
    if not path.exists():
        raise InputError(f"Path does not exist: {path}")
    if not path.is_dir():
        raise InputError(f"Path is not a directory: {path}")

    is_git = (path / ".git").exists()
    repo_name = path.name

    return OnboardInput(repo_path=path, is_git=is_git, repo_name=repo_name)


def _clone_url(url: str) -> OnboardInput:
    """Clone a GitHub URL to a temp directory."""
    tmp = Path(tempfile.mkdtemp(prefix="onboard-"))
    try:
        subprocess.run(
            ["git", "clone", "--depth", "1", url, str(tmp / "repo")],
            check=True, capture_output=True, timeout=60,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        raise InputError(f"Failed to clone {url}: {e}")

    repo_path = tmp / "repo"
    repo_name = url.rstrip("/").split("/")[-1].removesuffix(".git")
    return OnboardInput(repo_path=repo_path, is_git=True, cloned_from=url, repo_name=repo_name)
