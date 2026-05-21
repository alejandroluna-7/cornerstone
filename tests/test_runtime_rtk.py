"""Tests for cornerstone.runtime.rtk (ADR-0058, ADR-0108)."""

import json
import platform
import subprocess
import tarfile
from pathlib import Path
from unittest.mock import MagicMock, patch


def _make_rtk_tarball(tmp_path: Path) -> Path:
    binary = tmp_path / "rtk"
    binary.write_bytes(b"#!/bin/sh\necho rtk 0.4.2")
    archive = tmp_path / "rtk.tar.gz"
    with tarfile.open(archive, "w:gz") as tf:
        tf.add(binary, arcname="rtk")
    return archive


# ---------------------------------------------------------------------------
# _detect_platform (ADR-0108)
# ---------------------------------------------------------------------------


def test_detect_platform_linux_x64():
    from cornerstone.runtime.rtk import _detect_platform

    with (
        patch("platform.system", return_value="Linux"),
        patch("platform.machine", return_value="x86_64"),
    ):
        assert _detect_platform() == "linux-x64"


def test_detect_platform_macos_arm64():
    from cornerstone.runtime.rtk import _detect_platform

    with (
        patch("platform.system", return_value="Darwin"),
        patch("platform.machine", return_value="arm64"),
    ):
        assert _detect_platform() == "macos-arm64"


def test_detect_platform_unsupported_returns_none():
    from cornerstone.runtime.rtk import _detect_platform

    with (
        patch("platform.system", return_value="FreeBSD"),
        patch("platform.machine", return_value="x86_64"),
    ):
        assert _detect_platform() is None


# ---------------------------------------------------------------------------
# _fetch_latest_version (ADR-0108)
# ---------------------------------------------------------------------------


def test_fetch_latest_version_success():
    from cornerstone.runtime.rtk import _fetch_latest_version

    fake_response = MagicMock()
    fake_response.read.return_value = b'{"tag_name": "v0.4.2"}'
    fake_response.__enter__ = lambda s: s
    fake_response.__exit__ = MagicMock(return_value=False)

    with patch("urllib.request.urlopen", return_value=fake_response):
        assert _fetch_latest_version() == "0.4.2"


def test_fetch_latest_version_network_error():
    import urllib.error

    from cornerstone.runtime.rtk import _fetch_latest_version

    with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("timeout")):
        assert _fetch_latest_version() is None


def test_fetch_latest_version_bad_json():
    from cornerstone.runtime.rtk import _fetch_latest_version

    fake_response = MagicMock()
    fake_response.read.return_value = b"not-json"
    fake_response.__enter__ = lambda s: s
    fake_response.__exit__ = MagicMock(return_value=False)

    with patch("urllib.request.urlopen", return_value=fake_response):
        assert _fetch_latest_version() is None


# ---------------------------------------------------------------------------
# _install_via_binary (ADR-0108)
# ---------------------------------------------------------------------------


def test_install_via_binary_success(tmp_path):
    import shutil as _shutil

    from cornerstone.runtime.rtk import _install_via_binary

    archive = _make_rtk_tarball(tmp_path)
    dest = tmp_path / "bin" / "rtk"
    dest.parent.mkdir()

    def fake_urlretrieve(url, dest_path):
        _shutil.copy2(str(archive), dest_path)

    with (
        patch("platform.system", return_value="Linux"),
        patch("platform.machine", return_value="x86_64"),
        patch("cornerstone.runtime.rtk._fetch_latest_version", return_value="0.4.2"),
        patch("urllib.request.urlretrieve", side_effect=fake_urlretrieve),
        patch(
            "cornerstone.runtime.rtk._probe_installed_version", return_value="rtk 0.4.2"
        ),
        patch("cornerstone.runtime.rtk.Path.cwd", return_value=tmp_path),
    ):
        rc = _install_via_binary("latest", dest)

    assert rc == 0
    assert dest.exists()


