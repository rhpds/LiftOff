"""Tests for onboard input handling. Gate 1: 7 tests."""

import pytest
from pathlib import Path

from pipeline.onboard.input import parse_input, OnboardInput, InputError


class TestLocalPath:
    def test_valid_directory(self, tmp_path):
        result = parse_input(str(tmp_path))
        assert result.repo_path == tmp_path
        assert result.repo_name == tmp_path.name

    def test_tilde_expansion(self):
        result = parse_input("~/Documents/platform-dashboard")
        assert result.repo_path == Path("~/Documents/platform-dashboard").expanduser()

    def test_nonexistent_path_raises(self):
        with pytest.raises(InputError, match="does not exist"):
            parse_input("/nonexistent/path/nowhere")

    def test_empty_input_raises(self):
        with pytest.raises(InputError, match="No repo"):
            parse_input("")

    def test_shell_injection_rejected(self):
        with pytest.raises(InputError, match="invalid characters"):
            parse_input("~/Documents/my-demo; rm -rf /")


class TestGitDetection:
    def test_git_repo_detected(self, tmp_path):
        (tmp_path / ".git").mkdir()
        result = parse_input(str(tmp_path))
        assert result.is_git is True

    def test_non_git_directory(self, tmp_path):
        result = parse_input(str(tmp_path))
        assert result.is_git is False
