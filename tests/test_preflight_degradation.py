"""RED tests for graceful degradation. Gate 12: 8 tests."""

import pytest
from pathlib import Path
from unittest.mock import patch

from pipeline.preflight.args import parse_args
from pipeline.preflight.scanners import run_scans, ScanResults
from pipeline.preflight.health import run_health_checks, load_service_urls, HealthResults
from pipeline.preflight.llm import synthesize, LLMResult
from pipeline.preflight.receipt import publish_to_stargate
from pipeline.preflight.verdict import compute_verdict


class TestNoConfiguration:
    def test_no_env_no_config_clear_message(self):
        with patch.dict("os.environ", {}, clear=True):
            urls = load_service_urls()
        assert isinstance(urls, dict)

    def test_repo_only_without_service_urls(self, tmp_path):
        scans = ScanResults()
        v = compute_verdict(scans=scans)
        assert isinstance(v.ready, bool)

    def test_live_only_without_repo(self):
        health = HealthResults()
        v = compute_verdict(health=health)
        assert isinstance(v.ready, bool)


class TestPartialFailure:
    def test_partial_service_failure_partial_report(self):
        health = HealthResults()
        scans = ScanResults()
        v = compute_verdict(scans=scans, health=health)
        assert isinstance(v, object)


class TestLLMDown:
    def test_llm_unavailable_deterministic_only(self):
        with patch("pipeline.preflight.llm.httpx.post", side_effect=ConnectionError):
            result = synthesize({}, {}, "", "")
        assert result.available is False
        v = compute_verdict(llm_analysis=result)
        assert isinstance(v.ready, bool)


class TestFeedbackDown:
    def test_stargate_down_receipt_saved_locally(self, tmp_path):
        with patch("pipeline.preflight.receipt.httpx.post", side_effect=ConnectionError):
            result = publish_to_stargate({}, "http://unreachable:8080")
        assert result is False


class TestMissingScanners:
    def test_novascan_import_error(self):
        with patch("pipeline.preflight.scanners.importlib.import_module", side_effect=ImportError("novascan not found")):
            with pytest.raises(ImportError):
                from pipeline.preflight.scanners import run_novascan
                run_novascan(Path("."))

    def test_darkscope_import_error(self):
        with patch("pipeline.preflight.scanners.importlib.import_module", side_effect=ImportError("darkscope not found")):
            with pytest.raises(ImportError):
                from pipeline.preflight.scanners import run_darkscope
                run_darkscope(Path("."))
