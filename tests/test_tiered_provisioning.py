#!/usr/bin/env python3
"""Stage 1: Tiered Provisioning — catalog item validation."""

import pytest
import yaml
from pathlib import Path


def load_agnosticv_yaml(path):
    content = path.read_text()
    lines = [l for l in content.split("\n") if not l.startswith("#include")]
    return yaml.safe_load("\n".join(lines)), content


# ─── Catalog Structure ───


class TestCatalogStructure:

    def test_pilot_common_yaml_exists_and_valid(self, agnosticv_dir):
        path = agnosticv_dir / "ai-qs-intel-inference-pilot" / "common.yaml"
        assert path.exists()
        data, _ = load_agnosticv_yaml(path)
        assert isinstance(data, dict)
        assert "workloads" in data
        assert "__meta__" in data

    def test_pilot_stage_files_exist(self, agnosticv_dir):
        base = agnosticv_dir / "ai-qs-intel-inference-pilot"
        for f in ["dev.yaml", "test.yaml", "prod.yaml", "description.adoc"]:
            assert (base / f).exists(), f"Missing {f}"

    def test_dedicated_common_yaml_exists_and_valid(self, agnosticv_dir):
        path = agnosticv_dir / "ai-qs-intel-inference-dedicated" / "common.yaml"
        assert path.exists()
        data, _ = load_agnosticv_yaml(path)
        assert isinstance(data, dict)
        assert "workloads" in data
        assert "__meta__" in data

    def test_dedicated_stage_files_exist(self, agnosticv_dir):
        base = agnosticv_dir / "ai-qs-intel-inference-dedicated"
        for f in ["dev.yaml", "test.yaml", "prod.yaml", "description.adoc"]:
            assert (base / f).exists(), f"Missing {f}"

    def test_no_invented_meta_keys(self, agnosticv_dir):
        tenant, _ = load_agnosticv_yaml(
            agnosticv_dir / "ai-qs-intel-inference-tenant" / "common.yaml"
        )
        tenant_meta_keys = _flatten_keys(tenant.get("__meta__", {}))

        for tier in ["pilot", "dedicated"]:
            data, _ = load_agnosticv_yaml(
                agnosticv_dir / f"ai-qs-intel-inference-{tier}" / "common.yaml"
            )
            tier_meta_keys = _flatten_keys(data.get("__meta__", {}))
            invented = tier_meta_keys - tenant_meta_keys
            assert not invented, f"{tier} has invented __meta__ keys: {invented}"


# ─── Label Uniqueness ───


class TestLabelUniqueness:

    def test_unique_namespace_suffixes(self, agnosticv_dir):
        suffixes = set()
        for tier in ["pilot", "tenant", "dedicated"]:
            data, _ = load_agnosticv_yaml(
                agnosticv_dir / f"ai-qs-intel-inference-{tier}" / "common.yaml"
            )
            suffix_list = data.get("ocp4_workload_tenant_namespace_suffixes", [])
            for s in suffix_list:
                suffix = s["suffix"]
                assert suffix not in suffixes, f"Duplicate suffix: {suffix}"
                suffixes.add(suffix)
        assert len(suffixes) == 3

    def test_unique_sandbox_lab_labels(self, agnosticv_dir):
        tenant_dev, _ = load_agnosticv_yaml(
            agnosticv_dir / "ai-qs-intel-inference-tenant" / "dev.yaml"
        )
        dedicated_dev, _ = load_agnosticv_yaml(
            agnosticv_dir / "ai-qs-intel-inference-dedicated" / "dev.yaml"
        )
        tenant_lab = tenant_dev["__meta__"]["sandboxes"][0]["cloud_selector"]["lab"]
        ded_lab = dedicated_dev["__meta__"]["sandboxes"][0]["cloud_selector"]["lab"]
        assert tenant_lab != ded_lab, "Dedicated must use separate lab label"

    def test_tier_var_set(self, agnosticv_dir):
        for tier_name, expected in [("pilot", "pilot"), ("tenant", "partner"), ("dedicated", "dedicated")]:
            data, _ = load_agnosticv_yaml(
                agnosticv_dir / f"ai-qs-intel-inference-{tier_name}" / "common.yaml"
            )
            assert data.get("intel_rh_inference_tier") == expected, (
                f"{tier_name} should set intel_rh_inference_tier={expected}"
            )


# ─── Pilot Tier ───


