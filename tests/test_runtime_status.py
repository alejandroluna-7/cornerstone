"""Tests for cornerstone.runtime.status (Phase 5 absorption from tools/cornerstone.py)."""

import json
from datetime import datetime, timedelta
from unittest.mock import patch


from cornerstone.runtime.status import (
    REQUIRED_ENV_KEYS,
    SYNC_MAX_AGE_HOURS,
    _check_env,
    _check_github_auth,
    _check_observability,
    _check_skills_sync,
    _get_env_value,
    _sym,
    check_status,
)


# ---------------------------------------------------------------------------
# _get_env_value
# ---------------------------------------------------------------------------


def test_get_env_value_returns_value(tmp_path):
    (tmp_path / ".env").write_text("FOO=bar\nBAZ=qux\n")
    assert _get_env_value(str(tmp_path), "FOO") == "bar"


def test_get_env_value_returns_none_missing_key(tmp_path):
    (tmp_path / ".env").write_text("FOO=bar\n")
    assert _get_env_value(str(tmp_path), "MISSING") is None


def test_get_env_value_returns_none_no_env_file(tmp_path):
    assert _get_env_value(str(tmp_path), "FOO") is None


# ---------------------------------------------------------------------------
# _check_env
# ---------------------------------------------------------------------------


def test_check_env_passes_when_all_keys_present(tmp_path):
    env_content = "\n".join(f"{k}=value" for k in REQUIRED_ENV_KEYS)
    (tmp_path / ".env").write_text(env_content)
    assert _check_env(str(tmp_path)) is True


def test_check_env_passes_when_env_missing(tmp_path):
    # Missing .env is optional (ADR-0046) — aligns with doctor's behavior
    assert _check_env(str(tmp_path)) is True


def test_check_env_fails_when_key_absent(tmp_path):
    (tmp_path / ".env").write_text("AGENTIC_TELEMETRY_URL=http://example.com\n")
    assert _check_env(str(tmp_path)) is False


def test_check_env_ignores_comment_lines(tmp_path):
    lines = [f"{k}=value" for k in REQUIRED_ENV_KEYS]
    lines.insert(0, "# comment line")
    (tmp_path / ".env").write_text("\n".join(lines))
    assert _check_env(str(tmp_path)) is True


# ---------------------------------------------------------------------------
# _check_observability
# ---------------------------------------------------------------------------


def test_check_observability_passes_when_no_url(tmp_path):
    # No URL configured is optional (ADR-0046) — aligns with doctor's behavior
    with patch.dict("os.environ", {}, clear=True):
        assert _check_observability(str(tmp_path)) is True


def test_check_observability_returns_false_on_network_error(tmp_path):
    (tmp_path / ".env").write_text("AGENTIC_TELEMETRY_URL=http://localhost:1\n")
    assert _check_observability(str(tmp_path)) is False


# ---------------------------------------------------------------------------
# _check_github_auth
# ---------------------------------------------------------------------------


def test_check_github_auth_returns_true_when_gh_succeeds():
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0
        assert _check_github_auth() is True


def test_check_github_auth_returns_false_when_gh_fails():
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 1
        assert _check_github_auth() is False


def test_check_github_auth_returns_false_when_gh_not_found():
    with patch("subprocess.run", side_effect=FileNotFoundError()):
        assert _check_github_auth() is False


# ---------------------------------------------------------------------------
# _check_skills_sync
# ---------------------------------------------------------------------------


def test_check_skills_sync_returns_false_when_no_file(tmp_path):
    assert _check_skills_sync(str(tmp_path)) is False


def test_check_skills_sync_returns_true_when_recent(tmp_path):
    sync_file = tmp_path / ".agents" / ".last_sync"
    sync_file.parent.mkdir(parents=True)
    sync_file.write_text("synced")
    assert _check_skills_sync(str(tmp_path)) is True


def test_check_skills_sync_returns_false_when_stale(tmp_path):
    import os

    sync_file = tmp_path / ".agents" / ".last_sync"
    sync_file.parent.mkdir(parents=True)
    sync_file.write_text("synced")
    stale_time = (datetime.now() - timedelta(hours=SYNC_MAX_AGE_HOURS + 1)).timestamp()
    os.utime(sync_file, (stale_time, stale_time))
    assert _check_skills_sync(str(tmp_path)) is False