def test_install_via_binary_unsupported_platform(tmp_path):
    from cornerstone.runtime.rtk import _install_via_binary

    dest = tmp_path / "rtk"
    with (
        patch("platform.system", return_value="FreeBSD"),
        patch("platform.machine", return_value="x86_64"),
    ):
        assert _install_via_binary("latest", dest) == 1


def test_install_via_binary_version_fetch_fails(tmp_path):
    from cornerstone.runtime.rtk import _install_via_binary

    dest = tmp_path / "rtk"
    with (
        patch("platform.system", return_value="Linux"),
        patch("platform.machine", return_value="x86_64"),
        patch("cornerstone.runtime.rtk._fetch_latest_version", return_value=None),
    ):
        assert _install_via_binary("latest", dest) == 1


def test_install_via_binary_download_fails(tmp_path):
    import urllib.error

    from cornerstone.runtime.rtk import _install_via_binary

    dest = tmp_path / "rtk"
    with (
        patch("platform.system", return_value="Linux"),
        patch("platform.machine", return_value="x86_64"),
        patch("cornerstone.runtime.rtk._fetch_latest_version", return_value="0.4.2"),
        patch(
            "urllib.request.urlretrieve",
            side_effect=urllib.error.URLError("connection refused"),
        ),
    ):
        assert _install_via_binary("latest", dest) == 1


def test_install_via_binary_sha256_mismatch(tmp_path):
    import shutil as _shutil

    from cornerstone.runtime.rtk import _install_via_binary

    archive = _make_rtk_tarball(tmp_path)
    dest = tmp_path / "bin" / "rtk"
    dest.parent.mkdir()

    def fake_urlretrieve(url, dest_path):
        _shutil.copy2(str(archive), dest_path)

    with (
        patch("platform.system", return_value="Linux"),
        patch("platform.machine", return_value="x86_64"),
        patch("cornerstone.runtime.rtk._fetch_latest_version", return_value="0.4.2"),
        patch("urllib.request.urlretrieve", side_effect=fake_urlretrieve),
    ):
        rc = _install_via_binary("latest", dest, verify_sha256="deadbeef" * 8)

    assert rc == 1


def test_install_via_binary_sha256_match(tmp_path):
    import hashlib
    import shutil as _shutil

    from cornerstone.runtime.rtk import _install_via_binary

    archive = _make_rtk_tarball(tmp_path)
    correct_hash = hashlib.sha256(archive.read_bytes()).hexdigest()
    dest = tmp_path / "bin" / "rtk"
    dest.parent.mkdir()

    def fake_urlretrieve(url, dest_path):
        _shutil.copy2(str(archive), dest_path)

    with (
        patch("platform.system", return_value="Linux"),
        patch("platform.machine", return_value="x86_64"),
        patch("cornerstone.runtime.rtk._fetch_latest_version", return_value="0.4.2"),
        patch("urllib.request.urlretrieve", side_effect=fake_urlretrieve),
        patch(
            "cornerstone.runtime.rtk._probe_installed_version", return_value="rtk 0.4.2"
        ),
        patch("cornerstone.runtime.rtk.Path.cwd", return_value=tmp_path),
    ):
        rc = _install_via_binary("latest", dest, verify_sha256=correct_hash)

    assert rc == 0


# ---------------------------------------------------------------------------
# install_rtk — binary method now succeeds (default, ADR-0108)
# ---------------------------------------------------------------------------


def test_install_rtk_binary_method_succeeds(tmp_path):
    import shutil as _shutil

    from cornerstone.runtime.rtk import install_rtk

    archive = _make_rtk_tarball(tmp_path)
    dest = tmp_path / "bin" / "rtk"
    dest.parent.mkdir()

    def fake_urlretrieve(url, dest_path):
        _shutil.copy2(str(archive), dest_path)

    with (
        patch("platform.system", return_value="Linux"),
        patch("platform.machine", return_value="x86_64"),
        patch("cornerstone.runtime.rtk._fetch_latest_version", return_value="0.4.2"),
        patch("urllib.request.urlretrieve", side_effect=fake_urlretrieve),
        patch(
            "cornerstone.runtime.rtk._probe_installed_version", return_value="rtk 0.4.2"
        ),
        patch("cornerstone.runtime.rtk.Path.cwd", return_value=tmp_path),
    ):
        rc = install_rtk(method="binary", dest=dest)

    assert rc == 0


