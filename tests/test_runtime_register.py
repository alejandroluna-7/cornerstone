"""Unit tests for cornerstone/domain/register.py (ADR-0112)."""

from __future__ import annotations

import json
import urllib.error
from unittest.mock import MagicMock, patch


from cornerstone.domain.register import (
    _get_github_repo,
    _is_valid_slug,
    _normalize_slug,
    _parse_github_repo,
    _post_project,
    _read_cornerstone,
    register_project,
)


# ---------------------------------------------------------------------------
# _normalize_slug
# ---------------------------------------------------------------------------


def test_normalize_slug_lowercase():
    assert _normalize_slug("MyService") == "myservice"


def test_normalize_slug_spaces_to_hyphens():
    assert _normalize_slug("my service") == "my-service"


def test_normalize_slug_strips_leading_trailing():
    assert _normalize_slug("---my-api---") == "my-api"


def test_normalize_slug_special_chars():
    assert _normalize_slug("my!@#service") == "my-service"


def test_normalize_slug_already_valid():
    assert _normalize_slug("my-service") == "my-service"


# ---------------------------------------------------------------------------
# _is_valid_slug
# ---------------------------------------------------------------------------


def test_is_valid_slug_valid():
    assert _is_valid_slug("my-service") is True


def test_is_valid_slug_underscores():
    assert _is_valid_slug("my_service_v2") is True


def test_is_valid_slug_empty():
    assert _is_valid_slug("") is False


def test_is_valid_slug_uppercase():
    assert _is_valid_slug("MyService") is False


def test_is_valid_slug_spaces():
    assert _is_valid_slug("my service") is False


# ---------------------------------------------------------------------------
# _parse_github_repo
# ---------------------------------------------------------------------------


def test_parse_github_repo_ssh():
    assert _parse_github_repo("git@github.com:owner/repo.git") == "owner/repo"


def test_parse_github_repo_ssh_alias():
    assert (
        _parse_github_repo("git@github.com-deacero:grupodeacero/are-modernization")
        == "grupodeacero/are-modernization"
    )


def test_parse_github_repo_https():
    assert _parse_github_repo("https://github.com/owner/repo.git") == "owner/repo"


def test_parse_github_repo_https_no_git_suffix():
    assert _parse_github_repo("https://github.com/owner/repo") == "owner/repo"


def test_parse_github_repo_unknown_host():
    assert _parse_github_repo("https://gitlab.com/owner/repo.git") == ""


def test_parse_github_repo_empty():
    assert _parse_github_repo("") == ""


# ---------------------------------------------------------------------------
# _read_cornerstone
# ---------------------------------------------------------------------------


def test_read_cornerstone_missing(tmp_path):
    assert _read_cornerstone(tmp_path) == {}


def test_read_cornerstone_valid(tmp_path):
    (tmp_path / ".cornerstone").write_text('{"starter": "api"}')
    assert _read_cornerstone(tmp_path) == {"starter": "api"}


def test_read_cornerstone_invalid_json(tmp_path):
    (tmp_path / ".cornerstone").write_text("not json {{{")
    assert _read_cornerstone(tmp_path) == {}


# ---------------------------------------------------------------------------
# _get_github_repo
# ---------------------------------------------------------------------------


def test_get_github_repo_success(tmp_path):
    with patch("cornerstone.domain.register.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="git@github.com:owner/repo.git\n",
        )
        result = _get_github_repo(tmp_path)
    assert result == "owner/repo"


