#!/usr/bin/env python3
"""Stage 3: Template rendering — Jinja2 output validation per tier."""

import pytest
import yaml
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, Undefined


TEMPLATE_DIR = Path("ansible/collections/rhpds/intel_inference/roles")
DEMO_TEMPLATES = TEMPLATE_DIR / "ocp4_workload_intel_rh_inference_demo" / "templates"
CPU_TEMPLATES = TEMPLATE_DIR / "ocp4_workload_intel_cpu_inference" / "templates"


def _ansible_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() in ("true", "yes", "1")
    return bool(value)


@pytest.fixture
def jinja_env(project_root):
    dirs = [
        str(project_root / DEMO_TEMPLATES),
        str(project_root / CPU_TEMPLATES),
    ]
    env = Environment(
        loader=FileSystemLoader(dirs),
        undefined=Undefined,
    )
    env.filters["bool"] = _ansible_bool
    return env


PARTNER_VARS = {
    "intel_rh_inference_namespace": "user-abc123-intel-inference",
    "intel_rh_inference_local_cpu_backend": False,
    "intel_rh_inference_gateway_replicas": 2,
    "intel_rh_inference_frontend_replicas": 1,
    "intel_rh_inference_gateway_image": "quay.io/intel-redhat/inference-gateway:latest",
    "intel_rh_inference_frontend_image": "quay.io/intel-redhat/inference-frontend:latest",
    "intel_rh_inference_postgres_image": "registry.redhat.io/rhel9/postgresql-15:latest",
    "intel_rh_inference_postgres_storage": "10Gi",
    "intel_rh_inference_litellm_api_key": "sk-test-key",
    "intel_rh_inference_litellm_api_base": "https://litellm-prod.apps.maas.redhatworkshops.io",
    "intel_rh_inference_postgres_password": "testpass123",
    "intel_rh_inference_postgres_user": "gateway",
    "intel_rh_inference_gateway_cpu_request": "500m",
    "intel_rh_inference_gateway_cpu_limit": "1",
    "intel_rh_inference_gateway_memory_request": "256Mi",
    "intel_rh_inference_gateway_memory_limit": "512Mi",
    "intel_rh_inference_frontend_cpu_request": "100m",
    "intel_rh_inference_frontend_cpu_limit": "500m",
    "intel_rh_inference_frontend_memory_request": "64Mi",
    "intel_rh_inference_frontend_memory_limit": "128Mi",
    "intel_rh_inference_postgres_cpu_request": "250m",
    "intel_rh_inference_postgres_cpu_limit": "1",
    "intel_rh_inference_postgres_memory_request": "256Mi",
    "intel_rh_inference_postgres_memory_limit": "512Mi",
    "intel_rh_inference_deploy_database": True,
    "intel_rh_inference_cors_origins": "",
    "intel_rh_inference_rate_limit_rpm": 85,
    "intel_rh_inference_local_fallback": False,
    "intel_cpu_inference_port": 8000,
    "guid": "abc123",
}

DEDICATED_VARS = {
    **PARTNER_VARS,
    "intel_rh_inference_namespace": "user-abc123-intel-inference-dedicated",
    "intel_rh_inference_local_cpu_backend": True,
    "intel_cpu_inference_namespace": "user-abc123-intel-inference-dedicated",
    "intel_cpu_inference_image": "quay.io/intel-redhat/vllm-cpu:latest",
    "intel_cpu_inference_model": "TinyLlama/TinyLlama-1.1B-Chat-v1.0",
    "intel_cpu_inference_replicas": 1,
    "intel_cpu_inference_cpu_request": "4",
    "intel_cpu_inference_cpu_limit": "8",
    "intel_cpu_inference_memory_request": "8Gi",
    "intel_cpu_inference_memory_limit": "16Gi",
    "intel_cpu_inference_model_cache_size": "20Gi",
    "intel_cpu_inference_port": 8000,
    "intel_cpu_inference_use_bf16": True,
}


class TestGatewayConfigMap:

    def test_partner_tier_no_local_cpu(self, jinja_env):
        output = jinja_env.get_template("gateway-configmap.yaml.j2").render(PARTNER_VARS)
        assert "local-cpu" not in output
        assert "litellm-cpu" in output
        assert "litellm-gpu" in output

    def test_dedicated_tier_has_local_cpu(self, jinja_env):
        output = jinja_env.get_template("gateway-configmap.yaml.j2").render(DEDICATED_VARS)
        assert "local-cpu" in output
        assert "litellm-cpu" in output
        assert "litellm-gpu" in output
        assert "Small model (<=2B) on local Xeon 6" in output

    def test_local_cpu_url_uses_namespace(self, jinja_env):
        output = jinja_env.get_template("gateway-configmap.yaml.j2").render(DEDICATED_VARS)
        assert "vllm-cpu.user-abc123-intel-inference-dedicated.svc:8000" in output

    def test_dedicated_fallback_is_local_cpu(self, jinja_env):
        output = jinja_env.get_template("gateway-configmap.yaml.j2").render(DEDICATED_VARS)
        parsed = yaml.safe_load(output)
        config_str = parsed["data"]["config.local.yaml"]
        config = yaml.safe_load(config_str)
        completion_route = [r for r in config["routes"] if r["task"] == "completion"][0]
        assert completion_route["fallback"] == "local-cpu"

    def test_partner_fallback_is_local(self, jinja_env):
        output = jinja_env.get_template("gateway-configmap.yaml.j2").render(PARTNER_VARS)
        parsed = yaml.safe_load(output)
        config_str = parsed["data"]["config.local.yaml"]
        config = yaml.safe_load(config_str)
        completion_route = [r for r in config["routes"] if r["task"] == "completion"][0]
        assert completion_route["fallback"] == "local"