# ---------------------------------------------------------------------------
# install_rtk
# ---------------------------------------------------------------------------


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


def test_status_rtk_returns_1_when_not_configured(tmp_path):
    from cornerstone.runtime.rtk import status_rtk

    rc = status_rtk(base_dir=str(tmp_path))
    assert rc == 1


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


def test_check_rtk_health_fails_when_disabled(tmp_path):
    from cornerstone.runtime.rtk import _check_rtk_health

    assert _check_rtk_health(tmp_path) is False


def test_check_rtk_health_fails_when_binary_missing(tmp_path):
    from cornerstone.runtime.rtk import _check_rtk_health, _update_rtk_in_marker

    (tmp_path / ".cornerstone").write_text('{"rtk":{}}')
    _update_rtk_in_marker(
        tmp_path, {"enabled": True, "install_dest": str(tmp_path / "rtk")}
    )

    with patch("shutil.which", return_value=None):
        result = _check_rtk_health(tmp_path)

    assert result is False


# ---------------------------------------------------------------------------
# _read_cornerstone_marker — corrupt JSON
# ---------------------------------------------------------------------------


def test_read_cornerstone_marker_corrupt_json(tmp_path):
    from cornerstone.runtime.rtk import _read_cornerstone_marker

    (tmp_path / ".cornerstone").write_text("not-valid-json!!!", encoding="utf-8")
    assert _read_cornerstone_marker(tmp_path) == {}


# ---------------------------------------------------------------------------
# _probe_installed_version — edge cases
# ---------------------------------------------------------------------------


def test_probe_installed_version_no_binary(tmp_path):
    from cornerstone.runtime.rtk import _probe_installed_version

    with patch("shutil.which", return_value=None):
        assert _probe_installed_version(tmp_path / "nonexistent_rtk") is None


def test_probe_installed_version_timeout(tmp_path):
    from cornerstone.runtime.rtk import _probe_installed_version

    dest = tmp_path / "rtk"
    dest.write_bytes(b"fake binary")
    with patch(
        "cornerstone.runtime.rtk.subprocess.run",
        side_effect=subprocess.TimeoutExpired("rtk", 10),
    ):
        assert _probe_installed_version(dest) is None


def test_probe_installed_version_file_not_found(tmp_path):
    from cornerstone.runtime.rtk import _probe_installed_version

    dest = tmp_path / "rtk"
    dest.write_bytes(b"fake binary")
    with patch("cornerstone.runtime.rtk.subprocess.run", side_effect=FileNotFoundError):
        assert _probe_installed_version(dest) is None


# ---------------------------------------------------------------------------
# _install_via_cargo — success, failure, FileNotFoundError
# ---------------------------------------------------------------------------


def test_install_via_cargo_success(tmp_path):
    from cornerstone.runtime.rtk import _install_via_cargo

    dest = tmp_path / "rtk"
    dest.parent.mkdir(parents=True, exist_ok=True)

    with (
        patch("shutil.which", return_value="/usr/bin/cargo"),
        patch(
            "cornerstone.runtime.rtk.subprocess.run",
            return_value=MagicMock(returncode=0),
        ),
        patch("cornerstone.runtime.rtk._finalize_install", return_value=0),
    ):
        rc = _install_via_cargo("latest", dest)

    assert rc == 0


def test_install_via_cargo_specific_version(tmp_path):
    from cornerstone.runtime.rtk import _install_via_cargo

    dest = tmp_path / "rtk"
    with (
        patch("shutil.which", return_value="/usr/bin/cargo"),
        patch(
            "cornerstone.runtime.rtk.subprocess.run",
            return_value=MagicMock(returncode=0),
        ),
        patch("cornerstone.runtime.rtk._finalize_install", return_value=0),
    ):
        rc = _install_via_cargo("1.2.3", dest)

    assert rc == 0


