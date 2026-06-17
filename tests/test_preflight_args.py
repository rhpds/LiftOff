"""RED tests for preflight argument parsing. Gate 1: 8 tests."""

import pytest
from pathlib import Path

from pipeline.preflight.args import parse_args, PreflightArgs, ArgParseError


class TestRepoMode:
    def test_parse_repo_path(self, tmp_path):
        result = parse_args(str(tmp_path))
        assert result.repo_path == tmp_path
        assert result.mode == "repo"
        assert result.live_demo is None

    def test_parse_tilde_path(self):
        result = parse_args("~/Documents/platform-dashboard")
        assert result.repo_path == Path("~/Documents/platform-dashboard").expanduser()
        assert result.mode == "repo"

    def test_no_arguments_defaults_to_cwd(self):
        result = parse_args("")
        assert result.repo_path == Path.cwd()
        assert result.mode == "repo"

    def test_trailing_slash_stripped(self, tmp_path):
        result = parse_args(str(tmp_path) + "/")
        assert result.repo_path == tmp_path


class TestLiveMode:
    def test_parse_live_with_name(self):
        result = parse_args("--live enterprise-rag")
        assert result.live_demo == "enterprise-rag"
        assert result.mode == "live"
        assert result.repo_path is None

    def test_parse_live_without_name(self):
        result = parse_args("--live")
        assert result.live_demo == "default"
        assert result.mode == "live"


class TestFullMode:
    def test_parse_combined(self, tmp_path):
        result = parse_args(f"{tmp_path} --live enterprise-rag")
        assert result.repo_path == tmp_path
        assert result.live_demo == "enterprise-rag"
        assert result.mode == "full"


class TestValidation:
    def test_invalid_path_raises(self):
        with pytest.raises(ArgParseError, match="does not exist"):
            parse_args("/nonexistent/path/to/nowhere")