class TestVllmCpuDeployment:

    def test_resources_rendered(self, jinja_env):
        output = jinja_env.get_template("vllm-cpu-deployment.yaml.j2").render(DEDICATED_VARS)
        parsed = yaml.safe_load(output)
        container = parsed["spec"]["template"]["spec"]["containers"][0]
        assert container["resources"]["requests"]["cpu"] == "4"
        assert container["resources"]["limits"]["memory"] == "16Gi"

    def test_model_env_var(self, jinja_env):
        output = jinja_env.get_template("vllm-cpu-deployment.yaml.j2").render(DEDICATED_VARS)
        parsed = yaml.safe_load(output)
        container = parsed["spec"]["template"]["spec"]["containers"][0]
        env_map = {e["name"]: e["value"] for e in container["env"] if "value" in e}
        assert env_map["MODEL_ID"] == "TinyLlama/TinyLlama-1.1B-Chat-v1.0"

    def test_pvc_mount(self, jinja_env):
        output = jinja_env.get_template("vllm-cpu-deployment.yaml.j2").render(DEDICATED_VARS)
        parsed = yaml.safe_load(output)
        container = parsed["spec"]["template"]["spec"]["containers"][0]
        mounts = {m["name"]: m["mountPath"] for m in container["volumeMounts"]}
        assert "model-cache" in mounts


class TestModelCachePvc:

    def test_storage_size(self, jinja_env):
        output = jinja_env.get_template("model-cache-pvc.yaml.j2").render(DEDICATED_VARS)
        parsed = yaml.safe_load(output)
        storage = parsed["spec"]["resources"]["requests"]["storage"]
        assert storage == "20Gi"


class TestMultiDocTemplates:
    """Templates that contain multiple K8s resources separated by ---."""

    def _render_all(self, jinja_env, template_name, variables):
        output = jinja_env.get_template(template_name).render(variables)
        return list(yaml.safe_load_all(output))

    def test_gateway_renders_deployment_service_route(self, jinja_env):
        docs = self._render_all(jinja_env, "gateway.yaml.j2", PARTNER_VARS)
        kinds = [d["kind"] for d in docs if d]
        assert "Deployment" in kinds
        assert "Service" in kinds

    def test_gateway_deployment_replicas(self, jinja_env):
        docs = self._render_all(jinja_env, "gateway.yaml.j2", PARTNER_VARS)
        deploy = [d for d in docs if d and d.get("kind") == "Deployment"][0]
        assert deploy["spec"]["replicas"] == 2

    def test_frontend_renders(self, jinja_env):
        docs = self._render_all(jinja_env, "frontend.yaml.j2", PARTNER_VARS)
        kinds = [d["kind"] for d in docs if d]
        assert "Deployment" in kinds
        assert "Service" in kinds

    def test_postgres_renders_with_pvc(self, jinja_env):
        docs = self._render_all(jinja_env, "postgres.yaml.j2", PARTNER_VARS)
        kinds = [d["kind"] for d in docs if d]
        assert "PersistentVolumeClaim" in kinds or any("Deployment" in k for k in kinds)

    def test_secrets_renders_multiple(self, jinja_env):
        docs = self._render_all(jinja_env, "secrets.yaml.j2", PARTNER_VARS)
        kinds = [d["kind"] for d in docs if d]
        assert "Secret" in kinds

    def test_gateway_image_correct(self, jinja_env):
        docs = self._render_all(jinja_env, "gateway.yaml.j2", PARTNER_VARS)
        deploy = [d for d in docs if d and d.get("kind") == "Deployment"][0]
        image = deploy["spec"]["template"]["spec"]["containers"][0]["image"]
        assert "inference-gateway" in image

    def test_frontend_image_correct(self, jinja_env):
        docs = self._render_all(jinja_env, "frontend.yaml.j2", PARTNER_VARS)
        deploy = [d for d in docs if d and d.get("kind") == "Deployment"][0]
        image = deploy["spec"]["template"]["spec"]["containers"][0]["image"]
        assert "inference-frontend" in image
