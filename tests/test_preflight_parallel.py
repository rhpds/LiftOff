"""RED tests for parallel scanning. Gate 4: 4 tests."""

import pytest
from pathlib import Path
from unittest.mock import patch

from pipeline.preflight.scanners import (
    run_scans, ScanResults, NovaScanResult, DarkScopeResult,
)


class TestParallelScanning:
    def test_both_succeed(self, tmp_path):
        result = run_scans(tmp_path)
        assert isinstance(result, ScanResults)
        assert result.novascan is not None
        assert result.darkscope is not None
        assert result.novascan_error is None
        assert result.darkscope_error is None

    def test_novascan_fails_darkscope_succeeds(self, tmp_path):
        with patch("pipeline.preflight.scanners.run_novascan", side_effect=Exception("NovaScan failed")):
            result = run_scans(tmp_path)
        assert result.novascan is None
        assert result.novascan_error is not None
        assert result.darkscope is not None

    def test_darkscope_fails_novascan_succeeds(self, tmp_path):
        with patch("pipeline.preflight.scanners.run_darkscope", side_effect=Exception("DarkScope failed")):
            result = run_scans(tmp_path)
        assert result.darkscope is None
        assert result.darkscope_error is not None
        assert result.novascan is not None

    def test_both_fail(self, tmp_path):
        with patch("pipeline.preflight.scanners.run_novascan", side_effect=Exception("fail")):
            with patch("pipeline.preflight.scanners.run_darkscope", side_effect=Exception("fail")):
                result = run_scans(tmp_path)
        assert result.novascan is None
        assert result.darkscope is None
        assert result.novascan_error is not None
        assert result.darkscope_error is not None
