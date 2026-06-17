"""RED tests for LLM synthesis. Gate 7: 8 tests."""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from pipeline.preflight.llm import (
    synthesize, load_prompt, LLMResult,
)


class TestLoadPrompt:
    def test_load_synthesis_prompt(self):
        prompt = load_prompt("preflight-synthesis")
        assert prompt["id"] == "preflight-synthesis"
        assert "system" in prompt
        assert "user" in prompt
        assert prompt["model"] == "granite-3-2-8b-instruct"

    def test_load_trend_prompt(self):
        prompt = load_prompt("preflight-trend")
        assert prompt["id"] == "preflight-trend"
        assert prompt["tier"] == "micro"

    def test_missing_prompt_raises(self):
        with pytest.raises(FileNotFoundError):
            load_prompt("nonexistent-prompt")


def _mock_llm_response(text="Risk assessment looks clean."):
    """Create a mock httpx response mimicking LiteLLM chat completion."""
    resp = MagicMock()
    resp.json.return_value = {
        "choices": [{"message": {"content": text}}],
        "usage": {"prompt_tokens": 100, "completion_tokens": 50},
    }
    return resp


class TestSynthesize:
    def test_produces_risk_narrative(self):
        with patch("pipeline.preflight.llm.httpx.post", return_value=_mock_llm_response()):
            result = synthesize(
                novascan_summary={"tier": "partner", "cpu_cores": 8},
                darkscope_summary={"grade": "B", "critical": 0, "high": 2},
                health_summary="All services UP",
                model_summary="granite-3.2-8b: 95ms",
                litellm_url="http://mock:4000",
            )
        assert isinstance(result, LLMResult)
        assert len(result.text) > 0

    def test_tracks_token_count(self):
        with patch("pipeline.preflight.llm.httpx.post", return_value=_mock_llm_response()):
            result = synthesize(
                novascan_summary={}, darkscope_summary={},
                health_summary="", model_summary="",
                litellm_url="http://mock:4000",
            )
        assert result.tokens_in >= 0
        assert result.tokens_out >= 0

    def test_tracks_latency(self):
        with patch("pipeline.preflight.llm.httpx.post", return_value=_mock_llm_response()):
            result = synthesize(
                novascan_summary={}, darkscope_summary={},
                health_summary="", model_summary="",
                litellm_url="http://mock:4000",
            )
        assert result.latency_ms >= 0

    def test_llm_unavailable_returns_fallback(self):
        with patch("pipeline.preflight.llm.httpx.post", side_effect=ConnectionError):
            result = synthesize(
                novascan_summary={}, darkscope_summary={},
                health_summary="", model_summary="",
                litellm_url="http://mock:4000",
            )
        assert result.available is False
        assert result.text == ""
        assert result.error is not None

    def test_empty_scans_handled(self):
        with patch("pipeline.preflight.llm.httpx.post", return_value=_mock_llm_response()):
            result = synthesize(
                novascan_summary={}, darkscope_summary={},
                health_summary="", model_summary="",
                litellm_url="http://mock:4000",
            )
        assert isinstance(result, LLMResult)
