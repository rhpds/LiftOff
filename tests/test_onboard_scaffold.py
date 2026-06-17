"""Tests for Phase 4 scaffolding. Gate 7: 6 tests."""

import pytest
from pathlib import Path

from pipeline.onboard.scaffold import has_existing_content, scaffold_content


class TestExistingContent:
    def test_detects_existing(self, tmp_path):
        (tmp_path / "content").mkdir()
        assert has_existing_content(tmp_path) is True

    def test_no_content_dir(self, tmp_path):
        assert has_existing_content(tmp_path) is False


class TestScaffoldContent:
    def test_creates_nav(self, tmp_path):
        files = scaffold_content(tmp_path, lab_name="Test Lab")
        nav_path = tmp_path / "content" / "modules" / "ROOT" / "nav.adoc"
        assert nav_path.exists()
        assert "Test Lab" in nav_path.read_text()

    def test_creates_index(self, tmp_path):
        files = scaffold_content(tmp_path, lab_name="Test Lab", lab_description="A test lab")
        index = tmp_path / "content" / "modules" / "ROOT" / "pages" / "index.adoc"
        assert index.exists()
        assert "Test Lab" in index.read_text()

    def test_creates_getting_started(self, tmp_path):
        files = scaffold_content(tmp_path)
        gs = tmp_path / "content" / "modules" / "ROOT" / "pages" / "01-getting-started.adoc"
        assert gs.exists()

    def test_returns_file_list(self, tmp_path):
        files = scaffold_content(tmp_path)
        assert len(files) == 3
        assert any("nav.adoc" in f for f in files)
