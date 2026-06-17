"""Model alignment checker — verifies Xeon 6 compliance (≤8B, no Gaudi)."""

from __future__ import annotations

import os
import re
import sys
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
class CheckResult:
    name: str
    status: str = "red"  # red | green
    detail: str = ""


@dataclass
class AlignmentResult:
    repo_name: str = ""
    rubric_id: str = ""
    dimensions: dict[str, list[CheckResult]] = field(default_factory=dict)

    @property
    def summary(self) -> dict[str, str]:
        out = {}
        for dim, checks in self.dimensions.items():
            if all(c.status == "green" for c in checks):
                out[dim] = "green"
            else:
                out[dim] = "red"
        return out

    @property
    def all_green(self) -> bool:
        return all(v == "green" for v in self.summary.values())


def load_rubric(rubric_path: Path) -> dict:
    return yaml.safe_load(rubric_path.read_text())


def _get_novascan_models(repo_path: Path) -> list[dict]:
    novascan_path = Path("~/Documents/novascan/src").expanduser()
    if str(novascan_path) not in sys.path:
        sys.path.insert(0, str(novascan_path))
    try:
        from novascan.scanner import scan_repo
        from novascan.planner import recommend_tier
        results = scan_repo(repo_path)
        plan = recommend_tier(results)
        return plan.get("models_detected", [])
    except Exception:
        return []


def check_model_compliance(repo_path: Path, rubric: dict) -> list[CheckResult]:
    """Check all models are ≤8B and on MAAS Xeon 6 tier."""
    checks = []
    models = _get_novascan_models(repo_path)
    inventory = rubric.get("model_inventory", [])
    expected_names = {m["name"] for m in inventory}

    if not models and not expected_names:
        checks.append(CheckResult("models_detected", "green", "No models in repo (external MAAS)"))
        return checks

    for model in models:
        name = model.get("name", "")
        params = model.get("params_b", 0)
        hardware = model.get("hardware", [])

        if isinstance(params, (int, float)) and params > 8:
            checks.append(CheckResult(f"model_size_{name}", "red", f"{name} is {params}B (exceeds 8B limit)"))
        elif isinstance(params, (int, float)) and params > 0:
            checks.append(CheckResult(f"model_size_{name}", "green", f"{name} is {params}B (within limit)"))

        if any("gaudi" in str(h).lower() for h in hardware):
            checks.append(CheckResult(f"no_gaudi_{name}", "red", f"{name} uses Gaudi hardware"))
        if any("gaudi" in name.lower() for _ in [1]):
            checks.append(CheckResult(f"no_gaudi_suffix_{name}", "red", f"{name} has Gaudi in model name"))

    gaudi_re = re.compile(r'gaudi', re.IGNORECASE)
    for ext in ["*.py", "*.yaml", "*.yml", "*.json", "*.j2"]:
        for f in repo_path.rglob(ext):
            if ".git" in f.parts:
                continue
            try:
                text = f.read_text(errors="ignore")
                if gaudi_re.search(text):
                    rel = str(f.relative_to(repo_path))
                    if not any(c.name == f"gaudi_ref_{rel}" for c in checks):
                        checks.append(CheckResult(f"gaudi_ref_{rel}", "red", f"Gaudi reference in {rel}"))
            except Exception:
                pass

    weight_exts = ["*.bin", "*.safetensors", "*.gguf"]
    for ext in weight_exts:
        for f in repo_path.rglob(ext):
            if ".git" not in f.parts:
                checks.append(CheckResult(f"local_weights_{f.name}", "red", f"Local model weights: {f.name}"))

    if not checks:
        checks.append(CheckResult("model_compliance_default", "green", "No model compliance issues found"))

    return checks


def check_inference_routing(repo_path: Path, rubric: dict) -> list[CheckResult]:
    """Check inference routes through MAAS/LiteLLM."""
    checks = []
    litellm_found = False
    hf_direct = False

    for ext in ["*.py", "*.yaml", "*.yml", "*.env*", "*.j2"]:
        for f in repo_path.rglob(ext):
            if ".git" in f.parts:
                continue
            try:
                text = f.read_text(errors="ignore")
                if "LITELLM_API_BASE" in text or "litellm" in text.lower():
                    litellm_found = True
                if "huggingface.co/api" in text or "from_pretrained" in text:
                    hf_direct = True
            except Exception:
                pass

    if litellm_found:
        checks.append(CheckResult("litellm_configured", "green", "LiteLLM/MAAS integration found"))
    else:
        checks.append(CheckResult("litellm_configured", "red", "No LiteLLM/MAAS reference found"))

    if hf_direct:
        checks.append(CheckResult("no_hf_direct", "red", "Direct HuggingFace model loading detected"))
    else:
        checks.append(CheckResult("no_hf_direct", "green", "No direct HuggingFace loading"))

    return checks


