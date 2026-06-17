"""RED tests for verdict logic. Gate 9: 10 tests."""

import pytest

from pipeline.preflight.verdict import compute_verdict, Verdict
from pipeline.preflight.scanners import ScanResults, NovaScanResult, DarkScopeResult
from pipeline.preflight.health import HealthResults, ServiceCheck, ModelCheck
from pipeline.preflight.llm import LLMResult


def _healthy_services():
    return HealthResults(services=[
        ServiceCheck(name="Launchpad", url="http://lp", status="up", critical=True),
        ServiceCheck(name="StarGate", url="http://sg", status="up", critical=True),
        ServiceCheck(name="DeepField", url="http://df", status="up", critical=True),
        ServiceCheck(name="GeoLux", url="http://gl", status="up", critical=True),
    ])


def _clean_scans():
    return ScanResults(
        novascan=NovaScanResult(tier="partner", cpu_cores=8, memory_gb=16),
        darkscope=DarkScopeResult(grade="A", risk_score=5, critical=0, high=0),
    )


class TestReadyVerdicts:
    def test_all_green_is_ready(self):
        v = compute_verdict(scans=_clean_scans(), health=_healthy_services())
        assert v.ready is True
        assert v.status == "READY"
        assert len(v.blockers) == 0

    def test_grade_b_is_ready(self):
        scans = _clean_scans()
        scans.darkscope.grade = "B"
        v = compute_verdict(scans=scans, health=_healthy_services())
        assert v.ready is True

    def test_grade_c_is_ready(self):
        scans = _clean_scans()
        scans.darkscope.grade = "C"
        v = compute_verdict(scans=scans, health=_healthy_services())
        assert v.ready is True


class TestNotReadyVerdicts:
    def test_critical_service_down(self):
        health = _healthy_services()
        health.services[0].status = "down"
        v = compute_verdict(scans=_clean_scans(), health=health)
        assert v.ready is False
        assert any("Launchpad" in b for b in v.blockers)

    def test_darkscope_grade_d(self):
        scans = _clean_scans()
        scans.darkscope.grade = "D"
        v = compute_verdict(scans=scans, health=_healthy_services())
        assert v.ready is False
        assert any("DarkScope" in b or "security" in b.lower() for b in v.blockers)

    def test_darkscope_grade_f(self):
        scans = _clean_scans()
        scans.darkscope.grade = "F"
        v = compute_verdict(scans=scans)
        assert v.ready is False

    def test_novascan_unsupported_infra(self):
        scans = _clean_scans()
        scans.novascan.warnings = ["unsupported_infrastructure: requires GPU not available"]
        v = compute_verdict(scans=scans)
        assert v.ready is False


class TestWarnings:
    def test_warnings_dont_block(self):
        scans = _clean_scans()
        scans.darkscope.medium = 3
        v = compute_verdict(scans=scans, health=_healthy_services())
        assert v.ready is True
        assert len(v.warnings) > 0


class TestLLMSupplement:
    def test_llm_analysis_included(self):
        llm = LLMResult(text="Risk assessment: model latency elevated", available=True)
        v = compute_verdict(scans=_clean_scans(), health=_healthy_services(), llm_analysis=llm)
        assert v.analysis == "Risk assessment: model latency elevated"

    def test_llm_does_not_override_ready(self):
        llm = LLMResult(text="CRITICAL RISK", available=True)
        v = compute_verdict(scans=_clean_scans(), health=_healthy_services(), llm_analysis=llm)
        assert v.ready is True
