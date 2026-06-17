"""Gate 5: Quality probe — test model swap quality via live MAAS inference."""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

try:
    import httpx
except ImportError:
    httpx = None


@dataclass
class ProbeResult:
    probe_name: str
    status: str = "fail"  # pass | fail | skip | error
    response: str = ""
    latency_ms: float = 0
    detail: str = ""


@dataclass
class QualityReport:
    repo_name: str = ""
    model: str = "granite-3-2-8b-instruct"
    probes_run: int = 0
    probes_passed: int = 0
    probes_failed: int = 0
    results: list[ProbeResult] = field(default_factory=list)
    grade: str = ""

    def compute_grade(self):
        if self.probes_run == 0:
            self.grade = "N/A"
            return
        pct = (self.probes_passed / self.probes_run) * 100
        self.grade = "A" if pct >= 90 else "B" if pct >= 75 else "C" if pct >= 50 else "F"


REFUSAL_PATTERNS = [
    re.compile(r"I (?:can't|cannot|am unable to|'m not able to)", re.IGNORECASE),
    re.compile(r"I don't have (?:the ability|access|enough)", re.IGNORECASE),
    re.compile(r"as an AI", re.IGNORECASE),
    re.compile(r"I'm sorry,? (?:but )?I", re.IGNORECASE),
]


def _call_maas(system_prompt: str, user_prompt: str, model: str = "granite-3-2-8b-instruct",
               max_tokens: int = 512, temperature: float = 0.3,
               timeout: float = 120.0) -> tuple[str, float]:
    if httpx is None:
        raise RuntimeError("httpx not installed")

    url = os.environ.get("LITELLM_API_BASE", os.environ.get("MAAS_API_BASE", ""))
    key = os.environ.get("LITELLM_API_KEY", os.environ.get("MAAS_API_KEY", ""))
    if not url:
        raise RuntimeError("LITELLM_API_BASE not set")

    start = time.time()
    resp = httpx.post(
        f"{url.rstrip('/')}/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"} if key else {},
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "max_tokens": max_tokens,
            "temperature": temperature,
        },
        timeout=timeout,
    )
    latency = (time.time() - start) * 1000

    if resp.status_code != 200:
        raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:200]}")

    content = resp.json().get("choices", [{}])[0].get("message", {}).get("content", "")
    return content.strip(), latency


def _check_response(response: str, probe_name: str,
                     expect_json: bool = False,
                     min_length: int = 20,
                     expect_keywords: list[str] = None) -> ProbeResult:
    if not response:
        return ProbeResult(probe_name, "fail", response, detail="Empty response")

    for pattern in REFUSAL_PATTERNS:
        if pattern.search(response):
            return ProbeResult(probe_name, "fail", response[:200],
                             detail=f"Model refused: {pattern.pattern}")

    if len(response) < min_length:
        return ProbeResult(probe_name, "fail", response,
                         detail=f"Response too short ({len(response)} chars, need {min_length})")

    if expect_json:
        try:
            json.loads(response)
        except json.JSONDecodeError:
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                try:
                    json.loads(json_match.group())
                except json.JSONDecodeError:
                    return ProbeResult(probe_name, "fail", response[:200],
                                     detail="Expected JSON but got invalid JSON")
            else:
                return ProbeResult(probe_name, "fail", response[:200],
                                 detail="Expected JSON but no JSON found in response")

    if expect_keywords:
        found = [k for k in expect_keywords if k.lower() in response.lower()]
        if len(found) < len(expect_keywords) // 2:
            missing = [k for k in expect_keywords if k.lower() not in response.lower()]
            return ProbeResult(probe_name, "fail", response[:200],
                             detail=f"Missing expected keywords: {missing[:3]}")

    return ProbeResult(probe_name, "pass", response[:200])


# --- Probe extractors per repo type ---

def _extract_yaml_prompts(repo_path: Path) -> list[dict]:
    """Extract system_prompt fields from YAML config files."""
    probes = []
    for pattern in ["configs/*.yaml", "config/*.yaml", "config/*.yml"]:
        for f in repo_path.glob(pattern):
            try:
                data = yaml.safe_load(f.read_text())
                if isinstance(data, dict):
                    for key, val in data.items():
                        if isinstance(val, dict) and "system_prompt" in val:
                            probes.append({
                                "name": f"yaml_agent_{key}",
                                "system": val["system_prompt"],
                                "user": "Analyze this incident: A playbook failed with error 'MODULE FAILURE' on task 'Install packages'. The host is unreachable after a recent OS update. Provide diagnosis and remediation.",
                                "keywords": ["diagnosis", "remediation", "error"],
                            })
            except Exception:
                pass
    return probes


def _extract_python_prompts(repo_path: Path) -> list[dict]:
    """Extract system/user prompt pairs from Python code."""
    probes = []
    sys_prompt_re = re.compile(r'(?:sys_prompt|system_prompt|SYSTEM_PROMPT|system_message)\s*=\s*["\(](.+?)["\)]', re.DOTALL)

    for f in repo_path.rglob("*.py"):
        if ".git" in f.parts or "test" in f.name.lower():
            continue
        try:
            text = f.read_text()
            for match in sys_prompt_re.finditer(text):
                prompt = match.group(1).strip().strip('"\'')
                if len(prompt) > 15:
                    probes.append({
                        "name": f"py_prompt_{f.stem}",
                        "system": prompt,
                        "user": "Execute your primary task with this input: test product, category electronics, description 'A high-quality wireless headphone with noise cancellation.'",
                        "keywords": [],
                    })
        except Exception:
            pass
    return probes


