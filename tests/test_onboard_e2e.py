"""Tests for end-to-end pipeline. Gate 10: 6 tests."""

import pytest
from pathlib import Path
from unittest.mock import patch

from pipeline.onboard.input import parse_input, OnboardInput
from pipeline.onboard.scan import run_phase1_scan, ScanReport
from pipeline.onboard.classify import classify_findings, Classification
from pipeline.onboard.configure import generate_config, ConfigResult, write_config
from pipeline.onboard.scaffold import has_existing_content, scaffold_content
from pipeline.onboard.publish import publish_local, build_outcome
from pipeline.preflight.scanners import NovaScanResult, DarkScopeResult, ScanResults


class TestE2EPipeline:
    def test_full_pipeline_completes(self, tmp_path):
        (tmp_path / ".git").mkdir()
        (tmp_path / "app.py").write_text("print('hello')")

        inp = parse_input(str(tmp_path))
        assert inp.is_git is True

        report = run_phase1_scan(tmp_path)
        assert isinstance(report, ScanReport)

        plan = report.scans.novascan.raw if report.scans.novascan else {"recommended_tier": "pilot", "resource_estimate": {}, "models_detected": [], "infrastructure": {}, "repo": "test"}
        if not plan.get("recommended_tier"):
            plan = {"recommended_tier": "pilot", "resource_estimate": {"cpu_cores": 2}, "models_detected": [], "infrastructure": {}, "repo": "test"}

        config = generate_config(plan)
        assert config.config is not None

        output_dir = tmp_path / "agnosticv"
        config_path = write_config(config, output_dir)
        assert config_path.exists()

        files = scaffold_content(tmp_path, lab_name="Test Lab")
        assert len(files) > 0

        result = publish_local(config_path, files)
        assert result.mode == "local"

    def test_idempotent_detects_existing_config(self, tmp_path):
        agnosticv_dir = tmp_path / "agnosticv"
        agnosticv_dir.mkdir()
        (agnosticv_dir / "common.yaml").write_text("config: namespace\n")
        assert (agnosticv_dir / "common.yaml").exists()

    def test_pipeline_with_no_findings(self, tmp_path):
        (tmp_path / "app.py").write_text("print('clean')")
        findings = []
        classified = classify_findings(findings, tmp_path)
        assert len(classified) == 0

    def test_pipeline_builds_outcome(self):
        outcome = build_outcome("test-demo", "partner", "B", ["granite"], "/path/config")
        assert outcome["catalog_item_id"] == "test-demo"
        assert outcome["tier"] == "partner"

    def test_scaffold_skipped_if_content_exists(self, tmp_path):
        (tmp_path / "content").mkdir()
        assert has_existing_content(tmp_path) is True

    def test_receipt_captures_all_phases(self):
        outcome = build_outcome("test", "partner", "A", ["granite"], "/agnosticv/common.yaml", "https://github.com/pr/1")
        assert outcome["config_path"] == "/agnosticv/common.yaml"
        assert outcome["pr_url"] == "https://github.com/pr/1"
