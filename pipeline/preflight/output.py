"""Terminal output formatting for preflight results."""

from __future__ import annotations

from typing import Optional

from pipeline.preflight.scanners import ScanResults
from pipeline.preflight.health import HealthResults
from pipeline.preflight.verdict import Verdict


def format_report(
    demo_name: str,
    verdict: Verdict,
    scans: Optional[ScanResults] = None,
    health: Optional[HealthResults] = None,
    receipt_path: Optional[str] = None,
) -> str:
    """Format the full preflight report for terminal display."""
    lines = []
    lines.append("=" * 50)
    lines.append(f"  PREFLIGHT REPORT — {demo_name}")
    lines.append("=" * 50)

    if scans:
        lines.append("")
        lines.append("  REPO ANALYSIS")
        if scans.novascan:
            ns = scans.novascan
            lines.append(f"  NovaScan     | Tier: {ns.tier} | CPU: {ns.cpu_cores} | Mem: {ns.memory_gb}GB")
        if scans.darkscope:
            ds = scans.darkscope
            lines.append(f"  DarkScope    | Grade: {ds.grade} | C:{ds.critical} H:{ds.high} M:{ds.medium}")

    if health:
        lines.append("")
        lines.append("  INFRASTRUCTURE")
        for svc in health.services:
            marker = "UP" if svc.status == "up" else svc.status.upper()
            lines.append(f"  {svc.name:<14} | {marker:<8} | {svc.latency_ms:.0f}ms")
        if health.models:
            lines.append("")
            lines.append("  MODEL ENDPOINTS")
            for m in health.models:
                marker = "OK" if m.status == "ok" else m.status.upper()
                lines.append(f"  {m.name:<22} | {marker:<6} | {m.p50_latency_ms:.0f}ms")

    if verdict.analysis:
        lines.append("")
        lines.append("  ANALYSIS")
        lines.append(f"  {verdict.analysis}")

    lines.append("")
    lines.append(f"  VERDICT: {verdict.status}")
    lines.append(f"  Blockers: {len(verdict.blockers)} | Warnings: {len(verdict.warnings)}")

    if receipt_path:
        lines.append(f"  Receipt: {receipt_path}")

    lines.append("=" * 50)
    return "\n".join(lines)
