"""Tests for Phase 5 publish. Gate 8: 8 tests."""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from pipeline.onboard.publish import (
    publish_local, publish_pr, publish_to_launchpad, build_outcome,
    PublishResult,
)


class TestPublishLocal:
    def test_returns_files_list(self, tmp_path):
        config_path = tmp_path / "common.yaml"
        config_path.write_text("test")
        result = publish_local(config_path, ["content/nav.adoc"])
        assert result.mode == "local"
        assert len(result.files_written) == 2

    def test_no_git_operations(self, tmp_path):
        config_path = tmp_path / "common.yaml"
        config_path.write_text("test")
        result = publish_local(config_path, [])
        assert result.pr_url is None


class TestPublishPR:
    def test_gh_missing_returns_error(self, tmp_path):
        with patch("pipeline.onboard.publish.subprocess.run", side_effect=FileNotFoundError):
            result = publish_pr(tmp_path, tmp_path / "common.yaml", [])
        assert result.error is not None
        assert "gh" in result.error.lower()

    def test_pr_mode_set(self):
        result = PublishResult(mode="pr")
        assert result.mode == "pr"


class TestLaunchpadFeedback:
    def test_publish_success(self):
        with patch("pipeline.onboard.publish.httpx.post") as mock_post:
            mock_post.return_value.status_code = 200
            result = publish_to_launchpad({"event_type": "demo-onboarded"}, "http://launchpad:8000")
        assert result is True

    def test_publish_unreachable(self):
        with patch("pipeline.onboard.publish.httpx.post", side_effect=ConnectionError):
            result = publish_to_launchpad({}, "http://unreachable:8000")
        assert result is False


class TestBuildOutcome:
    def test_outcome_has_required_fields(self):
        outcome = build_outcome("test-demo", "partner", "B", ["granite-3-2-8b"])
        assert outcome["event_type"] == "demo-onboarded"
        assert outcome["tier"] == "partner"
        assert outcome["security_grade"] == "B"
        assert "timestamp" in outcome

    def test_outcome_includes_models(self):
        outcome = build_outcome("test", "pilot", "A", ["granite", "llama"])
        assert len(outcome["models"]) == 2
