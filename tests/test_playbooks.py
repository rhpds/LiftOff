#!/usr/bin/env python3
"""Playbook validation — structure and role references."""

import pytest
import yaml
from pathlib import Path

PLAYBOOK_DIR = Path("ansible/playbooks")

EXPECTED_PLAYBOOKS = [
    "deploy-cpu.yaml",
    "deploy-gaudi.yaml",
    "deploy-platform.yaml",
    "discover-cluster.yaml",
    "health-check.yaml",
    "onboard-partner.yaml",
    "teardown.yaml",
]


class TestPlaybookStructure:

    def test_all_playbooks_exist(self, project_root):
        for name in EXPECTED_PLAYBOOKS:
            assert (project_root / PLAYBOOK_DIR / name).exists(), f"Missing: {name}"

    def test_all_playbooks_valid_yaml(self, project_root):
        for name in EXPECTED_PLAYBOOKS:
            path = project_root / PLAYBOOK_DIR / name
            data = yaml.safe_load(path.read_text())
            assert isinstance(data, list), f"{name} should be a YAML list of plays"
            assert len(data) > 0, f"{name} should have at least one play"

    def test_deploy_platform_includes_roles(self, project_root):
        content = (project_root / PLAYBOOK_DIR / "deploy-platform.yaml").read_text()
        assert "role" in content or "include_role" in content or "import_role" in content

    def test_onboard_partner_references_tenant_role(self, project_root):
        content = (project_root / PLAYBOOK_DIR / "onboard-partner.yaml").read_text()
        assert "tenant_onboard" in content

    def test_health_check_valid(self, project_root):
        path = project_root / PLAYBOOK_DIR / "health-check.yaml"
        data = yaml.safe_load(path.read_text())
        assert isinstance(data, list)

    def test_teardown_valid(self, project_root):
        data = yaml.safe_load(
            (project_root / PLAYBOOK_DIR / "teardown.yaml").read_text()
        )
        assert isinstance(data, list)
