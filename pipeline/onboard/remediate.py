"""Phase 2b: Auto-fix DarkScope findings classified as auto_fixable."""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from pipeline.onboard.classify import Classification


@dataclass
class FixResult:
    finding: dict = field(default_factory=dict)
    status: str = "skipped"  # applied | skipped | failed | needs_human
    original_content: str = ""
    diff: str = ""
    error: str = ""


@dataclass
class RemediationReport:
    repo_path: str = ""
    before_grade: str = ""
    after_grade: str = ""
    fixes_applied: int = 0
    fixes_skipped: int = 0
    fixes_failed: int = 0
    needs_human: int = 0
    results: list[FixResult] = field(default_factory=list)
    remaining_findings: list[dict] = field(default_factory=list)


FIXER_DISPATCH = {
    ("config_scanner", ".env not in .gitignore"): "_fix_gitignore_missing_env",
    ("config_scanner", "No .gitignore file"): "_fix_gitignore_create",
    ("k8s_deep", "Missing runAsNonRoot"): "_fix_k8s_run_as_non_root",
    ("k8s_deep", "Capabilities not dropped"): "_fix_k8s_capability_drop",
    ("secrets_scanner", "Password Assignment detected"): "_fix_password_in_config",
    ("secrets_scanner", "Potential secret in config file"): "_fix_password_in_config",
    ("config_scanner", "Potential secret in config file"): "_fix_password_in_config",
    ("secrets_scanner", "Connection String detected"): "_fix_connection_string",
}


def _match_fixer(finding: dict) -> Optional[str]:
    detector = finding.get("detector", "")
    title = finding.get("title", "")
    for (det, title_pattern), fixer_name in FIXER_DISPATCH.items():
        if det == detector and title.startswith(title_pattern.rstrip("*")):
            return fixer_name
    return None


def _make_diff(path: str, original: str, modified: str) -> str:
    return "".join(difflib.unified_diff(
        original.splitlines(keepends=True),
        modified.splitlines(keepends=True),
        fromfile=f"a/{path}",
        tofile=f"b/{path}",
    ))


def _fix_gitignore_missing_env(finding: dict, repo_path: Path) -> FixResult:
    gitignore = repo_path / ".gitignore"
    if not gitignore.exists():
        return FixResult(finding=finding, status="failed", error=".gitignore not found")

    original = gitignore.read_text()
    if ".env" in original.splitlines():
        return FixResult(finding=finding, status="skipped", original_content=original)

    modified = original.rstrip("\n") + "\n.env\n.env.*\n"
    gitignore.write_text(modified)
    return FixResult(
        finding=finding, status="applied", original_content=original,
        diff=_make_diff(".gitignore", original, modified),
    )


def _fix_gitignore_create(finding: dict, repo_path: Path) -> FixResult:
    gitignore = repo_path / ".gitignore"
    if gitignore.exists():
        return FixResult(finding=finding, status="skipped")

    content = ".env\n.env.*\n__pycache__/\n*.pyc\n.venv/\nvenv/\n*.egg-info/\n.DS_Store\n"
    gitignore.write_text(content)
    return FixResult(
        finding=finding, status="applied", original_content="",
        diff=_make_diff(".gitignore", "", content),
    )


_SECRET_PATTERNS = [
    re.compile(r'^(\s*(?:password|passwd|secret|api_key|apikey|token|api_secret|db_password):\s*)["\']?[^"\'\s{][^"\']*["\']?\s*$', re.IGNORECASE | re.MULTILINE),
]


def _fix_password_in_config(finding: dict, repo_path: Path) -> FixResult:
    file_path = Path(finding.get("file", ""))
    if not file_path.exists():
        file_path = repo_path / file_path
    if not file_path.exists():
        return FixResult(finding=finding, status="failed", error=f"File not found: {finding.get('file', '')}")

    original = file_path.read_text()
    modified = original
    for pattern in _SECRET_PATTERNS:
        modified = pattern.sub(r'\1"changeme"', modified)

    if modified == original:
        return FixResult(finding=finding, status="skipped", original_content=original)

    file_path.write_text(modified)
    rel = str(file_path.relative_to(repo_path)) if str(file_path).startswith(str(repo_path)) else str(file_path)
    return FixResult(
        finding=finding, status="applied", original_content=original,
        diff=_make_diff(rel, original, modified),
    )


_CONN_STRING_RE = re.compile(
    r'(postgresql://[^:]+:)([^@\s"\']+)(@)',
    re.IGNORECASE,
)


def _fix_connection_string(finding: dict, repo_path: Path) -> FixResult:
    file_path = Path(finding.get("file", ""))
    if not file_path.exists():
        file_path = repo_path / file_path
    if not file_path.exists():
        return FixResult(finding=finding, status="failed", error=f"File not found: {finding.get('file', '')}")

    original = file_path.read_text()
    modified = _CONN_STRING_RE.sub(r'\1changeme\3', original)

    if modified == original:
        return FixResult(finding=finding, status="skipped", original_content=original)

    file_path.write_text(modified)
    rel = str(file_path.relative_to(repo_path)) if str(file_path).startswith(str(repo_path)) else str(file_path)
    return FixResult(
        finding=finding, status="applied", original_content=original,
        diff=_make_diff(rel, original, modified),
    )


