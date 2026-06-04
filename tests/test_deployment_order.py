#!/usr/bin/env python3
"""Stage 3: Deployment order — workload and role ordering validation."""

import pytest
import yaml
from pathlib import Path


def load_agnosticv(path):
    content = path.read_text()
    lines = [l for l in content.split("\n") if not l.startswith("#include")]
    return yaml.safe_load("\n".join(lines))


class TestDeploymentOrder:

    def test_platform_deploys_database_before_gateway(self, project_root):
        content = (project_root / "ansible/playbooks/deploy-platform.yaml").read_text()
        db_pos = content.find("database")
        gw_pos = content.find("gateway")
        assert db_pos < gw_pos, "Database role must come before gateway"

    def test_dedicated_cpu_inference_after_demo(self, agnosticv_dir):
        data = load_agnosticv(agnosticv_dir / "ai-qs-intel-inference-dedicated/common.yaml")
        workloads = data["workloads"]
        demo_idx = next(i for i, w in enumerate(workloads) if "inference_demo" in w)
        cpu_idx = next(i for i, w in enumerate(workloads) if "cpu_inference" in w)
        assert cpu_idx > demo_idx, "CPU inference must come after demo role (needs namespace)"

    def test_namespace_before_demo_in_partner(self, agnosticv_dir):
        data = load_agnosticv(agnosticv_dir / "ai-qs-intel-inference-tenant/common.yaml")
        workloads = data["workloads"]
        ns_idx = next(i for i, w in enumerate(workloads) if "tenant_namespace" in w)
        demo_idx = next(i for i, w in enumerate(workloads) if "inference_demo" in w)
        assert ns_idx < demo_idx, "Namespace must be created before demo deployment"

    def test_namespace_before_demo_in_dedicated(self, agnosticv_dir):
        data = load_agnosticv(agnosticv_dir / "ai-qs-intel-inference-dedicated/common.yaml")
        workloads = data["workloads"]
        ns_idx = next(i for i, w in enumerate(workloads) if "tenant_namespace" in w)
        demo_idx = next(i for i, w in enumerate(workloads) if "inference_demo" in w)
        assert ns_idx < demo_idx

    def test_litellm_before_demo(self, agnosticv_dir):
        for tier in ["tenant", "dedicated"]:
            data = load_agnosticv(agnosticv_dir / f"ai-qs-intel-inference-{tier}/common.yaml")
            workloads = data["workloads"]
            litellm_idx = next(i for i, w in enumerate(workloads) if "litellm" in w)
            demo_idx = next(i for i, w in enumerate(workloads) if "inference_demo" in w)
            assert litellm_idx < demo_idx, f"{tier}: LiteLLM key must be generated before demo deployment"