class TestPilotTier:

    def test_minimal_workloads(self, agnosticv_dir):
        data, _ = load_agnosticv_yaml(
            agnosticv_dir / "ai-qs-intel-inference-pilot" / "common.yaml"
        )
        workloads = data["workloads"]
        assert len(workloads) == 2
        assert any("tenant_namespace" in w for w in workloads)
        assert any("litellm_virtual_keys" in w for w in workloads)
        assert not any("showroom" in w for w in workloads)
        assert not any("inference_demo" in w for w in workloads)

    def test_minimal_quotas(self, agnosticv_dir):
        data, _ = load_agnosticv_yaml(
            agnosticv_dir / "ai-qs-intel-inference-pilot" / "common.yaml"
        )
        quota = data["ocp4_workload_tenant_namespace_default_quota"]
        assert int(quota["limits.cpu"].strip('"')) <= 2
        assert "4Gi" in str(quota["limits.memory"])

    def test_no_hf_token_secret(self, agnosticv_dir):
        path = agnosticv_dir / "ai-qs-intel-inference-pilot" / "common.yaml"
        content = path.read_text()
        assert "ai-quickstart-hugging-face-token" not in content

    def test_full_model_list(self, agnosticv_dir):
        data, _ = load_agnosticv_yaml(
            agnosticv_dir / "ai-qs-intel-inference-pilot" / "common.yaml"
        )
        models = data["ocp4_workload_litellm_virtual_keys_models"]
        assert len(models) >= 10


# ─── Partner Tier ───


class TestPartnerTier:

    def test_full_workloads(self, agnosticv_dir):
        data, _ = load_agnosticv_yaml(
            agnosticv_dir / "ai-qs-intel-inference-tenant" / "common.yaml"
        )
        workloads = data["workloads"]
        assert len(workloads) == 5
        assert any("keycloak" in w for w in workloads)
        assert any("showroom" in w for w in workloads)
        assert any("inference_demo" in w for w in workloads)

    def test_tier_label(self, agnosticv_dir):
        data, _ = load_agnosticv_yaml(
            agnosticv_dir / "ai-qs-intel-inference-tenant" / "common.yaml"
        )
        assert data.get("intel_rh_inference_tier") == "partner"


# ─── Dedicated Tier ───


class TestDedicatedTier:

    def test_cpu_inference_workload(self, agnosticv_dir):
        data, _ = load_agnosticv_yaml(
            agnosticv_dir / "ai-qs-intel-inference-dedicated" / "common.yaml"
        )
        assert any("intel_cpu_inference" in w for w in data["workloads"])

    def test_local_cpu_backend_enabled(self, agnosticv_dir):
        data, _ = load_agnosticv_yaml(
            agnosticv_dir / "ai-qs-intel-inference-dedicated" / "common.yaml"
        )
        assert data.get("intel_rh_inference_local_cpu_backend") is True

    def test_larger_quotas(self, agnosticv_dir):
        data, _ = load_agnosticv_yaml(
            agnosticv_dir / "ai-qs-intel-inference-dedicated" / "common.yaml"
        )
        quota = data["ocp4_workload_tenant_namespace_default_quota"]
        assert int(quota["limits.cpu"].strip('"')) >= 40
        assert "64Gi" in str(quota["limits.memory"])

    def test_gpu_only_litellm(self, agnosticv_dir):
        data, _ = load_agnosticv_yaml(
            agnosticv_dir / "ai-qs-intel-inference-dedicated" / "common.yaml"
        )
        models = data["ocp4_workload_litellm_virtual_keys_models"]
        model_strs = [str(m) for m in models]
        for cpu_model in ["granite-2b-cpu", "phi3-mini-cpu", "qwen25-3b-cpu"]:
            assert cpu_model not in model_strs, f"{cpu_model} should not be in dedicated tier"

    def test_admins_only_access(self, agnosticv_dir):
        content = (agnosticv_dir / "ai-qs-intel-inference-dedicated" / "common.yaml").read_text()
        assert "access-restriction-admins-only" in content
        assert "access-restriction-quickstarts-ai" not in content

    def test_dedicated_namespace_suffix(self, agnosticv_dir):
        data, _ = load_agnosticv_yaml(
            agnosticv_dir / "ai-qs-intel-inference-dedicated" / "common.yaml"
        )
        suffixes = data["ocp4_workload_tenant_namespace_suffixes"]
        assert suffixes[0]["suffix"] == "intel-inference-dedicated"


# ─── Helpers ───


def _flatten_keys(d, prefix=""):
    keys = set()
    for k, v in d.items():
        full = f"{prefix}{k}"
        keys.add(full)
        if isinstance(v, dict):
            keys |= _flatten_keys(v, f"{full}.")
    return keys
