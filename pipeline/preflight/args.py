"""Argument parsing for /preflight skill."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


SAFE_PATH_RE = re.compile(r"^[a-zA-Z0-9_.~/ -]+$")


@dataclass
class PreflightArgs:
    repo_path: Optional[Path] = None
    live_demo: Optional[str] = None
    mode: str = "repo"  # repo | live | full


class ArgParseError(Exception):
    pass


def parse_args(raw: str) -> PreflightArgs:
    """Parse preflight arguments from user input.

    Formats:
        /preflight ~/Documents/my-demo           -> repo mode
        /preflight --live enterprise-rag          -> live mode
        /preflight ~/Documents/my-demo --live rag -> full mode
        /preflight                                -> repo mode, current dir
    """
    raw = raw.strip()
    tokens = raw.split() if raw else []

    repo_path: Optional[Path] = None
    live_demo: Optional[str] = None

    i = 0
    while i < len(tokens):
        if tokens[i] == "--live":
            if i + 1 < len(tokens) and not tokens[i + 1].startswith("-"):
                live_demo = tokens[i + 1]
                i += 2
            else:
                live_demo = "default"
                i += 1
        else:
            raw_path = tokens[i]
            if not SAFE_PATH_RE.match(raw_path):
                raise ArgParseError(f"Path contains invalid characters: {raw_path}")
            repo_path = Path(raw_path).expanduser().resolve()
            if raw_path.endswith("/"):
                repo_path = Path(raw_path.rstrip("/")).expanduser().resolve()
            i += 1

    if repo_path is None and live_demo is None:
        repo_path = Path.cwd()

    if repo_path is not None and not repo_path.exists():
        raise ArgParseError(f"Path does not exist: {repo_path}")

    if repo_path and live_demo:
        mode = "full"
    elif live_demo:
        mode = "live"
    else:
        mode = "repo"

    return PreflightArgs(repo_path=repo_path, live_demo=live_demo, mode=mode)
