"""Scanner integration — NovaScan and DarkScope."""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class NovaScanResult:
    tier: str = ""
    topology: str = ""
    cpu_cores: float = 0
    memory_gb: float = 0
    storage_gb: float = 0
    models_detected: list = None
    warnings: list = None
    raw: dict = None

    def __post_init__(self):
        if self.models_detected is None:
            self.models_detected = []
        if self.warnings is None:
            self.warnings = []
        if self.raw is None:
            self.raw = {}


@dataclass
class DarkScopeResult:
    grade: str = ""
    risk_score: int = 0
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    top_findings: list = None
    raw: dict = None

    def __post_init__(self):
        if self.top_findings is None:
            self.top_findings = []
        if self.raw is None:
            self.raw = {}


@dataclass
class ScanResults:
    novascan: Optional[NovaScanResult] = None
    novascan_error: Optional[str] = None
    darkscope: Optional[DarkScopeResult] = None
    darkscope_error: Optional[str] = None


def run_novascan(repo_path: Path) -> NovaScanResult:
    """Run NovaScan scan_repo + recommend_tier on the given path."""
    import sys
    novascan_path = Path("~/Documents/novascan/src").expanduser()
    if str(novascan_path) not in sys.path:
        sys.path.insert(0, str(novascan_path))

    scanner_mod = importlib.import_module("novascan.scanner")
    planner_mod = importlib.import_module("novascan.planner")

    try:
        results = scanner_mod.scan_repo(repo_path)
        plan = planner_mod.recommend_tier(results)
    except Exception:
        return NovaScanResult()

    estimate = plan.get("resource_estimate", {})
    models = plan.get("models_detected", [])
    return NovaScanResult(
        tier=plan.get("recommended_tier", ""),
        topology=plan.get("topology", ""),
        cpu_cores=estimate.get("cpu_cores", 0),
        memory_gb=estimate.get("memory_gb", 0),
        storage_gb=estimate.get("storage_gb", 0),
        models_detected=models,
        warnings=plan.get("warnings", []),
        raw=plan,
    )


def run_darkscope(repo_path: Path) -> DarkScopeResult:
    """Run DarkScope scan_repo on the given path."""
    import sys
    darkscope_path = Path("~/Documents/darkscope/src").expanduser()
    if str(darkscope_path) not in sys.path:
        sys.path.insert(0, str(darkscope_path))

    scanner_mod = importlib.import_module("darkscope.scanner")

    try:
        results = scanner_mod.scan_repo(repo_path, deep=True)
    except Exception:
        return DarkScopeResult()

    summary = results.get("summary", {})
    by_sev = summary.get("by_severity", {})
    findings = results.get("findings", [])
    top = [{"title": f.get("title", ""), "severity": f.get("severity", ""), "file": f.get("file", "")}
           for f in findings[:5]]

    return DarkScopeResult(
        grade=summary.get("risk_grade", ""),
        risk_score=summary.get("risk_score", 0),
        critical=by_sev.get("critical", 0),
        high=by_sev.get("high", 0),
        medium=by_sev.get("medium", 0),
        low=by_sev.get("low", 0),
        top_findings=top,
        raw=results,
    )


def run_scans(repo_path: Path) -> ScanResults:
    """Run both scanners, capturing errors independently."""
    result = ScanResults()

    try:
        result.novascan = run_novascan(repo_path)
    except Exception as e:
        result.novascan_error = str(e)

    try:
        result.darkscope = run_darkscope(repo_path)
    except Exception as e:
        result.darkscope_error = str(e)

    return result
