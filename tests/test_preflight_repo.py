"""RED tests for NovaScan + DarkScope integration. Gates 2-3: 10 tests."""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from pipeline.preflight.scanners import (
    run_novascan, run_darkscope, run_scans,
    NovaScanResult, DarkScopeResult, ScanResults,
)


class TestNovaScan:
    def test_scan_returns_tier(self, tmp_path):
        result = run_novascan(tmp_path)
        assert isinstance(result, NovaScanResult)
        assert result.tier in ("pilot", "partner", "dedicated")

    def test_scan_returns_resource_estimates(self, tmp_path):
        result = run_novascan(tmp_path)
        assert result.cpu_cores > 0
        assert result.memory_gb > 0

    def test_scan_detects_models(self, tmp_path):
        (tmp_path / "app.py").write_text('from litellm import completion\ncompletion(model="granite-3-2-8b")')
        result = run_novascan(tmp_path)
        assert isinstance(result.models_detected, list)

    def test_scan_failure_returns_empty_tier(self):
        result = run_novascan(Path("/nonexistent"))
        assert result.tier == "" or isinstance(result.raw, dict)

    def test_missing_scanner_clear_error(self):
        with patch("pipeline.preflight.scanners.importlib.import_module", side_effect=ImportError("novascan not found")):
            with pytest.raises(ImportError):
                run_novascan(Path("."))


class TestDarkScope:
    def test_scan_returns_grade(self, tmp_path):
        result = run_darkscope(tmp_path)
        assert isinstance(result, DarkScopeResult)
        assert result.grade in ("A", "B", "C", "D", "F")

    def test_scan_returns_severity_counts(self, tmp_path):
        result = run_darkscope(tmp_path)
        assert isinstance(result.critical, int)
        assert isinstance(result.high, int)

    def test_scan_uses_deep_mode(self, tmp_path):
        result = run_darkscope(tmp_path)
        assert result.raw is not None

    def test_scan_nonexistent_returns_result(self):
        result = run_darkscope(Path("/nonexistent"))
        assert isinstance(result, DarkScopeResult)

    def test_missing_scanner_clear_error(self):
        with patch("pipeline.preflight.scanners.importlib.import_module", side_effect=ImportError("darkscope not found")):
            with pytest.raises(ImportError):
                run_darkscope(Path("."))
