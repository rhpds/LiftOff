"""Phase 3: Generate and validate AgnosticV config."""

from __future__ import annotations

import importlib
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import yaml

from pipeline.preflight.llm import load_prompt, _call_llm, LLMResult


LIFTOFF_REFERENCE = Path("~/Documents/liftoff/agnosticv/ai-qs-intel-inference-tenant/common.yaml").expanduser()


@dataclass
class ConfigResult:
    config: dict = None
    yaml_text: str = ""
    validation: Optional[LLMResult] = None
    output_path: Optional[Path] = None
    warnings: list[str] = None

    def __post_init__(self):
        if self.config is None:
            self.config = {}
        if self.warnings is None:
            self.warnings = []


def generate_config(
    scan_plan: dict,
    seats: int = 1,
    repo_url: str = "",
    slug: Optional[str] = None,
) -> ConfigResult:
    """Generate AgnosticV common.yaml from NovaScan scan results."""
    novascan_path = Path("~/Documents/novascan/src").expanduser()
    if str(novascan_path) not in sys.path:
        sys.path.insert(0, str(novascan_path))

    generator = importlib.import_module("novascan.generator")
    config = generator.generate_agnosticv(scan_plan, seats=seats, repo_url=repo_url, slug_override=slug)
    yaml_text = yaml.dump(config, default_flow_style=False, sort_keys=False)

    return ConfigResult(config=config, yaml_text=yaml_text)


def validate_config(
    config_result: ConfigResult,
    scan_plan: dict,
    litellm_url: Optional[str] = None,
    litellm_key: Optional[str] = None,
) -> ConfigResult:
    """Validate generated config via LLM and structural checks."""
    reference_keys = ""
    if LIFTOFF_REFERENCE.exists():
        try:
            ref = yaml.safe_load(LIFTOFF_REFERENCE.read_text())
            reference_keys = ", ".join(sorted(ref.keys()))
        except Exception:
            pass

    estimate = scan_plan.get("resource_estimate", {})
    prompt_cfg = load_prompt("onboard-validate")
    user_template = prompt_cfg.get("user", "")
    user_content = user_template.format(
        generated_yaml=config_result.yaml_text[:2000],
        cpu_cores=estimate.get("cpu_cores", 0),
        memory_gb=estimate.get("memory_gb", 0),
        storage_gb=estimate.get("storage_gb", 0),
        tier=scan_plan.get("recommended_tier", "unknown"),
        models=scan_plan.get("models_detected", []),
        infrastructure=scan_plan.get("infrastructure", {}),
        reference_keys=reference_keys,
    )

    result = _call_llm(prompt_cfg, user_content, litellm_url, litellm_key)
    config_result.validation = result

    if not result.available:
        config_result.warnings.append("LLM validation unavailable — structural checks only")
        _structural_validate(config_result, scan_plan)

    return config_result


def _structural_validate(config_result: ConfigResult, scan_plan: dict):
    """Basic structural validation without LLM."""
    cfg = config_result.config
    if "workloads" not in cfg:
        config_result.warnings.append("Missing 'workloads' key")
    if "config" not in cfg:
        config_result.warnings.append("Missing 'config' key")
    if cfg.get("config") != "namespace":
        config_result.warnings.append(f"Config type is '{cfg.get('config')}', expected 'namespace'")


def write_config(config_result: ConfigResult, output_dir: Path) -> Path:
    """Write common.yaml to the output directory."""
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "common.yaml"
    output_path.write_text(config_result.yaml_text)
    config_result.output_path = output_path
    return output_path
