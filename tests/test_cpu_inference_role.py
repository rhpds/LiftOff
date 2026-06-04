#!/usr/bin/env python3
"""Stage 2: CPU Inference Role — Ansible role structure and security tests."""

import pytest
import yaml
from pathlib import Path


ROLE_BASE = Path("ansible/collections/rhpds/intel_inference/roles")
CPU_ROLE = ROLE_BASE / "ocp4_workload_intel_cpu_inference"
DEMO_ROLE = ROLE_BASE / "ocp4_workload_intel_rh_inference_demo"


# ─── Role Structure ───


class TestRoleStructure:

    def test_role_exists(self, project_root):
        assert (project_root / CPU_ROLE).is_dir()

    def test_defaults_defined(self, project_root):
        defaults = yaml.safe_load(
            (project_root / CPU_ROLE / "defaults" / "main.yml").read_text()
        )
        for key in ["intel_cpu_inference_image", "intel_cpu_inference_model",
                     "intel_cpu_inference_cpu_request", "intel_cpu_inference_memory_request",
                     "intel_cpu_inference_port"]:
            assert key in defaults, f"Missing default: {key}"

    def test_meta_defined(self, project_root):
        meta_path = project_root / CPU_ROLE / "meta" / "main.yml"
        assert meta_path.exists()
        meta = yaml.safe_load(meta_path.read_text())
        assert "galaxy_info" in meta


# ─── Task Files ───


class TestTaskFiles:

    def test_pre_workload(self, project_root):
        content = (project_root / CPU_ROLE / "tasks" / "pre_workload.yml").read_text()
        assert "k8s_info" in content or "assert" in content

    def test_workload(self, project_root):
        content = (project_root / CPU_ROLE / "tasks" / "workload.yml").read_text()
        assert "kubernetes.core.k8s" in content

    def test_post_workload(self, project_root):
        content = (project_root / CPU_ROLE / "tasks" / "post_workload.yml").read_text()
        assert "debug" in content

    def test_remove_workload(self, project_root):
        content = (project_root / CPU_ROLE / "tasks" / "remove_workload.yml").read_text()
        assert "absent" in content


# ─── Templates ───


class TestTemplates:

    def test_deployment_template(self, project_root):
        content = (project_root / CPU_ROLE / "templates" / "vllm-cpu-deployment.yaml.j2").read_text()
        assert "securityContext" in content
        assert "readinessProbe" in content or "startupProbe" in content
        assert "resources" in content

    def test_service_template(self, project_root):
        content = (project_root / CPU_ROLE / "templates" / "vllm-cpu-service.yaml.j2").read_text()
        assert "ClusterIP" in content
        assert "intel_cpu_inference_port" in content

    def test_pvc_template(self, project_root):
        content = (project_root / CPU_ROLE / "templates" / "model-cache-pvc.yaml.j2").read_text()
        assert "PersistentVolumeClaim" in content
        assert "intel_cpu_inference_model_cache_size" in content


# ─── Security ───


class TestSecurity:

    def test_non_root(self, project_root):
        content = (project_root / CPU_ROLE / "templates" / "vllm-cpu-deployment.yaml.j2").read_text()
        assert "runAsNonRoot: true" in content

    def test_no_privilege_escalation(self, project_root):
        content = (project_root / CPU_ROLE / "templates" / "vllm-cpu-deployment.yaml.j2").read_text()
        assert "allowPrivilegeEscalation: false" in content

    def test_seccomp_profile(self, project_root):
        content = (project_root / CPU_ROLE / "templates" / "vllm-cpu-deployment.yaml.j2").read_text()
        assert "RuntimeDefault" in content

    def test_drop_all_capabilities(self, project_root):
        content = (project_root / CPU_ROLE / "templates" / "vllm-cpu-deployment.yaml.j2").read_text()
        assert "drop:" in content
        assert "ALL" in content


# ─── Gateway Integration ───


class TestGatewayIntegration:

    def test_configmap_conditional(self, project_root):
        content = (project_root / DEMO_ROLE / "templates" / "gateway-configmap.yaml.j2").read_text()
        assert "intel_rh_inference_local_cpu_backend" in content

    def test_local_cpu_backend_block(self, project_root):
        content = (project_root / DEMO_ROLE / "templates" / "gateway-configmap.yaml.j2").read_text()
        assert "local-cpu" in content

    def test_defaults_have_local_cpu_vars(self, project_root):
        defaults = yaml.safe_load(
            (project_root / DEMO_ROLE / "defaults" / "main.yml").read_text()
        )
        assert "intel_rh_inference_local_cpu_backend" in defaults
        assert "intel_cpu_inference_port" in defaults


# ─── Collection ───


class TestCollection:

    def test_galaxy_version_bumped(self, collection_dir):
        galaxy = yaml.safe_load((collection_dir / "galaxy.yml").read_text())
        version = galaxy["version"]
        major, minor, patch = (int(x) for x in version.split("."))
        assert (major, minor) >= (0, 2), f"galaxy.yml version {version} should be >= 0.2.0"
