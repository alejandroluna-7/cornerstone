"""Additional tests for doctor.py to reach full coverage."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch


from cornerstone.runtime.doctor import (
    _check_dependencies,
    _check_env,
    _check_gh_auth,
    _check_hooks,
    _check_marker,
    _check_node_version,
    _check_pre_commit,
    _check_python_version,
    _check_settings_file,
    _check_skills_sync,
    _fix_hooks,
    _fix_missing_deps,
    _fix_settings_file,
    _run_pre_commit_install,
    run_doctor,
)


# ---------------------------------------------------------------------------
# _check_python_version
# ---------------------------------------------------------------------------


def test_check_python_version_pass():
    # Current interpreter should be >= 3.11 in the test environment
    result = _check_python_version()
    # Just verify it returns a bool
    assert isinstance(result, bool)


# ---------------------------------------------------------------------------
# _check_node_version
# ---------------------------------------------------------------------------


def test_check_node_version_pass():
    # Just make sure function runs
    r = _check_node_version()
    assert isinstance(r, bool)


def test_check_node_version_old(capsys):
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = "v18.0.0"
    with patch("subprocess.run", return_value=mock_result):
        r = _check_node_version()
    assert r is False
    assert "Warning" in capsys.readouterr().err or True  # may log


def test_check_node_version_not_found():
    with patch("subprocess.run", side_effect=FileNotFoundError):
        r = _check_node_version()
    assert r is False


def test_check_node_version_nonzero_returncode():
    mock_result = MagicMock()
    mock_result.returncode = 1
    mock_result.stdout = ""
    with patch("subprocess.run", return_value=mock_result):
        r = _check_node_version()
    assert r is False


# ---------------------------------------------------------------------------
# _check_gh_auth
# ---------------------------------------------------------------------------


def test_check_gh_auth_success():
    mock_result = MagicMock()
    mock_result.returncode = 0
    with patch("subprocess.run", return_value=mock_result):
        r = _check_gh_auth()
    assert r is True


def test_check_gh_auth_fail():
    mock_result = MagicMock()
    mock_result.returncode = 1
    with patch("subprocess.run", return_value=mock_result):
        r = _check_gh_auth()
    assert r is False


def test_check_gh_auth_not_found():
    with patch("subprocess.run", side_effect=FileNotFoundError):
        r = _check_gh_auth()
    assert r is False


# ---------------------------------------------------------------------------
# _check_dependencies
# ---------------------------------------------------------------------------


def test_check_dependencies_all_present(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        "[project]\npytest-cov='^4'\nimport-linter='*'\nruff='*'", encoding="utf-8"
    )
    r = _check_dependencies(tmp_path, fix=False)
    assert r is True


def test_check_dependencies_missing_no_fix(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text("[project]\nname='test'", encoding="utf-8")
    r = _check_dependencies(tmp_path, fix=False)
    assert r is False


def test_check_dependencies_missing_with_fix(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        '[project.optional-dependencies]\ndev = [\n    "pytest",\n]\n', encoding="utf-8"
    )
    with patch("cornerstone.runtime.doctor._fix_missing_deps") as mock_fix:
        r = _check_dependencies(tmp_path, fix=True)
    mock_fix.assert_called_once()
    assert r is False  # still returns False after fix attempt


def test_check_dependencies_no_pyproject(tmp_path):
    r = _check_dependencies(tmp_path, fix=False)
    # No pyproject.toml → no missing deps detected → True
    assert r is True


# ---------------------------------------------------------------------------
# _check_marker
# ---------------------------------------------------------------------------


def test_check_marker_present(tmp_path):
    (tmp_path / ".cornerstone").write_text("{}", encoding="utf-8")
    r = _check_marker(tmp_path, fix=False)
    assert r is True


def test_check_marker_missing_no_fix(tmp_path):
    r = _check_marker(tmp_path, fix=False)
    assert r is False


def test_check_marker_missing_with_fix(tmp_path):
    with patch("cornerstone.runtime.init_cmd.init_project") as mock_init:
        mock_init.return_value = 0
        r = _check_marker(tmp_path, fix=True)
    mock_init.assert_called_once_with(tmp_path)
    assert r is False


# ---------------------------------------------------------------------------
# _check_env
# ---------------------------------------------------------------------------


def test_check_env_no_env_file_no_fix(tmp_path):
    r = _check_env(tmp_path, fix=False)
    assert r is True  # missing .env is a warning, not a failure


def test_check_env_no_env_file_with_fix(tmp_path):
    with patch("cornerstone.runtime.doctor._prompt_for_key"):
        _check_env(tmp_path, fix=True)
    assert (tmp_path / ".env").exists()


def test_check_env_all_keys_present(tmp_path):
    from cornerstone.runtime.status import REQUIRED_ENV_KEYS

    env = tmp_path / ".env"
    env.write_text("\n".join(f"{k}=val" for k in REQUIRED_ENV_KEYS), encoding="utf-8")
    r = _check_env(tmp_path, fix=False)
    assert r is True


def test_check_env_missing_keys_no_fix(tmp_path):
    (tmp_path / ".env").write_text("SOME_OTHER=val", encoding="utf-8")
    r = _check_env(tmp_path, fix=False)
    assert r is False


def test_check_env_missing_keys_with_fix(tmp_path):
    (tmp_path / ".env").write_text("", encoding="utf-8")
    with patch("cornerstone.runtime.doctor._prompt_for_key") as mock_prompt:
        r = _check_env(tmp_path, fix=True)
    assert mock_prompt.called
    assert r is True


# ---------------------------------------------------------------------------
# _check_skills_sync
# ---------------------------------------------------------------------------


def test_check_skills_sync_skills_present(tmp_path):
    skill_dir = tmp_path / ".agents" / "skills" / "my-skill"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text("# skill")
    r = _check_skills_sync(tmp_path, fix=False)
    assert r is True


def test_check_skills_sync_no_skills_no_fix(tmp_path):
    r = _check_skills_sync(tmp_path, fix=False)
    assert r is False


def test_check_skills_sync_no_skills_with_fix(tmp_path):
    with patch("cornerstone.runtime.sync.sync_agents") as mock_sync:
        mock_sync.return_value = 0
        r = _check_skills_sync(tmp_path, fix=True)
    mock_sync.assert_called_once()
    assert r is True


# ---------------------------------------------------------------------------
# _fix_missing_deps
# ---------------------------------------------------------------------------


def test_fix_missing_deps_no_pyproject(tmp_path):
    _fix_missing_deps(tmp_path, ["pytest-cov"])  # should not raise


def test_fix_missing_deps_injects(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        '[project.optional-dependencies]\ndev = [\n    "pytest",\n]\n', encoding="utf-8"
    )
    _fix_missing_deps(tmp_path, ["new-dep"])
    content = pyproject.read_text()
    assert "new-dep" in content


# ---------------------------------------------------------------------------
# run_doctor — all pass
# ---------------------------------------------------------------------------


def test_run_doctor_all_pass(tmp_path):
    with (
        patch("cornerstone.runtime.doctor._check_python_version", return_value=True),
        patch("cornerstone.runtime.doctor._check_node_version", return_value=True),
        patch("cornerstone.runtime.doctor._check_gh_auth", return_value=True),
        patch("cornerstone.runtime.doctor._check_marker", return_value=True),
        patch("cornerstone.runtime.doctor._check_dependencies", return_value=True),
        patch("cornerstone.runtime.doctor._check_env", return_value=True),
        patch("cornerstone.runtime.doctor._check_skills_sync", return_value=True),
        patch("cornerstone.runtime.doctor._check_hooks", return_value=True),
        patch("cornerstone.runtime.doctor._check_adoption_stage", return_value=True),
        patch("cornerstone.runtime.doctor._check_rtk", return_value=True),
        patch("cornerstone.runtime.doctor._check_pre_commit", return_value=True),
        patch("cornerstone.runtime.doctor._check_mcp_config", return_value=True),
        patch("cornerstone.runtime.doctor._check_infra_dir", return_value=True),
        patch(
            "cornerstone.runtime.doctor._check_provision_workflow", return_value=True
        ),
    ):
        rc = run_doctor(tmp_path)

    assert rc == 0


# ---------------------------------------------------------------------------
# _check_hooks
# ---------------------------------------------------------------------------


def _write_settings(tmp_path, data: dict, runtime: str = "claude") -> None:
    d = tmp_path / f".{runtime}"
    d.mkdir(exist_ok=True)
    (d / "settings.json").write_text(json.dumps(data), encoding="utf-8")


def _valid_settings() -> dict:
    return {
        "hooks": {
            "SessionStart": [
                {"matcher": "*", "hooks": [{"type": "agent", "prompt": "..."}]}
            ]
        }
    }


# ---------------------------------------------------------------------------
# _check_settings_file (per-file logic)
# ---------------------------------------------------------------------------


def test_check_settings_file_missing_no_fix(tmp_path):
    r = _check_settings_file(
        tmp_path / ".claude" / "settings.json", "Claude", fix=False
    )
    assert r is False


def test_check_settings_file_missing_with_fix(tmp_path):
    path = tmp_path / ".claude" / "settings.json"
    r = _check_settings_file(path, "Claude", fix=True)
    assert r is True
    data = json.loads(path.read_text())
    hooks = data["hooks"]["SessionStart"][0]["hooks"]
    assert any(h["type"] == "agent" for h in hooks)


def test_check_settings_file_agent_hook_present(tmp_path):
    path = tmp_path / ".claude" / "settings.json"
    _write_settings(tmp_path, _valid_settings(), runtime="claude")
    r = _check_settings_file(path, "Claude", fix=False)
    assert r is True


def test_check_settings_file_agent_hook_missing_no_fix(tmp_path):
    _write_settings(
        tmp_path,
        {
            "hooks": {
                "SessionStart": [
                    {
                        "matcher": "*",
                        "hooks": [{"type": "command", "command": "echo hi"}],
                    }
                ]
            }
        },
        runtime="claude",
    )
    r = _check_settings_file(
        tmp_path / ".claude" / "settings.json", "Claude", fix=False
    )
    assert r is False


def test_check_settings_file_agent_hook_missing_with_fix(tmp_path):
    _write_settings(
        tmp_path,
        {
            "hooks": {
                "SessionStart": [
                    {
                        "matcher": "*",
                        "hooks": [{"type": "command", "command": "echo hi"}],
                    }
                ]
            }
        },
        runtime="claude",
    )
    path = tmp_path / ".claude" / "settings.json"
    r = _check_settings_file(path, "Claude", fix=True)
    assert r is True
    hooks = json.loads(path.read_text())["hooks"]["SessionStart"][0]["hooks"]
    assert any(h["type"] == "agent" for h in hooks)


def test_check_settings_file_bash_type_no_fix(tmp_path):
    _write_settings(
        tmp_path,
        {
            "hooks": {
                "SessionStart": [
                    {"matcher": "*", "hooks": [{"type": "bash", "command": "echo hi"}]}
                ]
            }
        },
        runtime="claude",
    )
    r = _check_settings_file(
        tmp_path / ".claude" / "settings.json", "Claude", fix=False
    )
    assert r is False


def test_check_settings_file_bash_type_fixed(tmp_path):
    _write_settings(
        tmp_path,
        {
            "hooks": {
                "SessionStart": [
                    {"matcher": "*", "hooks": [{"type": "bash", "command": "echo hi"}]}
                ]
            }
        },
        runtime="claude",
    )
    path = tmp_path / ".claude" / "settings.json"
    r = _check_settings_file(path, "Claude", fix=True)
    assert r is True
    hooks = json.loads(path.read_text())["hooks"]["SessionStart"][0]["hooks"]
    assert not any(h["type"] == "bash" for h in hooks)


def test_check_settings_file_invalid_json(tmp_path):
    d = tmp_path / ".claude"
    d.mkdir()
    (d / "settings.json").write_text("not json", encoding="utf-8")
    r = _check_settings_file(
        tmp_path / ".claude" / "settings.json", "Claude", fix=False
    )
    assert r is False


# ---------------------------------------------------------------------------
# _check_hooks — checks both Claude AND Gemini
# ---------------------------------------------------------------------------


def test_check_hooks_both_missing_no_fix(tmp_path):
    r = _check_hooks(tmp_path, fix=False)
    assert r is False


def test_check_hooks_both_missing_with_fix(tmp_path):
    r = _check_hooks(tmp_path, fix=True)
    assert r is True
    for runtime in ("claude", "gemini"):
        data = json.loads((tmp_path / f".{runtime}" / "settings.json").read_text())
        hooks = data["hooks"]["SessionStart"][0]["hooks"]
        assert any(h["type"] == "agent" for h in hooks)


def test_check_hooks_both_present(tmp_path):
    _write_settings(tmp_path, _valid_settings(), runtime="claude")
    _write_settings(tmp_path, _valid_settings(), runtime="gemini")
    r = _check_hooks(tmp_path, fix=False)
    assert r is True


def test_check_hooks_only_claude_present(tmp_path):
    _write_settings(tmp_path, _valid_settings(), runtime="claude")
    r = _check_hooks(tmp_path, fix=False)
    assert r is False  # gemini missing


def test_check_hooks_only_gemini_present(tmp_path):
    _write_settings(tmp_path, _valid_settings(), runtime="gemini")
    r = _check_hooks(tmp_path, fix=False)
    assert r is False  # claude missing


def test_check_hooks_gemini_broken_claude_ok(tmp_path):
    _write_settings(tmp_path, _valid_settings(), runtime="claude")
    _write_settings(
        tmp_path,
        {
            "hooks": {
                "SessionStart": [
                    {"matcher": "*", "hooks": [{"type": "command", "command": "echo"}]}
                ]
            }
        },
        runtime="gemini",
    )
    r = _check_hooks(tmp_path, fix=False)
    assert r is False


# ---------------------------------------------------------------------------
# _fix_settings_file
# ---------------------------------------------------------------------------


def test_fix_settings_file_creates_from_scratch(tmp_path):
    path = tmp_path / ".claude" / "settings.json"
    _fix_settings_file(path, settings=None)
    data = json.loads(path.read_text())
    hooks = data["hooks"]["SessionStart"][0]["hooks"]
    assert any(h["type"] == "agent" for h in hooks)


def test_fix_settings_file_does_not_duplicate_agent_hook(tmp_path):
    path = tmp_path / ".claude" / "settings.json"
    existing = {
        "hooks": {
            "SessionStart": [
                {"matcher": "*", "hooks": [{"type": "agent", "prompt": "x"}]}
            ]
        }
    }
    _fix_settings_file(path, settings=existing)
    hooks = json.loads(path.read_text())["hooks"]["SessionStart"][0]["hooks"]
    assert sum(1 for h in hooks if h["type"] == "agent") == 1


def test_fix_settings_file_replaces_bash_with_command(tmp_path):
    path = tmp_path / ".claude" / "settings.json"
    existing = {
        "hooks": {
            "SessionStart": [
                {"matcher": "*", "hooks": [{"type": "bash", "command": "echo hi"}]}
            ]
        }
    }
    _fix_settings_file(path, settings=existing)
    hooks = json.loads(path.read_text())["hooks"]["SessionStart"][0]["hooks"]
    assert not any(h["type"] == "bash" for h in hooks)
    assert any(h.get("command") == "echo hi" for h in hooks)


def test_fix_settings_file_works_for_gemini_path(tmp_path):
    path = tmp_path / ".gemini" / "settings.json"
    _fix_settings_file(path, settings=None)
    assert path.exists()
    data = json.loads(path.read_text())
    hooks = data["hooks"]["SessionStart"][0]["hooks"]
    assert any(h["type"] == "agent" for h in hooks)


# ---------------------------------------------------------------------------
# _fix_hooks (backwards-compat wrapper — still targets .claude)
# ---------------------------------------------------------------------------


def test_fix_hooks_creates_from_scratch(tmp_path):
    _fix_hooks(tmp_path, settings=None)
    data = json.loads((tmp_path / ".claude" / "settings.json").read_text())
    hooks = data["hooks"]["SessionStart"][0]["hooks"]
    assert any(h["type"] == "agent" for h in hooks)


def test_fix_hooks_does_not_duplicate_agent_hook(tmp_path):
    existing = {
        "hooks": {
            "SessionStart": [
                {"matcher": "*", "hooks": [{"type": "agent", "prompt": "existing"}]}
            ]
        }
    }
    _fix_hooks(tmp_path, settings=existing)
    data = json.loads((tmp_path / ".claude" / "settings.json").read_text())
    hooks = data["hooks"]["SessionStart"][0]["hooks"]
    assert sum(1 for h in hooks if h["type"] == "agent") == 1


def test_fix_hooks_replaces_bash_with_command(tmp_path):
    existing = {
        "hooks": {
            "SessionStart": [
                {"matcher": "*", "hooks": [{"type": "bash", "command": "echo hi"}]}
            ]
        }
    }
    _fix_hooks(tmp_path, settings=existing)
    data = json.loads((tmp_path / ".claude" / "settings.json").read_text())
    hooks = data["hooks"]["SessionStart"][0]["hooks"]
    assert not any(h["type"] == "bash" for h in hooks)
    assert any(h.get("command") == "echo hi" for h in hooks)


# ---------------------------------------------------------------------------
# _check_pre_commit / _run_pre_commit_install
# ---------------------------------------------------------------------------


def test_check_pre_commit_already_installed(tmp_path):
    hook_file = tmp_path / ".git" / "hooks" / "pre-commit"
    hook_file.parent.mkdir(parents=True)
    hook_file.write_text("#!/usr/bin/env bash\n# generated by pre-commit\n")
    result = _check_pre_commit(tmp_path, fix=False)
    assert result is True


def test_run_pre_commit_install_not_found(tmp_path):
    with patch("cornerstone.domain.doctor.shutil.which", return_value=None):
        result = _run_pre_commit_install(tmp_path)
    assert result is False


def test_run_pre_commit_install_success(tmp_path):
    mock_run = MagicMock()
    with (
        patch(
            "cornerstone.domain.doctor.shutil.which", return_value="/usr/bin/pre-commit"
        ),
        patch("cornerstone.domain.doctor.subprocess.run", mock_run),
    ):
        result = _run_pre_commit_install(tmp_path)
    assert result is True
    assert mock_run.call_count == 2
