from unittest.mock import patch
from cornerstone.runtime.doctor import (
    _check_node_version,
    _check_gh_auth,
    _check_rtk,
    _check_mcp_config,
    _check_infra_dir,
    _check_settings_file,
    _fix_missing_deps,
    run_doctor,
)


def test_check_node_version_not_found():
    with patch("shutil.which", return_value=None):
        assert _check_node_version() is False


def test_check_gh_auth_not_found():
    with patch("shutil.which", return_value=None):
        assert _check_gh_auth() is False


def test_check_rtk_not_enabled_fix(tmp_path):
    marker = tmp_path / ".cornerstone"
    marker.write_text("{}", encoding="utf-8")
    # Patch the source module since it's imported inside the function
    with (
        patch("cornerstone.runtime.rtk.init_rtk") as mock_init,
        patch("cornerstone.runtime.rtk._read_rtk_marker") as mock_read,
        patch("cornerstone.runtime.rtk._check_rtk_health", return_value=True),
    ):
        mock_read.side_effect = [{"enabled": False}, {"enabled": True}]
        assert _check_rtk(tmp_path, fix=True) is True
        mock_init.assert_called_once_with(scope="project", yes=True)


def test_check_rtk_fix_success(tmp_path):
    marker = tmp_path / ".cornerstone"
    marker.write_text('{"rtk": {"enabled": true}}', encoding="utf-8")
    with (
        patch("cornerstone.runtime.rtk._check_rtk_health", return_value=False),
        patch("cornerstone.runtime.rtk.install_rtk", return_value=0),
    ):
        assert _check_rtk(tmp_path, fix=True) is True


def test_check_rtk_fix_fail(tmp_path):
    marker = tmp_path / ".cornerstone"
    marker.write_text('{"rtk": {"enabled": true}}', encoding="utf-8")
    with (
        patch("cornerstone.runtime.rtk._check_rtk_health", return_value=False),
        patch("cornerstone.runtime.rtk.install_rtk", return_value=1),
    ):
        assert _check_rtk(tmp_path, fix=True) is False


def test_check_mcp_config_success(tmp_path):
    mcp_json = tmp_path / ".mcp.json"
    mcp_json.write_text("{}", encoding="utf-8")
    assert _check_mcp_config(tmp_path, fix=False) is True


def test_check_mcp_config_invalid_json(tmp_path):
    mcp_json = tmp_path / ".mcp.json"
    mcp_json.write_text("invalid", encoding="utf-8")
    assert _check_mcp_config(tmp_path, fix=False) is False


def test_check_infra_dir_not_service(tmp_path):
    # No marker
    assert _check_infra_dir(tmp_path, fix=False) is True


def test_check_infra_dir_service_missing_no_fix(tmp_path):
    marker = tmp_path / ".cornerstone"
    marker.write_text('{"archetype": "api"}', encoding="utf-8")
    assert _check_infra_dir(tmp_path, fix=False) is False


def test_check_infra_dir_service_missing_fix(tmp_path):
    marker = tmp_path / ".cornerstone"
    marker.write_text('{"archetype": "api"}', encoding="utf-8")
    assert _check_infra_dir(tmp_path, fix=True) is True
    assert (tmp_path / "infra").is_dir()


def test_check_infra_dir_service_exists(tmp_path):
    marker = tmp_path / ".cornerstone"
    marker.write_text('{"archetype": "api"}', encoding="utf-8")
    (tmp_path / "infra").mkdir()
    assert _check_infra_dir(tmp_path, fix=False) is True


def test_check_infra_dir_read_error(tmp_path):
    marker = tmp_path / ".cornerstone"
    marker.touch()
    with patch("pathlib.Path.read_text", side_effect=OSError):
        # Should catch OSError and proceed as is_service=False
        assert _check_infra_dir(tmp_path, fix=False) is True


def test_check_settings_file_invalid_json(tmp_path):
    settings = tmp_path / "settings.json"
    settings.write_text("invalid", encoding="utf-8")
    assert _check_settings_file(settings, "Label", fix=False) is False


def test_fix_missing_deps_no_file(tmp_path):
    _fix_missing_deps(tmp_path, ["dep"])
    assert not (tmp_path / "pyproject.toml").exists()


def test_fix_missing_deps_success(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        '[project.optional-dependencies]\ndev = [\n    "pytest",\n]\n', encoding="utf-8"
    )
    _fix_missing_deps(tmp_path, ["ruff"])
    content = pyproject.read_text()
    assert '"ruff"' in content


def test_run_doctor_all_fail(tmp_path):
    with (
        patch("cornerstone.runtime.doctor._check_python_version", return_value=False),
        patch("cornerstone.runtime.doctor._check_node_version", return_value=False),
        patch("cornerstone.runtime.doctor._check_gh_auth", return_value=False),
        patch("cornerstone.runtime.doctor._check_marker", return_value=False),
        patch("cornerstone.runtime.doctor._check_dependencies", return_value=False),
        patch("cornerstone.runtime.doctor._check_env", return_value=False),
        patch("cornerstone.runtime.doctor._check_skills_sync", return_value=False),
        patch("cornerstone.runtime.doctor._check_hooks", return_value=False),
        patch("cornerstone.runtime.doctor._check_adoption_stage", return_value=False),
        patch("cornerstone.runtime.doctor._check_rtk", return_value=False),
        patch("cornerstone.runtime.doctor._check_mcp_config", return_value=False),
        patch("cornerstone.runtime.doctor._check_infra_dir", return_value=False),
    ):
        assert run_doctor(tmp_path, fix=False) == 1