def test_install_via_cargo_build_fails(tmp_path):
    from cornerstone.runtime.rtk import _install_via_cargo

    dest = tmp_path / "rtk"
    with (
        patch("shutil.which", return_value="/usr/bin/cargo"),
        patch(
            "cornerstone.runtime.rtk.subprocess.run",
            return_value=MagicMock(returncode=1),
        ),
    ):
        rc = _install_via_cargo("latest", dest)

    assert rc == 1


def test_install_via_cargo_file_not_found(tmp_path):
    from cornerstone.runtime.rtk import _install_via_cargo

    dest = tmp_path / "rtk"
    with (
        patch("shutil.which", return_value="/usr/bin/cargo"),
        patch("cornerstone.runtime.rtk.subprocess.run", side_effect=FileNotFoundError),
    ):
        rc = _install_via_cargo("latest", dest)

    assert rc == 1


def test_install_via_cargo_copies_binary_from_cargo_home(tmp_path):
    from cornerstone.runtime.rtk import _install_via_cargo

    fake_home = tmp_path / "home"
    cargo_bin_dir = fake_home / ".cargo" / "bin"
    cargo_bin_dir.mkdir(parents=True)
    (cargo_bin_dir / "rtk").write_bytes(b"fake rtk")

    dest = tmp_path / "bin" / "rtk"
    dest.parent.mkdir(parents=True)

    with (
        patch("shutil.which", return_value="/usr/bin/cargo"),
        patch(
            "cornerstone.runtime.rtk.subprocess.run",
            return_value=MagicMock(returncode=0),
        ),
        patch("cornerstone.runtime.rtk.Path.home", return_value=fake_home),
        patch("cornerstone.runtime.rtk._finalize_install", return_value=0),
    ):
        rc = _install_via_cargo("latest", dest)

    assert rc == 0
    assert dest.exists()


# ---------------------------------------------------------------------------
# _finalize_install — probe returns None, no marker file
# ---------------------------------------------------------------------------


def test_finalize_install_probe_returns_none(tmp_path):
    from cornerstone.runtime.rtk import _finalize_install

    dest = tmp_path / "rtk"
    dest.write_bytes(b"fake")

    with (
        patch("cornerstone.runtime.rtk._probe_installed_version", return_value=None),
        patch("cornerstone.runtime.rtk.Path.cwd", return_value=tmp_path),
    ):
        rc = _finalize_install(dest, "latest", "local")

    assert rc == 0


def test_finalize_install_updates_marker(tmp_path):
    from cornerstone.runtime.rtk import _finalize_install

    (tmp_path / ".cornerstone").write_text("{}", encoding="utf-8")
    dest = tmp_path / "rtk"

    with (
        patch(
            "cornerstone.runtime.rtk._probe_installed_version", return_value="rtk 1.0.0"
        ),
        patch("cornerstone.runtime.rtk.Path.cwd", return_value=tmp_path),
    ):
        rc = _finalize_install(dest, "1.0.0", "cargo")

    assert rc == 0
    data = json.loads((tmp_path / ".cornerstone").read_text())
    assert data["rtk"]["install_method"] == "cargo"


# ---------------------------------------------------------------------------
# _init_project — marker update when .cornerstone exists
# ---------------------------------------------------------------------------


def test_init_project_updates_marker(tmp_path):
    from cornerstone.runtime.rtk import _init_project

    (tmp_path / ".cornerstone").write_text("{}", encoding="utf-8")

    with patch("shutil.which", return_value="/usr/local/bin/rtk"):
        rc = _init_project(dry_run=False, root=tmp_path)

    assert rc == 0
    data = json.loads((tmp_path / ".cornerstone").read_text())
    assert data["rtk"]["enabled"] is True
    assert data["rtk"]["scope"] == "project"