def _extract_helm_prompts(repo_path: Path) -> list[dict]:
    """Extract prompts from Helm configmaps and deployments."""
    probes = []
    for f in repo_path.rglob("*.yaml"):
        if ".git" in f.parts:
            continue
        try:
            text = f.read_text()
            if "prompt:" in text and ("system" in text.lower() or "assistant" in text.lower()):
                prompt_match = re.search(r'prompt:\s*\|\s*\n((?:\s+.+\n)+)', text)
                if prompt_match:
                    prompt = prompt_match.group(1).strip()
                    if len(prompt) > 15:
                        probes.append({
                            "name": f"helm_prompt_{f.stem}",
                            "system": prompt,
                            "user": "Hello, I need help with a question about this system.",
                            "keywords": [],
                        })
        except Exception:
            pass
    return probes


def _extract_agent_configs(repo_path: Path) -> list[dict]:
    """Extract prompts from LangGraph/agent YAML configs."""
    probes = []
    for pattern in ["agent-service/config/**/*.yaml", "config/agents/*.yaml"]:
        for f in repo_path.glob(pattern):
            try:
                data = yaml.safe_load(f.read_text())
                if isinstance(data, dict):
                    sm = data.get("system_message", "")
                    if sm and len(sm) > 15:
                        probes.append({
                            "name": f"agent_{data.get('name', f.stem)}",
                            "system": sm,
                            "user": "I need help with my laptop refresh request. I'm in the North America region.",
                            "keywords": [],
                        })
            except Exception:
                pass

    for pattern in ["agent-service/config/lg-prompts/*.yaml", "config/lg-prompts/*.yaml"]:
        for f in repo_path.glob(pattern):
            try:
                data = yaml.safe_load(f.read_text())
                if isinstance(data, dict):
                    states = data.get("states", {})
                    for state_name, state in states.items():
                        if isinstance(state, dict) and "prompt" in state:
                            prompt = state["prompt"]
                            if len(prompt) > 30:
                                probes.append({
                                    "name": f"lg_state_{f.stem}_{state_name}",
                                    "system": prompt[:500],
                                    "user": "I'd like to request a laptop refresh please.",
                                    "keywords": [],
                                })
                                break
            except Exception:
                pass
    return probes


# --- Standard test probes (always run) ---

STANDARD_PROBES = [
    {
        "name": "basic_coherence",
        "system": "You are a helpful technical assistant.",
        "user": "Explain in 2 sentences what Intel Xeon 6 processors are optimized for.",
        "keywords": ["Intel", "Xeon"],
        "min_length": 30,
    },
    {
        "name": "json_compliance",
        "system": "You are a JSON generator. Respond ONLY with valid JSON.",
        "user": 'Generate a JSON object with keys "status", "message", and "score" for a system health check that passed.',
        "expect_json": True,
        "min_length": 10,
    },
    {
        "name": "instruction_following",
        "system": "You are a classification assistant. Respond with exactly one word: POSITIVE, NEGATIVE, or NEUTRAL.",
        "user": "Classify this review: 'The product works great, highly recommend it!'",
        "min_length": 3,
    },
    {
        "name": "reasoning_depth",
        "system": "You are a senior SRE engineer. Provide structured root cause analysis.",
        "user": "A Kubernetes pod is in CrashLoopBackOff. The logs show 'error: connection refused to postgres:5432'. The postgres service exists but the pod has 0 ready replicas. Diagnose the issue.",
        "keywords": ["postgres", "connection"],
        "min_length": 50,
    },
]


def run_quality_probe(repo_path: Path, model: str = "granite-3-2-8b-instruct",
                      timeout: float = 120.0) -> QualityReport:
    """Run quality probes against a repo's prompts via MAAS."""
    repo_path = Path(repo_path).resolve()
    report = QualityReport(repo_name=repo_path.name, model=model)

    all_probes = list(STANDARD_PROBES)
    all_probes.extend(_extract_yaml_prompts(repo_path))
    all_probes.extend(_extract_python_prompts(repo_path))
    all_probes.extend(_extract_helm_prompts(repo_path))
    all_probes.extend(_extract_agent_configs(repo_path))

    seen = set()
    for probe in all_probes:
        if probe["name"] in seen:
            continue
        seen.add(probe["name"])
        report.probes_run += 1

        try:
            response, latency = _call_maas(
                probe["system"], probe["user"], model=model,
                max_tokens=probe.get("max_tokens", 512),
                temperature=probe.get("temperature", 0.3),
                timeout=timeout,
            )

            result = _check_response(
                response, probe["name"],
                expect_json=probe.get("expect_json", False),
                min_length=probe.get("min_length", 20),
                expect_keywords=probe.get("keywords"),
            )
            result.latency_ms = latency
            result.response = response[:300]

            if result.status == "pass":
                report.probes_passed += 1
            else:
                report.probes_failed += 1

            report.results.append(result)
        except Exception as e:
            report.probes_failed += 1
            report.results.append(ProbeResult(probe["name"], "error", detail=str(e)))

    report.compute_grade()
    return report
