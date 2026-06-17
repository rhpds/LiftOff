"""Tests for Phase 1 scan. Gate 2: 10 tests."""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from pipeline.onboard.scan import run_phase1_scan, ScanReport
from pipeline.preflight.scanners import NovaScanResult, DarkScopeResult, ScanResults


class TestPhase1Scan:
    def test_produces_scan_report(self, tmp_path):
        (tmp_path / "app.py").write_text("print('hello')")
        report = run_phase1_scan(tmp_path)
        assert isinstance(report, ScanReport)

    def test_tier_from_novascan(self, tmp_path):
        (tmp_path / "app.py").write_text("print('hello')")
        report = run_phase1_scan(tmp_path)
        assert isinstance(report.tier, str)

    def test_grade_from_darkscope(self, tmp_path):
        (tmp_path / "app.py").write_text("print('hello')")
        report = run_phase1_scan(tmp_path)
        assert isinstance(report.security_grade, str)

    def test_critical_findings_are_blockers(self):
        scans = ScanResults(
            novascan=NovaScanResult(tier="partner"),
            darkscope=DarkScopeResult(grade="F", critical=3),
        )
        with patch("pipeline.onboard.scan.run_scans", return_value=scans):
            report = run_phase1_scan(Path("."))
        assert len(report.blockers) > 0

    def test_grade_d_is_blocker(self):
        scans = ScanResults(
            novascan=NovaScanResult(tier="partner"),
            darkscope=DarkScopeResult(grade="D", critical=0),
        )
        with patch("pipeline.onboard.scan.run_scans", return_value=scans):
            report = run_phase1_scan(Path("."))
        assert any("grade" in b.lower() for b in report.blockers)

    def test_grade_a_no_blockers(self):
        scans = ScanResults(
            novascan=NovaScanResult(tier="partner"),
            darkscope=DarkScopeResult(grade="A", critical=0, high=0),
        )
        with patch("pipeline.onboard.scan.run_scans", return_value=scans):
            report = run_phase1_scan(Path("."))
        assert len(report.blockers) == 0

    def test_novascan_failure_no_crash(self):
        scans = ScanResults(novascan_error="import failed", darkscope=DarkScopeResult(grade="B"))
        with patch("pipeline.onboard.scan.run_scans", return_value=scans):
            report = run_phase1_scan(Path("."))
        assert report.tier == ""

    def test_darkscope_failure_no_crash(self):
        scans = ScanResults(novascan=NovaScanResult(tier="partner"), darkscope_error="import failed")
        with patch("pipeline.onboard.scan.run_scans", return_value=scans):
            report = run_phase1_scan(Path("."))
        assert report.security_grade == ""

    def test_resources_formatted(self):
        scans = ScanResults(novascan=NovaScanResult(tier="partner", cpu_cores=8, memory_gb=16, storage_gb=20))
        with patch("pipeline.onboard.scan.run_scans", return_value=scans):
            report = run_phase1_scan(Path("."))
        assert "8" in report.resources
        assert "16" in report.resources

    def test_unsupported_infra_is_blocker(self):
        scans = ScanResults(
            novascan=NovaScanResult(tier="partner", warnings=["unsupported_infrastructure: needs GPU"]),
            darkscope=DarkScopeResult(grade="A"),
        )
        with patch("pipeline.onboard.scan.run_scans", return_value=scans):
            report = run_phase1_scan(Path("."))
        assert any("unsupported" in b.lower() for b in report.blockers)
