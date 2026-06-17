"""RED tests for LLM trend comparison. Gate 8: 6 tests."""

import json
import pytest
from pathlib import Path
from unittest.mock import patch

from pipeline.preflight.llm import compare_trend, find_previous_receipt, LLMResult


class TestFindPreviousReceipt:
    def test_finds_most_recent(self, tmp_path):
        (tmp_path / "preflight-demo-20260610.json").write_text(json.dumps({"verdict": "READY", "timestamp": "2026-06-10"}))
        (tmp_path / "preflight-demo-20260611.json").write_text(json.dumps({"verdict": "NOT READY", "timestamp": "2026-06-11"}))
        result = find_previous_receipt("demo", tmp_path)
        assert result is not None
        assert result["timestamp"] == "2026-06-11"

    def test_no_previous_returns_none(self, tmp_path):
        result = find_previous_receipt("demo", tmp_path)
        assert result is None

    def test_different_demo_not_matched(self, tmp_path):
        (tmp_path / "preflight-other-20260610.json").write_text(json.dumps({"verdict": "READY"}))
        result = find_previous_receipt("demo", tmp_path)
        assert result is None


def _mock_trend_response(text="No significant changes since last check."):
    from unittest.mock import MagicMock
    resp = MagicMock()
    resp.json.return_value = {
        "choices": [{"message": {"content": text}}],
        "usage": {"prompt_tokens": 80, "completion_tokens": 30},
    }
    return resp


class TestCompareTrend:
    def test_produces_trend_narrative(self):
        with patch("pipeline.preflight.llm.httpx.post", return_value=_mock_trend_response()):
            result = compare_trend(
                previous_receipt={"verdict": "READY", "darkscope_grade": "A", "model_latencies": {"granite": 95}},
                current_summary={"verdict": "READY", "darkscope_grade": "B", "model_latencies": {"granite": 340}},
                litellm_url="http://mock:4000",
            )
        assert isinstance(result, LLMResult)
        assert len(result.text) > 0

    def test_degradation_flagged(self):
        with patch("pipeline.preflight.llm.httpx.post", return_value=_mock_trend_response("Degradation: grade dropped from A to D")):
            result = compare_trend(
                previous_receipt={"darkscope_grade": "A", "model_latencies": {"granite": 95}},
                current_summary={"darkscope_grade": "D", "model_latencies": {"granite": 1200}},
                litellm_url="http://mock:4000",
            )
        assert isinstance(result, LLMResult)

    def test_llm_unavailable_returns_empty(self):
        with patch("pipeline.preflight.llm.httpx.post", side_effect=ConnectionError):
            result = compare_trend(
                previous_receipt={"verdict": "READY"},
                current_summary={"verdict": "READY"},
                litellm_url="http://mock:4000",
            )
        assert result.available is False
        assert result.text == ""