# ---------------------------------------------------------------------------
# _detect_shell_rc
# ---------------------------------------------------------------------------


def test_detect_shell_rc_bash():
    from cornerstone.runtime.rtk import _detect_shell_rc

    result = _detect_shell_rc("bash")
    assert result is not None and result.name == ".bashrc"


def test_detect_shell_rc_zsh():
    from cornerstone.runtime.rtk import _detect_shell_rc

    result = _detect_shell_rc("zsh")
    assert result is not None and result.name == ".zshrc"


def test_detect_shell_rc_fish():
    from cornerstone.runtime.rtk import _detect_shell_rc

    result = _detect_shell_rc("fish")
    assert result is not None and result.name == "config.fish"


def test_detect_shell_rc_powershell():
    from cornerstone.runtime.rtk import _detect_shell_rc

    result = _detect_shell_rc("powershell")
    assert result is not None


def test_detect_shell_rc_env_bash(monkeypatch):
    from cornerstone.runtime.rtk import _detect_shell_rc

    monkeypatch.setenv("SHELL", "/bin/bash")
    result = _detect_shell_rc("")
    assert result is not None and result.name == ".bashrc"


def test_detect_shell_rc_env_zsh(monkeypatch):
    from cornerstone.runtime.rtk import _detect_shell_rc

    monkeypatch.setenv("SHELL", "/bin/zsh")
    result = _detect_shell_rc("")
    assert result is not None and result.name == ".zshrc"


def test_detect_shell_rc_unknown_returns_none(monkeypatch):
    from cornerstone.runtime.rtk import _detect_shell_rc

    monkeypatch.setenv("SHELL", "/bin/tcsh")
    if platform.system() != "Windows":
        result = _detect_shell_rc("unknown_shell_xyz")
        assert result is None


# ---------------------------------------------------------------------------
# _init_global
# ---------------------------------------------------------------------------


def test_init_global_dry_run(tmp_path, capsys):
    from cornerstone.runtime.rtk import _init_global

    rc_file = tmp_path / ".zshrc"
    rc_file.write_text("# existing content\n")

    with patch("cornerstone.runtime.rtk._detect_shell_rc", return_value=rc_file):
        rc = _init_global(dry_run=True, shell="zsh", yes=False, root=tmp_path)

    assert rc == 0
    assert "[dry-run]" in capsys.readouterr().out
    assert "# rtk-cornerstone-managed" not in rc_file.read_text()


def test_init_global_idempotent_sentinel_exists(tmp_path):
    from cornerstone.runtime.rtk import _RTK_SENTINEL, _init_global

    rc_file = tmp_path / ".zshrc"
    rc_file.write_text(f"# existing\n{_RTK_SENTINEL}\nalias git='rtk run -- git'\n")

    with patch("cornerstone.runtime.rtk._detect_shell_rc", return_value=rc_file):
        rc = _init_global(dry_run=False, shell="zsh", yes=False, root=tmp_path)

    assert rc == 0
    assert rc_file.read_text().count(_RTK_SENTINEL) == 1


def test_init_global_idempotent_updates_marker(tmp_path):
    from cornerstone.runtime.rtk import _RTK_SENTINEL, _init_global

    rc_file = tmp_path / ".bashrc"
    rc_file.write_text(f"# existing\n{_RTK_SENTINEL}\naliases here\n")
    (tmp_path / ".cornerstone").write_text("{}", encoding="utf-8")

    with patch("cornerstone.runtime.rtk._detect_shell_rc", return_value=rc_file):
        rc = _init_global(dry_run=False, shell="bash", yes=False, root=tmp_path)

    assert rc == 0
    data = json.loads((tmp_path / ".cornerstone").read_text())
    assert data["rtk"]["scope"] == "global"


