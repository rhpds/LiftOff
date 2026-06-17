"""RED tests for service health checks. Gate 5: 8 tests."""

import pytest
from unittest.mock import patch, AsyncMock

from pipeline.preflight.health import (
    check_service, run_health_checks, load_service_urls,
    ServiceCheck, HealthResults, DEFAULT_SERVICES,
)


class TestServiceCheck:
    def test_service_up(self):
        with patch("pipeline.preflight.health.httpx.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.elapsed.total_seconds.return_value = 0.045
            result = check_service("Launchpad", "http://localhost:8000", "/health")
        assert result.status == "up"
        assert result.latency_ms > 0
        assert result.http_code == 200

    def test_service_down(self):
        with patch("pipeline.preflight.health.httpx.get", side_effect=ConnectionError):
            result = check_service("Launchpad", "http://localhost:8000", "/health")
        assert result.status == "down"

    def test_service_timeout(self):
        import httpx as _httpx
        with patch("pipeline.preflight.health.httpx.get", side_effect=_httpx.TimeoutException("timeout")):
            result = check_service("Launchpad", "http://localhost:8000", "/health", timeout_s=0.1)
        assert result.status == "timeout"

    def test_service_degraded(self):
        with patch("pipeline.preflight.health.httpx.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.json.return_value = {"status": "degraded"}
            mock_get.return_value.elapsed.total_seconds.return_value = 0.1
            result = check_service("StarGate", "http://localhost:8080", "/health")
        assert result.status == "degraded"


class TestLoadServiceURLs:
    def test_env_vars_first(self):
        with patch.dict("os.environ", {"LAUNCHPAD_API_URL": "http://custom:8000"}):
            urls = load_service_urls()
        assert "Launchpad" in urls
        assert urls["Launchpad"] == "http://custom:8000"

    def test_defaults_when_no_env(self):
        with patch.dict("os.environ", {}, clear=True):
            urls = load_service_urls()
        for name, cfg in DEFAULT_SERVICES.items():
            if cfg["default"]:
                assert name in urls


class TestRunHealthChecks:
    def test_all_services_checked(self):
        with patch("pipeline.preflight.health.check_service") as mock_check:
            mock_check.return_value = ServiceCheck(name="test", url="http://test", status="up")
            result = run_health_checks()
        assert isinstance(result, HealthResults)
        assert len(result.services) >= 4

    def test_partial_failure_still_returns(self):
        def side_effect(name, url, path, **kwargs):
            if name == "DeepField":
                return ServiceCheck(name=name, url=url, status="down")
            return ServiceCheck(name=name, url=url, status="up")

        with patch("pipeline.preflight.health.check_service", side_effect=side_effect):
            result = run_health_checks()
        assert any(s.status == "down" for s in result.services)
        assert any(s.status == "up" for s in result.services)
