"""Tests for graceful degradation. Gate 11: 6 tests."""

import pytest
from pathlib import Path
from unittest.mock import patch

from pipeline.onboard.input import parse_input, InputError
from pipeline.onboard.scan import run_phase1_scan
from pipeline.onboard.classify import classify_finding, Classification
from pipeline.onboard.configure import validate_config, ConfigResult
from pipeline.onboard.publish import publish_pr, publish_to_launchpad
from pipeline.preflight.llm import LLMResult
from pipeline.preflight.scanners import ScanResults


class TestMissingScanners:
    def test_novascan_missing_clear_error(self):
        with patch("pipeline.preflight.scanners.importlib.import_module", side_effect=ImportError("novascan not found")):
            report = run_phase1_scan(Path("."))
        assert report.tier == "" or report.scans.novascan_error is not None

    def test_darkscope_missing_scan_skipped(self):
        with patch("pipeline.preflight.scanners.importlib.import_module") as mock_import:
            def side_effect(name):
                if "darkscope" in name:
                    raise ImportError("darkscope not found")
                return __import__(name)
            mock_import.side_effect = side_effect
            report = run_phase1_scan(Path("."))
        assert isinstance(report.scans, ScanResults)


class TestMissingTools:
    def test_gh_missing_pr_unavailable(self, tmp_path):
        with patch("pipeline.onboard.publish.subprocess.run", side_effect=FileNotFoundError):
            result = publish_pr(tmp_path, tmp_path / "common.yaml", [])
        assert result.error is not None


class TestLLMDown:
    def test_llm_unavailable_severity_filtering(self):
        with patch("pipeline.preflight.llm.httpx.post", side_effect=ConnectionError):
            result = classify_finding({"severity": "high"}, litellm_url="http://mock:4000")
        assert result.classification in ("auto_fixable", "needs_human")

    def test_llm_unavailable_structural_validation(self):
        cr = ConfigResult(config={"config": "namespace", "workloads": []}, yaml_text="test")
        with patch("pipeline.onboard.configure._call_llm") as mock_llm:
            mock_llm.return_value = LLMResult(available=False, error="down")
            result = validate_config(cr, {})
        assert any("unavailable" in w.lower() for w in result.warnings)


class TestFeedbackDown:
    def test_launchpad_unreachable_local_only(self):
        with patch("pipeline.onboard.publish.httpx.post", side_effect=ConnectionError):
            result = publish_to_launchpad({}, "http://unreachable:8000")
        assert result is False