def test_init_global_user_says_no(tmp_path, capsys):
    from cornerstone.runtime.rtk import _RTK_SENTINEL, _init_global

    rc_file = tmp_path / ".zshrc"
    rc_file.write_text("# existing content\n")

    with (
        patch("cornerstone.runtime.rtk._detect_shell_rc", return_value=rc_file),
        patch("builtins.input", return_value="n"),
    ):
        rc = _init_global(dry_run=False, shell="zsh", yes=False, root=tmp_path)

    assert rc == 0
    assert _RTK_SENTINEL not in rc_file.read_text()


def test_init_global_yes_appends_stanza(tmp_path):
    from cornerstone.runtime.rtk import _RTK_SENTINEL, _init_global

    rc_file = tmp_path / ".bashrc"
    rc_file.write_text("# existing content\n")

    with patch("cornerstone.runtime.rtk._detect_shell_rc", return_value=rc_file):
        rc = _init_global(dry_run=False, shell="bash", yes=True, root=tmp_path)

    assert rc == 0
    assert _RTK_SENTINEL in rc_file.read_text()


def test_init_global_updates_marker(tmp_path):
    from cornerstone.runtime.rtk import _init_global

    rc_file = tmp_path / ".bashrc"
    rc_file.write_text("# existing\n")
    (tmp_path / ".cornerstone").write_text("{}", encoding="utf-8")

    with patch("cornerstone.runtime.rtk._detect_shell_rc", return_value=rc_file):
        _init_global(dry_run=False, shell="bash", yes=True, root=tmp_path)

    data = json.loads((tmp_path / ".cornerstone").read_text())
    assert data["rtk"]["scope"] == "global"


# ---------------------------------------------------------------------------
# _probe_global_aliases_active
# ---------------------------------------------------------------------------


def test_probe_global_aliases_active_true():
    from cornerstone.runtime.rtk import _probe_global_aliases_active

    with patch(
        "cornerstone.runtime.rtk.subprocess.run",
        return_value=MagicMock(stdout="yes", returncode=0),
    ):
        assert _probe_global_aliases_active() is True


def test_probe_global_aliases_active_false():
    from cornerstone.runtime.rtk import _probe_global_aliases_active

    with patch(
        "cornerstone.runtime.rtk.subprocess.run",
        return_value=MagicMock(stdout="no", returncode=0),
    ):
        assert _probe_global_aliases_active() is False


def test_probe_global_aliases_active_exception():
    from cornerstone.runtime.rtk import _probe_global_aliases_active

    with patch("cornerstone.runtime.rtk.subprocess.run", side_effect=OSError):
        assert _probe_global_aliases_active() is False


# ---------------------------------------------------------------------------
# _print_rtk_status_human
# ---------------------------------------------------------------------------


def test_print_rtk_status_human_not_enabled(capsys):
    from pathlib import Path
    from cornerstone.runtime.rtk import _print_rtk_status_human

    _print_rtk_status_human({"enabled": False, "install_dest": Path("/bin/rtk")})
    assert "not configured" in capsys.readouterr().out


def test_print_rtk_status_human_ok(capsys):
    from pathlib import Path
    from cornerstone.runtime.rtk import _print_rtk_status_human

    _print_rtk_status_human(
        {
            "enabled": True,
            "installed": True,
            "version_match": True,
            "version": "rtk 1.0.0",
            "pinned_version": "rtk 1.0.0",
            "install_dest": Path("/bin/rtk"),
            "scope": "project",
        }
    )
    assert "✓" in capsys.readouterr().out


def test_print_rtk_status_human_not_installed(capsys):
    from pathlib import Path
    from cornerstone.runtime.rtk import _print_rtk_status_human

    _print_rtk_status_human(
        {
            "enabled": True,
            "installed": False,
            "install_dest": Path("/bin/rtk"),
            "scope": "project",
        }
    )
    assert "binary not found" in capsys.readouterr().out