def _fix_k8s_run_as_non_root(finding: dict, repo_path: Path) -> FixResult:
    file_path = Path(finding.get("file", ""))
    if not file_path.exists():
        file_path = repo_path / file_path
    if not file_path.exists():
        return FixResult(finding=finding, status="failed", error=f"File not found: {finding.get('file', '')}")

    original = file_path.read_text()
    if "runAsNonRoot: true" in original:
        return FixResult(finding=finding, status="skipped", original_content=original)

    lines = original.splitlines(keepends=True)
    modified_lines = []
    for i, line in enumerate(lines):
        modified_lines.append(line)
        stripped = line.rstrip()
        if stripped.endswith("containers:"):
            indent = len(line) - len(line.lstrip())
            sec_indent = " " * indent
            modified_lines.insert(-1, f"{sec_indent}securityContext:\n{sec_indent}  runAsNonRoot: true\n")

    modified = "".join(modified_lines)
    if modified == original:
        return FixResult(finding=finding, status="skipped", original_content=original)

    file_path.write_text(modified)
    rel = str(file_path.relative_to(repo_path)) if str(file_path).startswith(str(repo_path)) else str(file_path)
    return FixResult(
        finding=finding, status="applied", original_content=original,
        diff=_make_diff(rel, original, modified),
    )


def _fix_k8s_capability_drop(finding: dict, repo_path: Path) -> FixResult:
    file_path = Path(finding.get("file", ""))
    if not file_path.exists():
        file_path = repo_path / file_path
    if not file_path.exists():
        return FixResult(finding=finding, status="failed", error=f"File not found: {finding.get('file', '')}")

    original = file_path.read_text()
    if "drop:" in original and "ALL" in original:
        return FixResult(finding=finding, status="skipped", original_content=original)

    lines = original.splitlines(keepends=True)
    modified_lines = []
    for line in lines:
        modified_lines.append(line)
        stripped = line.rstrip()
        if "image:" in stripped and ":" in stripped:
            indent = len(line) - len(line.lstrip())
            sec_indent = " " * indent
            modified_lines.append(f"{sec_indent}securityContext:\n")
            modified_lines.append(f"{sec_indent}  capabilities:\n")
            modified_lines.append(f"{sec_indent}    drop: [ALL]\n")

    modified = "".join(modified_lines)
    if modified == original:
        return FixResult(finding=finding, status="skipped", original_content=original)

    file_path.write_text(modified)
    rel = str(file_path.relative_to(repo_path)) if str(file_path).startswith(str(repo_path)) else str(file_path)
    return FixResult(
        finding=finding, status="applied", original_content=original,
        diff=_make_diff(rel, original, modified),
    )


_FIXERS = {
    "_fix_gitignore_missing_env": _fix_gitignore_missing_env,
    "_fix_gitignore_create": _fix_gitignore_create,
    "_fix_k8s_run_as_non_root": _fix_k8s_run_as_non_root,
    "_fix_k8s_capability_drop": _fix_k8s_capability_drop,
    "_fix_password_in_config": _fix_password_in_config,
    "_fix_connection_string": _fix_connection_string,
}


def apply_fixes(classifications: list[Classification], repo_path: Path) -> RemediationReport:
    """Apply auto-fixes for classified findings."""
    report = RemediationReport(repo_path=str(repo_path))

    for c in classifications:
        if c.classification == "false_positive":
            report.fixes_skipped += 1
            continue
        if c.classification == "needs_human":
            report.needs_human += 1
            report.remaining_findings.append(c.finding)
            report.results.append(FixResult(finding=c.finding, status="needs_human"))
            continue
        if c.classification != "auto_fixable":
            report.fixes_skipped += 1
            continue

        fixer_name = _match_fixer(c.finding)
        if not fixer_name:
            report.needs_human += 1
            report.remaining_findings.append(c.finding)
            report.results.append(FixResult(finding=c.finding, status="needs_human"))
            continue

        fixer_fn = _FIXERS.get(fixer_name)
        if not fixer_fn:
            report.fixes_failed += 1
            report.results.append(FixResult(finding=c.finding, status="failed", error=f"Unknown fixer: {fixer_name}"))
            continue

        try:
            result = fixer_fn(c.finding, repo_path)
            report.results.append(result)
            if result.status == "applied":
                report.fixes_applied += 1
            elif result.status == "failed":
                report.fixes_failed += 1
            else:
                report.fixes_skipped += 1
        except Exception as e:
            report.fixes_failed += 1
            report.results.append(FixResult(finding=c.finding, status="failed", error=str(e)))

    return report
