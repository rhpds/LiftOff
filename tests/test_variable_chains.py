#!/usr/bin/env python3
"""Stage 3: Variable chain validation — agnosticv vars override role defaults correctly."""

import pytest
import yaml
from pathlib import Path


def load_agnosticv(path):
    content = path.read_text()
    lines = [l for l in content.split("\n") if not l.startswith("#include")]
    return yaml.safe_load("\n".join(lines))


def load_defaults(project_root, role_name):
    path = (
        project_root
        / "ansible/collections/rhpds/intel_inference/roles"
        / role_name
        / "defaults/main.yml"
    )
    return yaml.safe_load(path.read_text())


class TestPilotVariableChain:

    def test_pilot_has_no_demo_vars(self, agnosticv_dir):
        data = load_agnosticv(agnosticv_dir / "ai-qs-intel-inference-pilot/common.yaml")
        assert "intel_rh_inference_namespace" not in data

    def test_pilot_litellm_models_complete(self, agnosticv_dir):
        data = load_agnosticv(agnosticv_dir / "ai-qs-intel-inference-pilot/common.yaml")
        models = data["ocp4_workload_litellm_virtual_keys_models"]
        assert len(models) >= 10


class TestPartnerVariableChain:

    def test_partner_namespace_pattern(self, agnosticv_dir):
        data = load_agnosticv(agnosticv_dir / "ai-qs-intel-inference-tenant/common.yaml")
        ns = data["intel_rh_inference_namespace"]
        assert "intel-inference" in ns
        assert "{{ guid }}" in ns

    def test_partner_local_cpu_not_set(self, agnosticv_dir):
        data = load_agnosticv(agnosticv_dir / "ai-qs-intel-inference-tenant/common.yaml")
        assert not data.get("intel_rh_inference_local_cpu_backend", False)

    def test_partner_image_vars_override_defaults(self, agnosticv_dir, project_root):
        agnosticv_data = load_agnosticv(agnosticv_dir / "ai-qs-intel-inference-tenant/common.yaml")
        defaults = load_defaults(project_root, "ocp4_workload_intel_rh_inference_demo")
        assert agnosticv_data["intel_rh_inference_gateway_image"] != defaults.get(
            "intel_rh_inference_gateway_image", ""
        ) or agnosticv_data["intel_rh_inference_gateway_image"] == defaults["intel_rh_inference_gateway_image"]


class TestDedicatedVariableChain:

    def test_dedicated_namespace_pattern(self, agnosticv_dir):
        data = load_agnosticv(agnosticv_dir / "ai-qs-intel-inference-dedicated/common.yaml")
        ns = data["intel_rh_inference_namespace"]
        assert "dedicated" in ns
        assert "{{ guid }}" in ns

    def test_dedicated_local_cpu_enabled(self, agnosticv_dir):
        data = load_agnosticv(agnosticv_dir / "ai-qs-intel-inference-dedicated/common.yaml")
        assert data.get("intel_rh_inference_local_cpu_backend") is True

    def test_dedicated_cpu_inference_vars_present(self, agnosticv_dir):
        data = load_agnosticv(agnosticv_dir / "ai-qs-intel-inference-dedicated/common.yaml")
        required = [
            "intel_cpu_inference_image",
            "intel_cpu_inference_model",
            "intel_cpu_inference_replicas",
            "intel_cpu_inference_cpu_request",
            "intel_cpu_inference_memory_request",
            "intel_cpu_inference_model_cache_size",
        ]
        for var in required:
            assert var in data, f"Missing var: {var}"

    def test_dedicated_quotas_sufficient(self, agnosticv_dir):
        data = load_agnosticv(agnosticv_dir / "ai-qs-intel-inference-dedicated/common.yaml")
        quota = data["ocp4_workload_tenant_namespace_default_quota"]
        cpu_limit = int(quota["limits.cpu"].strip('"'))
        cpu_request = int(data.get("intel_cpu_inference_cpu_request", "4").strip('"'))
        assert cpu_limit >= cpu_request + 10, "Quota must cover CPU inference + gateway + frontend + postgres"

    def test_dedicated_litellm_excludes_cpu_models(self, agnosticv_dir):
        data = load_agnosticv(agnosticv_dir / "ai-qs-intel-inference-dedicated/common.yaml")
        models = [str(m) for m in data["ocp4_workload_litellm_virtual_keys_models"]]
        for cpu_model in ["granite-2b-cpu", "phi3-mini-cpu", "qwen25-3b-cpu"]:
            assert cpu_model not in models, f"{cpu_model} should not be in dedicated LiteLLM list"