def test_print_rtk_status_human_version_mismatch(capsys):
    from pathlib import Path
    from cornerstone.runtime.rtk import _print_rtk_status_human

    _print_rtk_status_human(
        {
            "enabled": True,
            "installed": True,
            "version_match": False,
            "version": "rtk 1.0.0",
            "pinned_version": "rtk 0.9.0",
            "install_dest": Path("/bin/rtk"),
            "scope": "project",
        }
    )
    assert "version mismatch" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# uninstall_rtk
# ---------------------------------------------------------------------------


def test_uninstall_rtk_project_scope_removes_script(tmp_path):
    from cornerstone.runtime.rtk import uninstall_rtk

    script = tmp_path / "activate_rtk.sh"
    script.write_text("#!/bin/bash\n")
    (tmp_path / ".cornerstone").write_text(
        '{"rtk":{"scope":"project"}}', encoding="utf-8"
    )

    with patch("cornerstone.runtime.rtk.Path.cwd", return_value=tmp_path):
        rc = uninstall_rtk(scope="project", remove_binary=False, yes=True)

    assert rc == 0
    assert not script.exists()


def test_uninstall_rtk_global_scope(tmp_path):
    from cornerstone.runtime.rtk import uninstall_rtk

    (tmp_path / ".cornerstone").write_text(
        '{"rtk":{"scope":"global"}}', encoding="utf-8"
    )

    with (
        patch("cornerstone.runtime.rtk.Path.cwd", return_value=tmp_path),
        patch("cornerstone.runtime.rtk._remove_global_stanza") as mock_remove,
    ):
        rc = uninstall_rtk(scope="global", remove_binary=False, yes=True)

    assert rc == 0
    mock_remove.assert_called_once_with(True)


def test_uninstall_rtk_with_remove_binary(tmp_path):
    from cornerstone.runtime.rtk import uninstall_rtk

    (tmp_path / ".cornerstone").write_text('{"rtk":{}}', encoding="utf-8")

    with (
        patch("cornerstone.runtime.rtk.Path.cwd", return_value=tmp_path),
        patch("cornerstone.runtime.rtk._remove_rtk_binary_files") as mock_remove_bin,
    ):
        rc = uninstall_rtk(scope="project", remove_binary=True, yes=True)

    assert rc == 0
    mock_remove_bin.assert_called_once()


# ---------------------------------------------------------------------------
# _remove_rtk_binary_files
# ---------------------------------------------------------------------------


def test_remove_rtk_binary_files_removes_dest(tmp_path):
    from cornerstone.runtime.rtk import _remove_rtk_binary_files

    fake_bin = tmp_path / "rtk"
    fake_bin.write_bytes(b"fake")
    marker = {"install_dest": str(fake_bin)}

    with patch("shutil.which", return_value=None):
        _remove_rtk_binary_files(marker)

    assert not fake_bin.exists()


def test_remove_rtk_binary_files_also_removes_path_binary(tmp_path):
    from cornerstone.runtime.rtk import _remove_rtk_binary_files

    fake_bin = tmp_path / "rtk_dest"
    fake_bin.write_bytes(b"fake")
    path_bin = tmp_path / "rtk_path"
    path_bin.write_bytes(b"fake path binary")

    marker = {"install_dest": str(fake_bin)}

    with patch("shutil.which", return_value=str(path_bin)):
        _remove_rtk_binary_files(marker)

    assert not fake_bin.exists()
    assert not path_bin.exists()


# ---------------------------------------------------------------------------
# _remove_global_stanza
# ---------------------------------------------------------------------------


def test_remove_global_stanza_yes_removes(tmp_path):
    from cornerstone.runtime.rtk import _RTK_SENTINEL, _remove_global_stanza

    rc_file = tmp_path / ".bashrc"
    rc_file.write_text(
        f"# before\n\n{_RTK_SENTINEL}\nalias git='rtk run -- git'\n\n# after\n"
    )

    with patch("cornerstone.runtime.rtk.Path.home", return_value=tmp_path):
        _remove_global_stanza(yes=True)

    assert _RTK_SENTINEL not in rc_file.read_text()


