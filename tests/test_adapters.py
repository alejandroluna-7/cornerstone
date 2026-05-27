"""Tests for cornerstone/adapters/outbound/adapters.py (coverage gate)."""
from __future__ import annotations

import urllib.error
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from cornerstone.adapters.outbound.adapters import (
    SubprocessProcessAdapter,
    SubprocessGitAdapter,
    SubprocessGitHubCliAdapter,
    UrllibHttpAdapter,
)


# ── SubprocessProcessAdapter ─────────────────────────────────────────────────

class TestSubprocessProcessAdapter:
    def test_empty_cmd_raises(self):
        with pytest.raises(ValueError, match="Empty command list"):
            SubprocessProcessAdapter().run([])

    def test_exe_not_found_raises(self):
        with patch("shutil.which", return_value=None):
            with pytest.raises(FileNotFoundError):
                SubprocessProcessAdapter().run(["nonexistent_binary_xyz"])

    def test_successful_run(self):
        mock_result = MagicMock(returncode=0, stdout="out", stderr="")
        with patch("shutil.which", return_value="/usr/bin/echo"), \
             patch("subprocess.run", return_value=mock_result):
            rc, out, err = SubprocessProcessAdapter().run(["echo", "hi"])
        assert rc == 0
        assert out == "out"

    def test_run_with_cwd(self):
        mock_result = MagicMock(returncode=1, stdout="", stderr="err")
        with patch("shutil.which", return_value="/usr/bin/ls"), \
             patch("subprocess.run", return_value=mock_result):
            rc, _, err = SubprocessProcessAdapter().run(["ls"], cwd=Path("/tmp"))
        assert rc == 1
        assert err == "err"


# ── SubprocessGitAdapter ─────────────────────────────────────────────────────

class TestSubprocessGitAdapter:
    def test_get_git_raises_when_missing(self):
        with patch("shutil.which", return_value=None):
            with pytest.raises(FileNotFoundError, match="git"):
                SubprocessGitAdapter()._get_git()

    def test_config_get_returns_none_on_nonzero(self):
        mock_result = MagicMock(returncode=1, stdout="")
        with patch("shutil.which", return_value="/usr/bin/git"), \
             patch("subprocess.run", return_value=mock_result):
            result = SubprocessGitAdapter().config_get(Path("/tmp"), "user.name")
        assert result is None

    def test_current_branch(self):
        mock_result = MagicMock(returncode=0, stdout="main\n")
        with patch("shutil.which", return_value="/usr/bin/git"), \
             patch("subprocess.run", return_value=mock_result):
            branch = SubprocessGitAdapter().current_branch(Path("/tmp"))
        assert branch == "main"

    def test_tags_parses_output(self):
        mock_result = MagicMock(returncode=0, stdout="v1.0\nv1.1\n")
        with patch("shutil.which", return_value="/usr/bin/git"), \
             patch("subprocess.run", return_value=mock_result):
            tags = SubprocessGitAdapter().tags(Path("/tmp"))
        assert tags == ["v1.0", "v1.1"]


# ── SubprocessGitHubCliAdapter ───────────────────────────────────────────────

class TestSubprocessGitHubCliAdapter:
    def test_get_gh_raises_when_missing(self):
        with patch("shutil.which", return_value=None):
            with pytest.raises(FileNotFoundError, match="gh"):
                SubprocessGitHubCliAdapter()._get_gh()

    def test_create_repo_builds_correct_cmd(self):
        with patch("shutil.which", return_value="/usr/bin/gh"), \
             patch("subprocess.run") as mock_run:
            SubprocessGitHubCliAdapter().create_repo(
                Path("/tmp"), "my-repo", private=True, push=False
            )
        cmd = mock_run.call_args[0][0]
        assert "repo" in cmd
        assert "create" in cmd
        assert "--private" in cmd
        assert "--push" not in cmd


# ── UrllibHttpAdapter ────────────────────────────────────────────────────────

class TestUrllibHttpAdapter:
    def setup_method(self):
        self.adapter = UrllibHttpAdapter()

    def test_validate_url_rejects_bad_scheme(self):
        with pytest.raises(ValueError, match="Forbidden URL scheme"):
            self.adapter._validate_url("ftp://example.com")

    def test_validate_url_accepts_http(self):
        self.adapter._validate_url("http://example.com")

    def test_validate_url_accepts_https(self):
        self.adapter._validate_url("https://example.com")

    def test_post_json_success(self):
        mock_resp = MagicMock()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_resp.read.return_value = b""
        mock_resp.status = 201
        with patch("urllib.request.urlopen", return_value=mock_resp):
            status = self.adapter.post_json("https://example.com", {"k": "v"})
        assert status == 201

    def test_post_json_http_error(self):
        with patch("urllib.request.urlopen", side_effect=urllib.error.HTTPError(
            url="https://x.com", code=422, msg="Unprocessable", hdrs=None, fp=None
        )):
            status = self.adapter.post_json("https://example.com", {})
        assert status == 422

    def test_post_json_url_error(self):
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("timeout")):
            status = self.adapter.post_json("https://example.com", {})
        assert status == 500

    def test_get_status_success(self):
        mock_resp = MagicMock()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_resp.read.return_value = b""
        mock_resp.status = 200
        with patch("urllib.request.urlopen", return_value=mock_resp):
            status = self.adapter.get_status("https://example.com")
        assert status == 200

    def test_get_status_http_error(self):
        with patch("urllib.request.urlopen", side_effect=urllib.error.HTTPError(
            url="https://x.com", code=404, msg="Not Found", hdrs=None, fp=None
        )):
            status = self.adapter.get_status("https://example.com")
        assert status == 404

    def test_get_status_url_error(self):
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("unreachable")):
            status = self.adapter.get_status("https://example.com")
        assert status == 500