def test_get_github_repo_git_failure(tmp_path):
    with patch("cornerstone.domain.register.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=1, stdout="")
        result = _get_github_repo(tmp_path)
    assert result == ""


def test_get_github_repo_timeout(tmp_path):
    import subprocess

    with patch(
        "cornerstone.domain.register.subprocess.run",
        side_effect=subprocess.TimeoutExpired("git", 5),
    ):
        result = _get_github_repo(tmp_path)
    assert result == ""


# ---------------------------------------------------------------------------
# _post_project
# ---------------------------------------------------------------------------


def test_post_project_201(tmp_path):
    body = {"slug": "my-service", "starter": "api"}

    class FakeResponse:
        status = 201

        def read(self):
            return json.dumps(body).encode()

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

    with patch(
        "cornerstone.domain.register.urllib.request.urlopen",
        return_value=FakeResponse(),
    ):
        status, resp_body = _post_project(
            "https://lodge.example.com", "token", "my-service", "api", "owner/repo"
        )
    assert status == 201
    assert resp_body["slug"] == "my-service"


def test_post_project_http_error():
    error = urllib.error.HTTPError(
        "url",
        422,
        "Unprocessable",
        {},
        None,  # type: ignore[arg-type]
    )
    error.read = lambda: b'{"detail": "invalid_slug"}'

    with patch("cornerstone.domain.register.urllib.request.urlopen", side_effect=error):
        status, body = _post_project(
            "https://lodge.example.com", "token", "bad", "api", ""
        )
    assert status == 422
    assert body.get("detail") == "invalid_slug"


def test_post_project_http_error_unreadable_body():
    error = urllib.error.HTTPError(
        "url",
        500,
        "Server Error",
        {},
        None,  # type: ignore[arg-type]
    )
    error.read = lambda: b"not json {"

    with patch("cornerstone.domain.register.urllib.request.urlopen", side_effect=error):
        status, body = _post_project(
            "https://lodge.example.com", "token", "svc", "api", ""
        )
    assert status == 500
    assert body == {}


# ---------------------------------------------------------------------------
# register_project — integration through mocks
# ---------------------------------------------------------------------------


def test_register_project_success(tmp_path):
    (tmp_path / ".cornerstone").write_text('{"starter": "api"}')

    with (
        patch(
            "cornerstone.domain.register.load_credentials",
            return_value=("https://lodge.example.com", "tok"),
        ),
        patch(
            "cornerstone.domain.register._post_project",
            return_value=(201, {"slug": tmp_path.name}),
        ),
        patch("cornerstone.domain.register._get_github_repo", return_value="org/repo"),
    ):
        result = register_project(path=tmp_path)
    assert result == 0


def test_register_project_already_registered(tmp_path):
    (tmp_path / ".cornerstone").write_text('{"starter": "api"}')

    with (
        patch(
            "cornerstone.domain.register.load_credentials",
            return_value=("https://lodge.example.com", "tok"),
        ),
        patch(
            "cornerstone.domain.register._post_project",
            return_value=(200, {"slug": tmp_path.name}),
        ),
        patch("cornerstone.domain.register._get_github_repo", return_value=""),
    ):
        result = register_project(path=tmp_path)
    assert result == 0


def test_register_project_no_credentials(tmp_path):
    with patch("cornerstone.domain.register.load_credentials", return_value=None):
        result = register_project(path=tmp_path)
    assert result == 1


def test_register_project_lodge_error(tmp_path, capsys):
    (tmp_path / ".cornerstone").write_text('{"starter": "mcp"}')

    with (
        patch(
            "cornerstone.domain.register.load_credentials",
            return_value=("https://lodge.example.com", "tok"),
        ),
        patch(
            "cornerstone.domain.register._post_project",
            return_value=(422, {"detail": "invalid_slug"}),
        ),
        patch("cornerstone.domain.register._get_github_repo", return_value=""),
    ):
        result = register_project(path=tmp_path)
    assert result == 1


def test_register_project_explicit_slug(tmp_path):
    (tmp_path / ".cornerstone").write_text('{"starter": "api"}')
    captured = {}

    def fake_post(url, key, slug, starter, github_repo):
        captured["slug"] = slug
        return 201, {}

    with (
        patch(
            "cornerstone.domain.register.load_credentials",
            return_value=("https://lodge.example.com", "tok"),
        ),
        patch("cornerstone.domain.register._post_project", side_effect=fake_post),
        patch("cornerstone.domain.register._get_github_repo", return_value=""),
    ):
        result = register_project(path=tmp_path, slug="custom-slug")
    assert result == 0
    assert captured["slug"] == "custom-slug"


def test_register_project_uses_dir_name_as_slug(tmp_path):
    project_dir = tmp_path / "my-service"
    project_dir.mkdir()

    captured = {}

    def fake_post(url, key, slug, starter, github_repo):
        captured["slug"] = slug
        return 201, {}

    with (
        patch(
            "cornerstone.domain.register.load_credentials",
            return_value=("https://lodge.example.com", "tok"),
        ),
        patch("cornerstone.domain.register._post_project", side_effect=fake_post),
        patch("cornerstone.domain.register._get_github_repo", return_value=""),
    ):
        result = register_project(path=project_dir)
    assert result == 0
    assert captured["slug"] == "my-service"


def test_register_project_injected_credentials(tmp_path):
    """server_url + api_key args bypass load_credentials."""
    (tmp_path / ".cornerstone").write_text('{"starter": "api"}')

    with (
        patch(
            "cornerstone.domain.register._post_project",
            return_value=(201, {}),
        ),
        patch("cornerstone.domain.register._get_github_repo", return_value=""),
    ):
        result = register_project(
            path=tmp_path,
            server_url="https://custom.lodge.com",
            api_key="injected-key",
        )
    assert result == 0


def test_register_project_invalid_explicit_slug(tmp_path):
    with (
        patch(
            "cornerstone.domain.register.load_credentials",
            return_value=("https://lodge.example.com", "tok"),
        ),
    ):
        result = register_project(path=tmp_path, slug="INVALID SLUG!!!")
    assert result == 1


# ---------------------------------------------------------------------------
# runtime shim
# ---------------------------------------------------------------------------


def test_runtime_shim_re_exports_domain():
    """runtime/register.py must re-export register_project from domain."""
    import cornerstone.runtime.register as shim  # noqa: PLC0415

    assert shim.register_project is register_project
