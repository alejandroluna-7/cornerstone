"""Tests for cornerstone.runtime.rtk (ADR-0058)."""

from unittest.mock import patch


# ---------------------------------------------------------------------------
# install_rtk
# ---------------------------------------------------------------------------


def test_install_rtk_binary_method_returns_1():
    from cornerstone.runtime.rtk import install_rtk

    rc = install_rtk(method="binary")
    assert rc == 1


def test_install_rtk_unknown_method_returns_1():
    from cornerstone.runtime.rtk import install_rtk

    rc = install_rtk(method="unknown")
    assert rc == 1


def test_install_rtk_local_missing_source_returns_1():
    from cornerstone.runtime.rtk import install_rtk

    rc = install_rtk(method="local", source="")
    assert rc == 1


def test_install_rtk_local_nonexistent_source_returns_1(tmp_path):
    from cornerstone.runtime.rtk import install_rtk

    rc = install_rtk(method="local", source=str(tmp_path / "nonexistent"))
    assert rc == 1


def test_install_rtk_local_success(tmp_path):
    from cornerstone.runtime.rtk import install_rtk

    src = tmp_path / "rtk_binary"
    src.write_bytes(b"fake binary")
    dest = tmp_path / "bin" / "rtk"

    with (
        patch(
            "cornerstone.runtime.rtk._probe_installed_version", return_value="rtk 1.0.0"
        ),
        patch("cornerstone.runtime.rtk.Path.cwd", return_value=tmp_path),
    ):
        rc = install_rtk(method="local", source=str(src), dest=dest)

    assert rc == 0
    assert dest.exists()


def test_install_rtk_cargo_missing_cargo_returns_1():
    from cornerstone.runtime.rtk import install_rtk

    with patch("shutil.which", return_value=None):
        rc = install_rtk(method="cargo")
    assert rc == 1


# ---------------------------------------------------------------------------
# init_rtk
# ---------------------------------------------------------------------------


def test_init_rtk_project_scope_writes_script(tmp_path):
    from cornerstone.runtime.rtk import init_rtk

    with patch("cornerstone.runtime.rtk.Path.cwd", return_value=tmp_path):
        with patch("shutil.which", return_value="/usr/local/bin/rtk"):
            rc = init_rtk(scope="project", dry_run=False)

    assert rc == 0
    assert (tmp_path / "activate_rtk.sh").exists()


def test_init_rtk_project_dry_run_prints_without_writing(tmp_path, capsys):
    from cornerstone.runtime.rtk import init_rtk

    with patch("cornerstone.runtime.rtk.Path.cwd", return_value=tmp_path):
        rc = init_rtk(scope="project", dry_run=True)

    assert rc == 0
    assert not (tmp_path / "activate_rtk.sh").exists()
    captured = capsys.readouterr()
    assert "[dry-run]" in captured.out


def test_init_rtk_global_no_shell_detected(tmp_path):
    from cornerstone.runtime.rtk import init_rtk

    with patch("cornerstone.runtime.rtk._detect_shell_rc", return_value=None):
        rc = init_rtk(scope="global", shell="unknown_shell_xyz")

    assert rc == 1


# ---------------------------------------------------------------------------
# status_rtk
# ---------------------------------------------------------------------------


def test_status_rtk_returns_0_when_not_configured(tmp_path):
    from cornerstone.runtime.rtk import status_rtk

    rc = status_rtk(base_dir=str(tmp_path))
    assert rc == 0


def test_status_rtk_json_output(tmp_path, capsys):
    import json
    from cornerstone.runtime.rtk import status_rtk

    status_rtk(json_output=True, base_dir=str(tmp_path))
    out = capsys.readouterr().out
    data = json.loads(out)
    assert "installed" in data
    assert "enabled" in data


# ---------------------------------------------------------------------------
# _check_rtk_health
# ---------------------------------------------------------------------------


def test_check_rtk_health_passes_when_disabled(tmp_path):
    from cornerstone.runtime.rtk import _check_rtk_health

    assert _check_rtk_health(tmp_path) is True


def test_check_rtk_health_fails_when_binary_missing(tmp_path):
    from cornerstone.runtime.rtk import _check_rtk_health, _update_rtk_in_marker

    (tmp_path / ".cornerstone").write_text('{"rtk":{}}')
    _update_rtk_in_marker(
        tmp_path, {"enabled": True, "install_dest": str(tmp_path / "rtk")}
    )

    with patch("shutil.which", return_value=None):
        result = _check_rtk_health(tmp_path)

    assert result is False
