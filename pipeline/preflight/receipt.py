"""Receipt generation and StarGate feedback."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import httpx

from pipeline.preflight.verdict import Verdict
from pipeline.preflight.scanners import ScanResults
from pipeline.preflight.health import HealthResults
from pipeline.preflight.llm import LLMResult


def generate_receipt(
    demo_name: str,
    verdict: Verdict,
    scans: Optional[ScanResults] = None,
    health: Optional[HealthResults] = None,
    llm_analysis: Optional[LLMResult] = None,
    llm_trend: Optional[LLMResult] = None,
) -> dict:
    """Generate a JSON receipt for the preflight check."""
    now = datetime.now(timezone.utc).isoformat()
    receipt = {
        "type": "preflight",
        "demo_name": demo_name,
        "timestamp": now,
        "verdict": verdict.status,
        "ready": verdict.ready,
        "blockers": verdict.blockers,
        "warnings": verdict.warnings,
    }

    if scans:
        if scans.novascan:
            receipt["novascan_tier"] = scans.novascan.tier
            receipt["novascan_cpu"] = scans.novascan.cpu_cores
            receipt["novascan_memory"] = scans.novascan.memory_gb
        if scans.darkscope:
            receipt["darkscope_grade"] = scans.darkscope.grade
            receipt["darkscope_risk_score"] = scans.darkscope.risk_score

    if health:
        receipt["services"] = [
            {"name": s.name, "status": s.status, "latency_ms": s.latency_ms}
            for s in health.services
        ]
        receipt["models"] = [
            {"name": m.name, "status": m.status, "p50_ms": m.p50_latency_ms}
            for m in health.models
        ]

    if llm_analysis and llm_analysis.available:
        receipt["llm_analysis"] = llm_analysis.text
        receipt["llm_tokens_in"] = llm_analysis.tokens_in
        receipt["llm_tokens_out"] = llm_analysis.tokens_out
        receipt["llm_latency_ms"] = llm_analysis.latency_ms

    if llm_trend and llm_trend.available:
        receipt["llm_trend"] = llm_trend.text

    return receipt


def save_receipt(receipt: dict, receipts_dir: Path) -> Path:
    """Save receipt to test-receipts/ directory. Returns the file path."""
    receipts_dir.mkdir(parents=True, exist_ok=True)
    name = receipt.get("demo_name", "unknown")
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    path = receipts_dir / f"preflight-{name}-{ts}.json"
    path.write_text(json.dumps(receipt, indent=2, default=str))
    return path


def publish_to_stargate(
    receipt: dict,
    stargate_url: str,
    lab_code: Optional[str] = None,
    timeout_s: float = 5.0,
) -> bool:
    """Publish receipt to StarGate POST /integration/external-evidence.

    Returns True on success, False on failure (logs warning, does not raise).
    """
    payload = {
        "event_type": "preflight-check",
        "source": "preflight",
        "evidence": receipt,
    }
    if lab_code:
        payload["lab_code"] = lab_code

    try:
        url = f"{stargate_url.rstrip('/')}/integration/external-evidence"
        resp = httpx.post(url, json=payload, timeout=timeout_s)
        return resp.status_code in (200, 201, 202)
    except Exception:
        return False
