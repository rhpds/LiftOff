"""Phase 1: Scan — NovaScan + DarkScope in parallel."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from pipeline.preflight.scanners import (
    run_novascan, run_darkscope, run_scans,
    NovaScanResult, DarkScopeResult, ScanResults,
)


@dataclass
class ScanReport:
    scans: ScanResults
    tier: str = ""
    resources: str = ""
    security_grade: str = ""
    blockers: list[str] = field(default_factory=list)
    cost_analysis: dict = field(default_factory=dict)


def run_phase1_scan(repo_path: Path) -> ScanReport:
    """Run NovaScan + DarkScope, produce combined report with blockers."""
    scans = run_scans(repo_path)
    report = ScanReport(scans=scans)

    if scans.novascan:
        ns = scans.novascan
        report.tier = ns.tier
        report.resources = f"CPU: {ns.cpu_cores}, Mem: {ns.memory_gb}GB, Storage: {ns.storage_gb}GB"
        report.cost_analysis = ns.raw.get("cost_analysis", {})

    if scans.darkscope:
        ds = scans.darkscope
        report.security_grade = ds.grade
        if ds.grade in ("D", "F"):
            report.blockers.append(f"Security grade {ds.grade} — critical findings must be resolved")
        if ds.critical > 0:
            report.blockers.append(f"{ds.critical} critical security findings")

    if scans.novascan and scans.novascan.warnings:
        for w in scans.novascan.warnings:
            if "unsupported" in str(w).lower():
                report.blockers.append(f"NovaScan: {w}")

    return report