# ---------------------------------------------------------------------------
# _check_rtk
# ---------------------------------------------------------------------------


def test_check_rtk_returns_true_when_not_configured(tmp_path):
    from cornerstone.runtime.status import _check_rtk

    assert _check_rtk(str(tmp_path)) is True


def test_check_rtk_returns_false_when_enabled_but_binary_missing(tmp_path):
    import json
    from cornerstone.runtime.status import _check_rtk

    (tmp_path / ".cornerstone").write_text(
        json.dumps({"rtk": {"enabled": True, "install_dest": str(tmp_path / "rtk")}})
    )
    with patch("shutil.which", return_value=None):
        assert _check_rtk(str(tmp_path)) is False


def test_check_rtk_returns_true_when_enabled_and_installed(tmp_path):
    import json
    from cornerstone.runtime.status import _check_rtk

    rtk_bin = tmp_path / "rtk"
    rtk_bin.write_bytes(b"fake")
    (tmp_path / ".cornerstone").write_text(
        json.dumps({"rtk": {"enabled": True, "install_dest": str(rtk_bin)}})
    )
    with patch(
        "cornerstone.runtime.rtk._probe_installed_version", return_value="rtk 1.0.0"
    ):
        assert _check_rtk(str(tmp_path)) is True


# ---------------------------------------------------------------------------
# _sym helper
# ---------------------------------------------------------------------------


def test_sym_returns_checkmark_for_true():
    assert _sym(True) == "✓"


def test_sym_returns_cross_for_false():
    assert _sym(False) == "✗"


# ---------------------------------------------------------------------------
# check_status
# ---------------------------------------------------------------------------


def test_check_status_returns_0_when_all_pass(tmp_path, capsys):
    with (
        patch("cornerstone.runtime.status._check_env", return_value=True),
        patch("cornerstone.runtime.status._check_observability", return_value=True),
        patch("cornerstone.runtime.status._check_github_auth", return_value=True),
        patch("cornerstone.runtime.status._check_skills_sync", return_value=True),
        patch("cornerstone.runtime.status._check_rtk", return_value=True),
    ):
        result = check_status(json_output=False, base_dir=str(tmp_path))
    assert result == 0


def test_check_status_returns_1_when_any_fail(tmp_path, capsys):
    with (
        patch("cornerstone.runtime.status._check_env", return_value=False),
        patch("cornerstone.runtime.status._check_observability", return_value=True),
        patch("cornerstone.runtime.status._check_github_auth", return_value=True),
        patch("cornerstone.runtime.status._check_skills_sync", return_value=True),
        patch("cornerstone.runtime.status._check_rtk", return_value=True),
    ):
        result = check_status(json_output=False, base_dir=str(tmp_path))
    assert result == 1


def test_check_status_json_output_structure(tmp_path, capsys):
    with (
        patch("cornerstone.runtime.status._check_env", return_value=True),
        patch("cornerstone.runtime.status._check_observability", return_value=True),
        patch("cornerstone.runtime.status._check_github_auth", return_value=True),
        patch("cornerstone.runtime.status._check_skills_sync", return_value=True),
        patch("cornerstone.runtime.status._check_rtk", return_value=True),
    ):
        check_status(json_output=True, base_dir=str(tmp_path))
    out = capsys.readouterr().out
    data = json.loads(out)
    assert data["status"] == "healthy"
    assert set(data["checks"]) == {
        "environment",
        "observability_service",
        "github_auth",
        "skills_sync",
        "rtk",
    }


def test_check_status_json_unhealthy_when_fail(tmp_path, capsys):
    with (
        patch("cornerstone.runtime.status._check_env", return_value=False),
        patch("cornerstone.runtime.status._check_observability", return_value=False),
        patch("cornerstone.runtime.status._check_github_auth", return_value=False),
        patch("cornerstone.runtime.status._check_skills_sync", return_value=False),
        patch("cornerstone.runtime.status._check_rtk", return_value=False),
    ):
        check_status(json_output=True, base_dir=str(tmp_path))
    out = capsys.readouterr().out
    data = json.loads(out)
    assert data["status"] == "unhealthy"