def test_remove_global_stanza_user_no_skips(tmp_path):
    from cornerstone.runtime.rtk import _RTK_SENTINEL, _remove_global_stanza

    rc_file = tmp_path / ".bashrc"
    original = f"# before\n\n{_RTK_SENTINEL}\nalias git='rtk run -- git'\n\n# after\n"
    rc_file.write_text(original)

    with (
        patch("cornerstone.runtime.rtk.Path.home", return_value=tmp_path),
        patch("builtins.input", return_value="n"),
    ):
        _remove_global_stanza(yes=False)

    assert _RTK_SENTINEL in rc_file.read_text()


def test_remove_global_stanza_no_sentinel_skips(tmp_path):
    from cornerstone.runtime.rtk import _remove_global_stanza

    rc_file = tmp_path / ".bashrc"
    rc_file.write_text("# no sentinel here\n")
    original_content = rc_file.read_text()

    with patch("cornerstone.runtime.rtk.Path.home", return_value=tmp_path):
        _remove_global_stanza(yes=True)

    assert rc_file.read_text() == original_content


# ---------------------------------------------------------------------------
# _check_rtk_health — probationary and binary-found paths
# ---------------------------------------------------------------------------


def test_check_rtk_health_probationary_downgrade_to_warn(tmp_path):
    from cornerstone.runtime.rtk import _check_rtk_health, _update_rtk_in_marker

    (tmp_path / ".cornerstone").write_text(
        json.dumps({"adoption_stage": "pre-adoption", "rtk": {}}),
        encoding="utf-8",
    )
    _update_rtk_in_marker(
        tmp_path, {"enabled": True, "install_dest": str(tmp_path / "rtk")}
    )

    with patch("shutil.which", return_value=None):
        result = _check_rtk_health(tmp_path)

    assert result is True


def test_check_rtk_health_binary_found_version_match(tmp_path):
    from cornerstone.runtime.rtk import _check_rtk_health, _update_rtk_in_marker

    fake_rtk = tmp_path / "rtk"
    fake_rtk.write_bytes(b"fake")
    (tmp_path / ".cornerstone").write_text("{}", encoding="utf-8")
    _update_rtk_in_marker(
        tmp_path,
        {"enabled": True, "install_dest": str(fake_rtk), "pinned_version": "rtk 1.0.0"},
    )

    with patch(
        "cornerstone.runtime.rtk._probe_installed_version", return_value="rtk 1.0.0"
    ):
        result = _check_rtk_health(tmp_path)

    assert result is True


def test_check_rtk_health_binary_found_version_mismatch(tmp_path):
    from cornerstone.runtime.rtk import _check_rtk_health, _update_rtk_in_marker

    fake_rtk = tmp_path / "rtk"
    fake_rtk.write_bytes(b"fake")
    (tmp_path / ".cornerstone").write_text("{}", encoding="utf-8")
    _update_rtk_in_marker(
        tmp_path,
        {"enabled": True, "install_dest": str(fake_rtk), "pinned_version": "rtk 0.9.0"},
    )

    with patch(
        "cornerstone.runtime.rtk._probe_installed_version", return_value="rtk 1.0.0"
    ):
        result = _check_rtk_health(tmp_path)

    assert result is True


def test_check_rtk_health_global_scope_aliases_inactive(tmp_path):
    from cornerstone.runtime.rtk import _check_rtk_health, _update_rtk_in_marker

    fake_rtk = tmp_path / "rtk"
    fake_rtk.write_bytes(b"fake")
    (tmp_path / ".cornerstone").write_text("{}", encoding="utf-8")
    _update_rtk_in_marker(
        tmp_path,
        {"enabled": True, "install_dest": str(fake_rtk), "scope": "global"},
    )

    with (
        patch(
            "cornerstone.runtime.rtk._probe_installed_version", return_value="rtk 1.0.0"
        ),
        patch(
            "cornerstone.runtime.rtk._probe_global_aliases_active", return_value=False
        ),
    ):
        result = _check_rtk_health(tmp_path)

    assert result is True
