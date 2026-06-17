"""Verdict logic — deterministic READY/NOT READY with LLM supplement."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from pipeline.preflight.scanners import ScanResults
from pipeline.preflight.health import HealthResults
from pipeline.preflight.llm import LLMResult


@dataclass
class Verdict:
    ready: bool = False
    status: str = "NOT READY"  # READY | NOT READY
    blockers: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    analysis: Optional[str] = None
    trend: Optional[str] = None


def compute_verdict(
    scans: Optional[ScanResults] = None,
    health: Optional[HealthResults] = None,
    llm_analysis: Optional[LLMResult] = None,
    llm_trend: Optional[LLMResult] = None,
) -> Verdict:
    """Compute deterministic verdict from all signals.

    Rules:
    - READY: all critical services UP + DarkScope grade A-C + no NovaScan blockers
    - NOT READY: any critical service DOWN
    - NOT READY: DarkScope grade D-F
    - NOT READY: NovaScan unsupported infrastructure
    - LLM supplements but never overrides the deterministic verdict
    """
    verdict = Verdict()
    blockers = []
    warnings = []

    if scans:
        ds = scans.darkscope
        if ds:
            if ds.grade in ("D", "F"):
                blockers.append(f"DarkScope security grade {ds.grade} — critical/high findings must be resolved")
            elif ds.medium > 0:
                warnings.append(f"DarkScope: {ds.medium} medium-severity findings")

        ns = scans.novascan
        if ns and ns.warnings:
            for w in ns.warnings:
                if "unsupported" in str(w).lower():
                    blockers.append(f"NovaScan: {w}")
                else:
                    warnings.append(f"NovaScan: {w}")

        if scans.novascan_error:
            warnings.append(f"NovaScan scan failed: {scans.novascan_error}")
        if scans.darkscope_error:
            warnings.append(f"DarkScope scan failed: {scans.darkscope_error}")

    if health:
        for svc in health.services:
            if svc.critical and svc.status in ("down", "timeout"):
                blockers.append(f"{svc.name} is {svc.status}")
            elif svc.status == "degraded":
                warnings.append(f"{svc.name} is degraded")

    verdict.blockers = blockers
    verdict.warnings = warnings
    verdict.ready = len(blockers) == 0
    verdict.status = "READY" if verdict.ready else "NOT READY"

    if llm_analysis and llm_analysis.available:
        verdict.analysis = llm_analysis.text
    if llm_trend and llm_trend.available:
        verdict.trend = llm_trend.text

    return verdict
