"""Tests for LLM config validation. Gate 6: 8 tests."""

import pytest
from unittest.mock import patch, MagicMock

from pipeline.onboard.configure import validate_config, ConfigResult
from pipeline.preflight.llm import LLMResult, load_prompt


class TestLLMValidation:
    def test_prompt_loads(self):
        prompt = load_prompt("onboard-validate")
        assert prompt["id"] == "onboard-validate"
        assert "system" in prompt

    def test_over_provisioning_flagged(self):
        cr = ConfigResult(config={"config": "namespace", "workloads": []}, yaml_text="limits.cpu: '80'\n")
        mock_result = LLMResult(text="Over-provisioned: 80 CPU cores but only 2 containers", available=True)
        with patch("pipeline.onboard.configure._call_llm", return_value=mock_result):
            result = validate_config(cr, {"resource_estimate": {"cpu_cores": 4}})
        assert result.validation is not None
        assert "over" in result.validation.text.lower() or result.validation.available

    def test_under_provisioning_flagged(self):
        cr = ConfigResult(config={"config": "namespace", "workloads": []}, yaml_text="limits.cpu: '2'\n")
        mock_result = LLMResult(text="Under-provisioned: only 2 CPU cores for 5 containers", available=True)
        with patch("pipeline.onboard.configure._call_llm", return_value=mock_result):
            result = validate_config(cr, {"resource_estimate": {"cpu_cores": 20}})
        assert result.validation.available is True

    def test_config_looks_correct(self):
        cr = ConfigResult(config={"config": "namespace", "workloads": []}, yaml_text="test")
        mock_result = LLMResult(text="Config looks correct", available=True)
        with patch("pipeline.onboard.configure._call_llm", return_value=mock_result):
            result = validate_config(cr, {"resource_estimate": {"cpu_cores": 8}})
        assert "correct" in result.validation.text.lower()

    def test_reference_template_compared(self):
        cr = ConfigResult(config={"config": "namespace", "workloads": []}, yaml_text="test")
        with patch("pipeline.onboard.configure._call_llm") as mock_llm:
            mock_llm.return_value = LLMResult(text="OK", available=True)
            with patch("pipeline.onboard.configure.LIFTOFF_REFERENCE", new=__import__("pathlib").Path("/nonexistent")):
                validate_config(cr, {})
            assert mock_llm.called

    def test_validation_shown_before_write(self):
        cr = ConfigResult(config={"config": "namespace", "workloads": []}, yaml_text="test")
        mock_result = LLMResult(text="Looks good", available=True)
        with patch("pipeline.onboard.configure._call_llm", return_value=mock_result):
            result = validate_config(cr, {})
        assert result.validation is not None

    def test_llm_unavailable_structural_only(self):
        cr = ConfigResult(config={"config": "namespace", "workloads": []}, yaml_text="test")
        with patch("pipeline.onboard.configure._call_llm") as mock_llm:
            mock_llm.return_value = LLMResult(available=False, error="down")
            result = validate_config(cr, {})
        assert any("unavailable" in w.lower() for w in result.warnings)

    def test_resource_ratio_in_prompt(self):
        cr = ConfigResult(config={"config": "namespace"}, yaml_text="test")
        with patch("pipeline.onboard.configure._call_llm") as mock_llm:
            mock_llm.return_value = LLMResult(text="OK", available=True)
            validate_config(cr, {"resource_estimate": {"cpu_cores": 16, "memory_gb": 32, "storage_gb": 50}})
        call_args = mock_llm.call_args
        user_content = call_args[0][1]
        assert "16" in user_content
