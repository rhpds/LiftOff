"""Phase 2a: LLM classification of DarkScope findings."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from pipeline.preflight.llm import load_prompt, _call_llm, LLMResult


@dataclass
class Classification:
    classification: str = "needs_human"  # auto_fixable | needs_human | false_positive
    confidence: float = 0.0
    reasoning: str = ""
    finding: dict = None

    def __post_init__(self):
        if self.finding is None:
            self.finding = {}


def classify_finding(
    finding: dict,
    code_context: str = "",
    litellm_url: Optional[str] = None,
    litellm_key: Optional[str] = None,
) -> Classification:
    """Classify a single DarkScope finding via LLM."""
    prompt_cfg = load_prompt("onboard-classify")
    user_template = prompt_cfg.get("user", "")
    user_content = user_template.format(
        detector=finding.get("detector", ""),
        severity=finding.get("severity", ""),
        title=finding.get("title", ""),
        cwe=finding.get("cwe", ""),
        file=finding.get("file", ""),
        line=finding.get("line", 0),
        recommendation=finding.get("recommendation", ""),
        code_context=code_context,
    )

    result = _call_llm(prompt_cfg, user_content, litellm_url, litellm_key)

    if not result.available:
        return _fallback_classify(finding)

    try:
        parsed = json.loads(result.text.strip())
        return Classification(
            classification=parsed.get("classification", "needs_human"),
            confidence=parsed.get("confidence", 0.5),
            reasoning=parsed.get("reasoning", ""),
            finding=finding,
        )
    except (json.JSONDecodeError, KeyError):
        return _fallback_classify(finding)


def _fallback_classify(finding: dict) -> Classification:
    """Severity-based fallback when LLM is unavailable."""
    severity = finding.get("severity", "medium")
    if severity == "critical":
        return Classification(classification="needs_human", confidence=0.5,
                              reasoning="LLM unavailable — critical findings default to human review", finding=finding)
    elif severity == "high":
        return Classification(classification="auto_fixable", confidence=0.4,
                              reasoning="LLM unavailable — high findings default to auto-fixable", finding=finding)
    return Classification(classification="needs_human", confidence=0.3,
                          reasoning="LLM unavailable — defaulting to human review", finding=finding)


def classify_findings(
    findings: list[dict],
    repo_path: Path,
    litellm_url: Optional[str] = None,
    litellm_key: Optional[str] = None,
) -> list[Classification]:
    """Classify all critical/high findings."""
    results = []
    for f in findings:
        if f.get("severity") not in ("critical", "high"):
            continue

        code_context = ""
        file_path = repo_path / f.get("file", "")
        if file_path.exists():
            try:
                lines = file_path.read_text().splitlines()
                line_num = f.get("line", 0)
                start = max(0, line_num - 5)
                end = min(len(lines), line_num + 5)
                code_context = "\n".join(f"{i+1}: {l}" for i, l in enumerate(lines[start:end], start=start))
            except Exception:
                pass

        results.append(classify_finding(f, code_context, litellm_url, litellm_key))

    return results
