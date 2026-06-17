"""LLM synthesis and trend comparison for preflight."""

from __future__ import annotations

import glob
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import httpx
import yaml


@dataclass
class LLMResult:
    text: str = ""
    tokens_in: int = 0
    tokens_out: int = 0
    latency_ms: float = 0
    model: str = ""
    available: bool = True
    error: Optional[str] = None


PROMPTS_DIR = Path(__file__).parent.parent.parent / "prompts"


def load_prompt(name: str) -> dict:
    """Load a prompt template from prompts/ directory."""
    path = PROMPTS_DIR / f"{name}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Prompt template not found: {path}")
    with open(path) as f:
        return yaml.safe_load(f)


def _call_llm(prompt_cfg: dict, user_content: str, litellm_url: Optional[str] = None, litellm_key: Optional[str] = None) -> LLMResult:
    """Make a single LLM call using the prompt config."""
    url = litellm_url or os.environ.get("LITELLM_API_BASE", "")
    key = litellm_key or os.environ.get("LITELLM_API_KEY", "")

    if not url:
        return LLMResult(available=False, error="LITELLM_API_BASE not configured")

    headers = {"Authorization": f"Bearer {key}"} if key else {}
    payload = {
        "model": prompt_cfg.get("model", "granite-3-2-8b-instruct"),
        "messages": [
            {"role": "system", "content": prompt_cfg.get("system", "")},
            {"role": "user", "content": user_content},
        ],
        "max_tokens": prompt_cfg.get("max_tokens", 512),
        "temperature": prompt_cfg.get("temperature", 0.3),
    }

    t0 = time.monotonic()
    try:
        resp = httpx.post(
            f"{url.rstrip('/')}/v1/chat/completions",
            json=payload, headers=headers, timeout=30.0,
        )
        latency = (time.monotonic() - t0) * 1000
        data = resp.json()
        choice = data.get("choices", [{}])[0]
        usage = data.get("usage", {})
        return LLMResult(
            text=choice.get("message", {}).get("content", ""),
            tokens_in=usage.get("prompt_tokens", 0),
            tokens_out=usage.get("completion_tokens", 0),
            latency_ms=latency,
            model=prompt_cfg.get("model", ""),
            available=True,
        )
    except Exception as e:
        return LLMResult(available=False, error=str(e))


def synthesize(
    novascan_summary: dict,
    darkscope_summary: dict,
    health_summary: str,
    model_summary: str,
    litellm_url: Optional[str] = None,
    litellm_key: Optional[str] = None,
) -> LLMResult:
    """Call LLM to produce risk narrative from combined signals."""
    prompt_cfg = load_prompt("preflight-synthesis")
    user_template = prompt_cfg.get("user", "")
    user_content = user_template.format(
        novascan_tier=novascan_summary.get("tier", "unknown"),
        novascan_topology=novascan_summary.get("topology", "unknown"),
        novascan_cpu=novascan_summary.get("cpu_cores", 0),
        novascan_memory=novascan_summary.get("memory_gb", 0),
        novascan_models=novascan_summary.get("models_detected", []),
        novascan_warnings=novascan_summary.get("warnings", []),
        darkscope_grade=darkscope_summary.get("grade", "unknown"),
        darkscope_critical=darkscope_summary.get("critical", 0),
        darkscope_high=darkscope_summary.get("high", 0),
        darkscope_medium=darkscope_summary.get("medium", 0),
        darkscope_top_findings=darkscope_summary.get("top_findings", []),
        health_summary=health_summary,
        model_summary=model_summary,
    )
    return _call_llm(prompt_cfg, user_content, litellm_url, litellm_key)


def compare_trend(
    previous_receipt: dict,
    current_summary: dict,
    litellm_url: Optional[str] = None,
    litellm_key: Optional[str] = None,
) -> LLMResult:
    """Call LLM to compare current results against previous baseline."""
    prompt_cfg = load_prompt("preflight-trend")
    user_template = prompt_cfg.get("user", "")
    user_content = user_template.format(
        previous_date=previous_receipt.get("timestamp", "unknown"),
        previous_verdict=previous_receipt.get("verdict", "unknown"),
        previous_grade=previous_receipt.get("darkscope_grade", "unknown"),
        previous_health=previous_receipt.get("services", []),
        previous_models=previous_receipt.get("models", []),
        current_verdict=current_summary.get("verdict", "unknown"),
        current_grade=current_summary.get("darkscope_grade", "unknown"),
        current_health=current_summary.get("services", []),
        current_models=current_summary.get("models", []),
    )
    return _call_llm(prompt_cfg, user_content, litellm_url, litellm_key)


def find_previous_receipt(demo_name: str, receipts_dir: Path) -> Optional[dict]:
    """Find the most recent preflight receipt for a given demo."""
    pattern = str(receipts_dir / f"preflight-{demo_name}-*.json")
    files = sorted(glob.glob(pattern), reverse=True)
    if not files:
        return None
    try:
        with open(files[0]) as f:
            return json.load(f)
    except Exception:
        return None