def check_live_inference(rubric: dict) -> list[CheckResult]:
    """Call MAAS/LiteLLM to verify model responds on Xeon 6."""
    checks = []
    if httpx is None:
        checks.append(CheckResult("live_httpx", "red", "httpx not installed — cannot run live checks"))
        return checks

    litellm_url = os.environ.get("LITELLM_API_BASE", os.environ.get("MAAS_API_BASE", ""))
    litellm_key = os.environ.get("LITELLM_API_KEY", os.environ.get("MAAS_API_KEY", ""))

    if not litellm_url:
        checks.append(CheckResult("maas_endpoint", "red", "LITELLM_API_BASE not set"))
        return checks

    inventory = rubric.get("model_inventory", [])
    for model_spec in inventory:
        name = model_spec["name"]

        try:
            start = time.time()
            resp = httpx.post(
                f"{litellm_url.rstrip('/')}/v1/chat/completions",
                headers={"Authorization": f"Bearer {litellm_key}"} if litellm_key else {},
                json={
                    "model": name,
                    "messages": [{"role": "user", "content": "Say hello in one word."}],
                    "max_tokens": 10,
                },
                timeout=10.0,
            )
            latency_ms = (time.time() - start) * 1000

            if resp.status_code == 200:
                data = resp.json()
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                if content.strip():
                    checks.append(CheckResult(f"live_{name}", "green", f"Response OK ({latency_ms:.0f}ms): {content[:50]}"))
                else:
                    checks.append(CheckResult(f"live_{name}", "red", f"Empty response from {name}"))

                threshold = model_spec.get("latency_threshold_ms", 5000)
                if latency_ms <= threshold:
                    checks.append(CheckResult(f"latency_{name}", "green", f"{latency_ms:.0f}ms (threshold: {threshold}ms)"))
                else:
                    checks.append(CheckResult(f"latency_{name}", "red", f"{latency_ms:.0f}ms exceeds {threshold}ms"))
            else:
                checks.append(CheckResult(f"live_{name}", "red", f"HTTP {resp.status_code}: {resp.text[:100]}"))
        except Exception as e:
            checks.append(CheckResult(f"live_{name}", "red", f"Error: {e}"))

    if not inventory:
        checks.append(CheckResult("live_no_models", "green", "No models in inventory (external MAAS)"))

    return checks


def check_resource_budget(repo_path: Path, rubric: dict) -> list[CheckResult]:
    """Check resource requirements fit Xeon 6 tier."""
    checks = []
    gpu_re = re.compile(r'nvidia\.com/gpu|gpu_count|gpus?:\s*[1-9]', re.IGNORECASE)

    for ext in ["*.yaml", "*.yml", "*.j2"]:
        for f in repo_path.rglob(ext):
            if ".git" in f.parts:
                continue
            try:
                text = f.read_text(errors="ignore")
                if gpu_re.search(text):
                    rel = str(f.relative_to(repo_path))
                    checks.append(CheckResult(f"no_gpu_{rel}", "red", f"GPU resource request in {rel}"))
            except Exception:
                pass

    if not any(c.name.startswith("no_gpu_") for c in checks):
        checks.append(CheckResult("no_gpu_requests", "green", "No GPU resource requests found"))

    return checks


def run_alignment(repo_path: Path, rubric_path: Path) -> AlignmentResult:
    """Run full model alignment check against a rubric."""
    rubric = load_rubric(rubric_path)
    repo_path = Path(repo_path).resolve()

    result = AlignmentResult(
        repo_name=repo_path.name,
        rubric_id=rubric.get("id", ""),
    )

    result.dimensions["model_compliance"] = check_model_compliance(repo_path, rubric)
    result.dimensions["inference_routing"] = check_inference_routing(repo_path, rubric)
    result.dimensions["live_inference"] = check_live_inference(rubric)
    result.dimensions["resource_budget"] = check_resource_budget(repo_path, rubric)

    return result
