"""Tests for Launchpad feedback. Gate 9: 4 tests."""

import pytest
from unittest.mock import patch

from pipeline.onboard.publish import publish_to_launchpad, build_outcome


class TestLaunchpadFeedback:
    def test_event_type_is_demo_onboarded(self):
        outcome = build_outcome("test", "partner", "B")
        assert outcome["event_type"] == "demo-onboarded"

    def test_includes_catalog_item_id(self):
        outcome = build_outcome("enterprise-rag", "partner", "A")
        assert outcome["catalog_item_id"] == "enterprise-rag"

    def test_launchpad_unreachable_returns_false(self):
        with patch("pipeline.onboard.publish.httpx.post", side_effect=ConnectionError):
            result = publish_to_launchpad({"test": True}, "http://unreachable:8000")
        assert result is False

    def test_outcome_includes_pr_url(self):
        outcome = build_outcome("test", "partner", "B", pr_url="https://github.com/rhpds/agnosticv/pull/42")
        assert outcome["pr_url"] == "https://github.com/rhpds/agnosticv/pull/42"
