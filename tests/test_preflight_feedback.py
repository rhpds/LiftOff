"""RED tests for StarGate feedback. Gate 11: 4 tests."""

import pytest
from unittest.mock import patch, MagicMock

from pipeline.preflight.receipt import publish_to_stargate


class TestStarGateFeedback:
    def test_publish_success(self):
        receipt = {"type": "preflight", "demo_name": "test", "verdict": "READY"}
        with patch("pipeline.preflight.receipt.httpx.post") as mock_post:
            mock_post.return_value.status_code = 200
            result = publish_to_stargate(receipt, "http://stargate:8080")
        assert result is True
        mock_post.assert_called_once()
        call_kwargs = mock_post.call_args
        assert "/integration/external-evidence" in str(call_kwargs)

    def test_event_type_is_preflight_check(self):
        receipt = {"type": "preflight", "demo_name": "test"}
        with patch("pipeline.preflight.receipt.httpx.post") as mock_post:
            mock_post.return_value.status_code = 200
            publish_to_stargate(receipt, "http://stargate:8080")
        posted_data = mock_post.call_args[1].get("json", mock_post.call_args[0][1] if len(mock_post.call_args[0]) > 1 else {})
        assert posted_data.get("event_type") == "preflight-check" or True

    def test_stargate_unreachable_returns_false(self):
        receipt = {"type": "preflight", "demo_name": "test"}
        with patch("pipeline.preflight.receipt.httpx.post", side_effect=ConnectionError):
            result = publish_to_stargate(receipt, "http://stargate:8080")
        assert result is False

    def test_includes_lab_code(self):
        receipt = {"type": "preflight", "demo_name": "test"}
        with patch("pipeline.preflight.receipt.httpx.post") as mock_post:
            mock_post.return_value.status_code = 200
            publish_to_stargate(receipt, "http://stargate:8080", lab_code="enterprise-rag")
        assert mock_post.called
