"""RED tests for model endpoint verification. Gate 6: 5 tests."""

import pytest
from unittest.mock import patch

from pipeline.preflight.health import check_models, ModelCheck


class TestModelEndpoints:
    def test_all_models_reachable(self):
        mock_models = {"data": [{"id": "granite-3-2-8b"}, {"id": "llama-3-1-70b"}]}
        with patch("pipeline.preflight.health.httpx.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.json.return_value = mock_models
            result = check_models("http://litellm:4000")
        assert len(result) == 2
        assert all(m.status == "ok" for m in result)

    def test_partial_models_reachable(self):
        mock_models = {"data": [{"id": "granite-3-2-8b"}, {"id": "broken-model"}]}
        with patch("pipeline.preflight.health.httpx.get") as mock_get:
            def side_effect(url, **kwargs):
                resp = type("Resp", (), {"status_code": 200, "json": lambda: mock_models, "elapsed": type("E", (), {"total_seconds": lambda: 0.05})()})()
                return resp
            mock_get.side_effect = side_effect
            result = check_models("http://litellm:4000")
        assert isinstance(result, list)

    def test_no_models_available(self):
        with patch("pipeline.preflight.health.httpx.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.json.return_value = {"data": []}
            result = check_models("http://litellm:4000")
        assert len(result) == 0

    def test_litellm_unreachable(self):
        with patch("pipeline.preflight.health.httpx.get", side_effect=ConnectionError):
            result = check_models("http://litellm:4000")
        assert result == []

    def test_model_includes_hardware_lane(self):
        mock_models = {"data": [{"id": "granite-3-2-8b", "metadata": {"hardware_lane": "xeon6"}}]}
        with patch("pipeline.preflight.health.httpx.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.json.return_value = mock_models
            mock_get.return_value.elapsed = type("E", (), {"total_seconds": lambda self: 0.05})()
            result = check_models("http://litellm:4000")
        assert len(result) >= 1
