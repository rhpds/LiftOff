"""Service health checks and model endpoint verification."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional

import httpx


@dataclass
class ServiceCheck:
    name: str
    url: str
    status: str = "unknown"  # up | down | degraded | timeout
    latency_ms: float = 0
    http_code: int = 0
    detail: str = ""
    critical: bool = True


@dataclass
class ModelCheck:
    name: str
    hardware_lane: str = ""
    status: str = "unknown"  # ok | error | timeout
    p50_latency_ms: float = 0
    detail: str = ""


@dataclass
class HealthResults:
    services: list[ServiceCheck] = field(default_factory=list)
    models: list[ModelCheck] = field(default_factory=list)


DEFAULT_SERVICES = {
    "Launchpad": {"env": "LAUNCHPAD_API_URL", "default": "http://launchpad-backend.launchpad-system.svc:8000", "path": "/health"},
    "StarGate": {"env": "STARGATE_API_URL", "default": "http://summit-demo-factory.stargate.svc:8080", "path": "/health"},
    "DeepField": {"env": "DEEPFIELD_API_URL", "default": "http://deepfield.deepfield.svc:8099", "path": "/health"},
    "GeoLux": {"env": "GEOLUX_API_URL", "default": "http://geolux-geolux.geolux.svc:8091", "path": "/health"},
    "LiteLLM": {"env": "LITELLM_API_BASE", "default": "", "path": "/health"},
}


def load_service_urls() -> dict[str, str]:
    """Load service URLs from env vars, config file, or defaults."""
    urls = {}
    for name, cfg in DEFAULT_SERVICES.items():
        env_val = os.environ.get(cfg["env"], "")
        if env_val:
            urls[name] = env_val
        elif cfg["default"]:
            urls[name] = cfg["default"]
    return urls


def check_service(name: str, url: str, path: str, timeout_s: float = 5.0) -> ServiceCheck:
    """Check a single service health endpoint."""
    full_url = f"{url.rstrip('/')}{path}"
    try:
        resp = httpx.get(full_url, timeout=timeout_s)
        latency = resp.elapsed.total_seconds() * 1000
        status = "up"
        try:
            body = resp.json()
            if body.get("status") == "degraded":
                status = "degraded"
        except Exception:
            pass
        return ServiceCheck(
            name=name, url=url, status=status,
            latency_ms=latency, http_code=resp.status_code,
        )
    except httpx.TimeoutException:
        return ServiceCheck(name=name, url=url, status="timeout")
    except (httpx.ConnectError, ConnectionError, OSError):
        return ServiceCheck(name=name, url=url, status="down")
    except Exception as e:
        return ServiceCheck(name=name, url=url, status="down", detail=str(e))


def check_models(litellm_url: str, timeout_s: float = 5.0) -> list[ModelCheck]:
    """Check model endpoints via LiteLLM /v1/models."""
    try:
        resp = httpx.get(f"{litellm_url.rstrip('/')}/v1/models", timeout=timeout_s)
        if resp.status_code != 200:
            return []
        data = resp.json()
        models = data.get("data", [])
        results = []
        for m in models:
            model_id = m.get("id", "unknown")
            hw = m.get("metadata", {}).get("hardware_lane", "")
            latency = resp.elapsed.total_seconds() * 1000
            results.append(ModelCheck(
                name=model_id, hardware_lane=hw, status="ok",
                p50_latency_ms=latency,
            ))
        return results
    except Exception:
        return []


def run_health_checks(config: Optional[dict] = None) -> HealthResults:
    """Run all health checks and model verifications."""
    urls = config or load_service_urls()
    results = HealthResults()

    for name, cfg in DEFAULT_SERVICES.items():
        url = urls.get(name, "")
        if not url:
            continue
        svc = check_service(name, url, cfg["path"])
        results.services.append(svc)

    litellm_url = urls.get("LiteLLM", "")
    if litellm_url:
        results.models = check_models(litellm_url)

    return results
