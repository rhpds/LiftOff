"""RED tests for output formatting. Gate 13: 4 tests."""

import pytest

from pipeline.preflight.output import format_report
from pipeline.preflight.verdict import Verdict
from pipeline.preflight.scanners import ScanResults, NovaScanResult, DarkScopeResult
from pipeline.preflight.health import HealthResults, ServiceCheck, ModelCheck


class TestOutputFormatting:
    def test_contains_scanner_section(self):
        scans = ScanResults(
            novascan=NovaScanResult(tier="partner"),
            darkscope=DarkScopeResult(grade="B"),
        )
        verdict = Verdict(ready=True, status="READY")
        output = format_report("test-demo", verdict, scans=scans)
        assert "NovaScan" in output
        assert "DarkScope" in output

    def test_contains_service_section(self):
        health = HealthResults(services=[
            ServiceCheck(name="Launchpad", url="http://lp", status="up", latency_ms=45),
        ])
        verdict = Verdict(ready=True, status="READY")
        output = format_report("test-demo", verdict, health=health)
        assert "Launchpad" in output

    def test_verdict_prominently_displayed(self):
        verdict = Verdict(ready=True, status="READY", blockers=[])
        output = format_report("test-demo", verdict)
        assert "READY" in output

    def test_receipt_path_shown(self):
        verdict = Verdict(ready=True, status="READY")
        output = format_report("test-demo", verdict, receipt_path="test-receipts/preflight-test-20260612.json")
        assert "test-receipts/" in output
