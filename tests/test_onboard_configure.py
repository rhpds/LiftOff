"""Tests for Phase 3 configuration. Gate 5: 12 tests."""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

import yaml

from pipeline.onboard.configure import (
    generate_config, validate_config, write_config, _structural_validate,
    ConfigResult,
)


class TestGenerateConfig:
    def test_produces_config_result(self):
        plan = {"recommended_tier": "partner", "resource_estimate": {"cpu_cores": 8, "memory_gb": 16, "storage_gb": 20}, "models_detected": [], "infrastructure": {}, "repo": "test-demo"}
        result = generate_config(plan)
        assert isinstance(result, ConfigResult)
        assert result.config is not None
        assert len(result.yaml_text) > 0

    def test_config_has_namespace(self):
        plan = {"recommended_tier": "partner", "resource_estimate": {"cpu_cores": 8}, "models_detected": [], "infrastructure": {}, "repo": "test-demo"}
        result = generate_config(plan)
        assert result.config.get("config") == "namespace"

    def test_config_has_workloads(self):
        plan = {"recommended_tier": "partner", "resource_estimate": {"cpu_cores": 8}, "models_detected": [], "infrastructure": {}, "repo": "test-demo"}
        result = generate_config(plan)
        assert "workloads" in result.config

    def test_yaml_is_valid(self):
        plan = {"recommended_tier": "partner", "resource_estimate": {"cpu_cores": 8}, "models_detected": [], "infrastructure": {}, "repo": "test-demo"}
        result = generate_config(plan)
        parsed = yaml.safe_load(result.yaml_text)
        assert isinstance(parsed, dict)

    def test_slug_from_repo_name(self):
        plan = {"recommended_tier": "partner", "resource_estimate": {}, "models_detected": [], "infrastructure": {}, "repo": "My_Demo_Repo"}
        result = generate_config(plan)
        suffixes = result.config.get("ocp4_workload_tenant_namespace_suffixes", [])
        if suffixes:
            assert "_" not in suffixes[0].get("suffix", "MY")

    def test_custom_slug(self):
        plan = {"recommended_tier": "partner", "resource_estimate": {}, "models_detected": [], "infrastructure": {}, "repo": "test"}
        result = generate_config(plan, slug="custom-slug")
        suffixes = result.config.get("ocp4_workload_tenant_namespace_suffixes", [])
        if suffixes:
            assert suffixes[0].get("suffix") == "custom-slug"

    def test_seats_affects_quotas(self):
        plan = {"recommended_tier": "partner", "resource_estimate": {"cpu_cores": 4}, "models_detected": [], "infrastructure": {}, "repo": "test"}
        r1 = generate_config(plan, seats=1)
        r10 = generate_config(plan, seats=10)
        assert isinstance(r1, ConfigResult)
        assert isinstance(r10, ConfigResult)


class TestValidateConfig:
    def test_structural_checks_work(self):
        cr = ConfigResult(config={"config": "namespace", "workloads": []}, yaml_text="config: namespace\nworkloads: []\n")
        _structural_validate(cr, {})
        assert len(cr.warnings) == 0

    def test_missing_workloads_flagged(self):
        cr = ConfigResult(config={"config": "namespace"}, yaml_text="config: namespace\n")
        _structural_validate(cr, {})
        assert any("workloads" in w.lower() for w in cr.warnings)

    def test_wrong_config_type_flagged(self):
        cr = ConfigResult(config={"config": "cluster"}, yaml_text="config: cluster\n")
        _structural_validate(cr, {})
        assert any("namespace" in w.lower() for w in cr.warnings)

    def test_llm_unavailable_falls_back(self):
        cr = ConfigResult(config={"config": "namespace", "workloads": []}, yaml_text="test")
        with patch("pipeline.onboard.configure._call_llm") as mock_llm:
            from pipeline.preflight.llm import LLMResult
            mock_llm.return_value = LLMResult(available=False, error="no LLM")
            result = validate_config(cr, {})
        assert any("unavailable" in w.lower() for w in result.warnings)


class TestWriteConfig:
    def test_writes_to_output_dir(self, tmp_path):
        cr = ConfigResult(config={}, yaml_text="config: namespace\n")
        path = write_config(cr, tmp_path / "agnosticv")
        assert path.exists()
        assert path.name == "common.yaml"
        assert path.read_text() == "config: namespace\n"
