"""RED tests for receipt generation. Gate 10: 5 tests."""

import json
import pytest
from pathlib import Path

from pipeline.preflight.receipt import generate_receipt, save_receipt
from pipeline.preflight.verdict import Verdict
from pipeline.preflight.scanners import ScanResults, NovaScanResult, DarkScopeResult
from pipeline.preflight.health import HealthResults, ServiceCheck
from pipeline.preflight.llm import LLMResult


class TestGenerateReceipt:
    def test_receipt_has_required_fields(self):
        verdict = Verdict(ready=True, status="READY")
        receipt = generate_receipt("test-demo", verdict)
        assert receipt["type"] == "preflight"
        assert receipt["demo_name"] == "test-demo"
        assert receipt["verdict"] == "READY"
        assert "timestamp" in receipt
        assert "blockers" in receipt

    def test_receipt_includes_scan_data(self):
        verdict = Verdict(ready=True, status="READY")
        scans = ScanResults(
            novascan=NovaScanResult(tier="partner"),
            darkscope=DarkScopeResult(grade="B"),
        )
        receipt = generate_receipt("demo", verdict, scans=scans)
        assert receipt["novascan_tier"] == "partner"
        assert receipt["darkscope_grade"] == "B"

    def test_receipt_includes_llm_analysis(self):
        verdict = Verdict(ready=True, status="READY", analysis="All looks good")
        llm = LLMResult(text="All looks good", tokens_in=100, tokens_out=50, latency_ms=200)
        receipt = generate_receipt("demo", verdict, llm_analysis=llm)
        assert receipt["llm_analysis"] == "All looks good"
        assert receipt["llm_tokens_in"] == 100


class TestSaveReceipt:
    def test_saves_to_correct_path(self, tmp_path):
        receipt = {"type": "preflight", "demo_name": "test", "timestamp": "2026-06-12"}
        path = save_receipt(receipt, tmp_path)
        assert path.exists()
        assert "preflight-test" in path.name
        data = json.loads(path.read_text())
        assert data["type"] == "preflight"

    def test_receipt_is_valid_json(self, tmp_path):
        receipt = {"type": "preflight", "demo_name": "test", "verdict": "READY"}
        path = save_receipt(receipt, tmp_path)
        data = json.loads(path.read_text())
        assert data == receipt
