import pytest
from pathlib import Path


@pytest.fixture
def project_root():
    return Path(__file__).parent.parent


@pytest.fixture
def agnosticv_dir(project_root):
    return project_root / "agnosticv"


@pytest.fixture
def collection_dir(project_root):
    return project_root / "ansible" / "collections" / "rhpds" / "intel_inference"
