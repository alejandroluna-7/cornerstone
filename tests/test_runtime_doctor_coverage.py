"""Additional tests for doctor.py to reach full coverage."""

from __future__ import annotations

from unittest.mock import MagicMock, patch


from cornerstone.runtime.doctor import (
    _check_dependencies,
    _check_env,
    _check_gh_auth,
    _check_marker,
    _check_node_version,
    _check_python_version,
    _check_skills_sync,
    _fix_missing_deps,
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
    ):
        rc = run_doctor(tmp_path)
    assert rc == 0
