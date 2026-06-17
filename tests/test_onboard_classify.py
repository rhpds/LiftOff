"""Tests for LLM finding classification. Gate 3: 10 tests."""

import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from pipeline.onboard.classify import (
    classify_finding, classify_findings, _fallback_classify,
    Classification,
)


def _mock_llm(classification="auto_fixable", confidence=0.9, reasoning="Clear fix"):
    resp = MagicMock()
    resp.json.return_value = {
        "choices": [{"message": {"content": json.dumps({
            "classification": classification,
            "confidence": confidence,
            "reasoning": reasoning,
        })}}],
        "usage": {"prompt_tokens": 80, "completion_tokens": 30},
    }
    return resp


class TestClassifyFinding:
    def test_auto_fixable_classified(self):
        with patch("pipeline.preflight.llm.httpx.post", return_value=_mock_llm("auto_fixable")):
            result = classify_finding(
                {"severity": "high", "title": "Hardcoded API key", "cwe": "CWE-798"},
                code_context="API_KEY = 'sk-1234'",
                litellm_url="http://mock:4000",
            )
        assert result.classification == "auto_fixable"
        assert result.confidence > 0

    def test_needs_human_classified(self):
        with patch("pipeline.preflight.llm.httpx.post", return_value=_mock_llm("needs_human", 0.7, "Architecture issue")):
            result = classify_finding(
                {"severity": "high", "title": "Missing auth"},
                litellm_url="http://mock:4000",
            )
        assert result.classification == "needs_human"

    def test_false_positive_classified(self):
        with patch("pipeline.preflight.llm.httpx.post", return_value=_mock_llm("false_positive", 0.95, "Test fixture")):
            result = classify_finding(
                {"severity": "high", "title": "Hardcoded key in test"},
                code_context="TEST_KEY = 'test-only-key'",
                litellm_url="http://mock:4000",
            )
        assert result.classification == "false_positive"

    def test_confidence_score_included(self):
        with patch("pipeline.preflight.llm.httpx.post", return_value=_mock_llm(confidence=0.85)):
            result = classify_finding({"severity": "high"}, litellm_url="http://mock:4000")
        assert result.confidence == 0.85

    def test_code_context_sent(self):
        with patch("pipeline.preflight.llm.httpx.post", return_value=_mock_llm()) as mock_post:
            classify_finding(
                {"severity": "high", "file": "app.py", "line": 10},
                code_context="line 10: SECRET='abc'",
                litellm_url="http://mock:4000",
            )
        call_args = mock_post.call_args
        body = call_args[1]["json"]
        assert "SECRET" in body["messages"][1]["content"]


class TestFallbackClassify:
    def test_critical_defaults_to_needs_human(self):
        result = _fallback_classify({"severity": "critical"})
        assert result.classification == "needs_human"

    def test_high_defaults_to_auto_fixable(self):
        result = _fallback_classify({"severity": "high"})
        assert result.classification == "auto_fixable"

    def test_llm_unavailable_uses_fallback(self):
        with patch("pipeline.preflight.llm.httpx.post", side_effect=ConnectionError):
            result = classify_finding({"severity": "high"}, litellm_url="http://mock:4000")
        assert result.classification in ("auto_fixable", "needs_human")


class TestClassifyFindings:
    def test_only_critical_high_classified(self):
        findings = [
            {"severity": "critical", "title": "A"},
            {"severity": "high", "title": "B"},
            {"severity": "medium", "title": "C"},
            {"severity": "low", "title": "D"},
        ]
        with patch("pipeline.onboard.classify.classify_finding") as mock_cf:
            mock_cf.return_value = Classification(classification="auto_fixable")
            results = classify_findings(findings, Path("."), litellm_url="http://mock:4000")
        assert len(results) == 2
        assert mock_cf.call_count == 2

    def test_reads_code_context_from_file(self, tmp_path):
        (tmp_path / "app.py").write_text("line1\nline2\nSECRET='bad'\nline4\n")
        findings = [{"severity": "high", "file": "app.py", "line": 3}]
        with patch("pipeline.onboard.classify.classify_finding") as mock_cf:
            mock_cf.return_value = Classification()
            classify_findings(findings, tmp_path, litellm_url="http://mock:4000")
        call_args = mock_cf.call_args
        assert "SECRET" in call_args[0][1]
