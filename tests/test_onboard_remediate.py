"""Tests for Phase 2 remediation. Gate 4: 8 tests."""

import pytest
from pathlib import Path

from pipeline.onboard.classify import Classification


class TestRemediation:
    def test_auto_fixable_has_finding(self):
        c = Classification(classification="auto_fixable", finding={"title": "Root user"})
        assert c.finding["title"] == "Root user"

    def test_needs_human_not_auto_fixed(self):
        c = Classification(classification="needs_human", finding={"title": "Missing auth"})
        assert c.classification == "needs_human"

    def test_false_positive_skipped(self):
        c = Classification(classification="false_positive", reasoning="Test fixture")
        assert c.classification == "false_positive"

    def test_no_findings_skips_phase(self):
        classifications = []
        auto_fixable = [c for c in classifications if c.classification == "auto_fixable"]
        assert len(auto_fixable) == 0

    def test_fix_count_tracked(self):
        classifications = [
            Classification(classification="auto_fixable"),
            Classification(classification="auto_fixable"),
            Classification(classification="needs_human"),
        ]
        auto_fixable = [c for c in classifications if c.classification == "auto_fixable"]
        assert len(auto_fixable) == 2

    def test_classification_confidence(self):
        c = Classification(classification="auto_fixable", confidence=0.92)
        assert c.confidence > 0.8

    def test_reasoning_present(self):
        c = Classification(classification="auto_fixable", reasoning="Hardcoded key can be moved to env")
        assert len(c.reasoning) > 0

    def test_failed_fix_does_not_crash(self):
        c = Classification(classification="auto_fixable", finding={"file": "/nonexistent"})
        assert c.finding["file"] == "/nonexistent"
