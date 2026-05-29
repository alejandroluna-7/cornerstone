"""Runtime: RTK (Rust Token Killer) integration (ADR-0058, ADR-0108). # [skip-adr]"""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess  # nosec B404
import tarfile
import tempfile
import urllib.error
from pathlib import Path
from typing import Any

from cornerstone.logger import get_logger
from cornerstone.ports.outbound import HttpPort

# Re-export probationary stages from adopt.py (single source of truth per ADR-0055).
# When ADR-0055 lands and stage names change, update adopt._WARN_STAGES only.
from cornerstone.domain.adopt import _WARN_STAGES as PROBATIONARY_STAGES

logger = get_logger("cornerstone.rtk")

_RTK_SENTINEL = "# rtk-cornerstone-managed"
_DEFAULT_DEST = Path.home() / ".local" / "bin" / "rtk"
_MARKER_FILE = ".cornerstone"


# ---------------------------------------------------------------------------
# Marker helpers
# ---------------------------------------------------------------------------


def _read_cornerstone_marker(root: Path) -> dict:
    marker_path = root / _MARKER_FILE
    if not marker_path.exists():
        return {}
    try:
        return json.loads(marker_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _write_cornerstone_marker(root: Path, data: dict) -> None:
    (root / _MARKER_FILE).write_text(
        json.dumps(data, indent=2) + "\n", encoding="utf-8"
    )


def _read_rtk_marker(root: Path) -> dict:
    """Return the rtk block from .cornerstone, or empty dict."""
    return _read_cornerstone_marker(root).get("rtk", {})


def _update_rtk_in_marker(root: Path, updates: dict) -> None:
    data = _read_cornerstone_marker(root)
    rtk_block = data.get("rtk", {})
    rtk_block.update(updates)
    data["rtk"] = rtk_block
    _write_cornerstone_marker(root, data)


# ---------------------------------------------------------------------------
# Binary probe
# ---------------------------------------------------------------------------


def _probe_installed_version(dest: Path) -> str | None:
    binary = dest if dest.exists() else shutil.which("rtk")
    if not binary:
        return None
    try:
        result = subprocess.run(  # nosec B603
            [str(binary), "--version"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return None


# ---------------------------------------------------------------------------
# install
# ---------------------------------------------------------------------------


_GITHUB_RELEASE_API = "https://api.github.com/repos/rtk-ai/rtk/releases/latest"
_BINARY_DOWNLOAD_URL = (
    "https://github.com/rtk-ai/rtk/releases/download/v{version}/rtk-{platform}.tar.gz"
)

_PLATFORM_MAP: dict[tuple[str, str], str] = {
    ("Linux", "x86_64"): "linux-x64",
    ("Linux", "aarch64"): "linux-arm64",
    ("Darwin", "x86_64"): "macos-x64",
    ("Darwin", "arm64"): "macos-arm64",
    ("Windows", "AMD64"): "windows-x64",
}


def _detect_platform() -> str | None:
    """Return the RTK release platform string for the current OS (ADR-0108)."""
    key = (platform.system(), platform.machine())
    result = _PLATFORM_MAP.get(key)
    if result is None:
        logger.error("✗ Unsupported platform: system=%r machine=%r", key[0], key[1])
    return result


def _fetch_latest_version(http_port: HttpPort | None = None) -> str | None:
    """Query GitHub API for the latest RTK release tag (ADR-0108)."""
    if http_port is None:
        from cornerstone.adapters.outbound.adapters import UrllibHttpAdapter

        http_port = UrllibHttpAdapter()
    try:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "cornerstone",
        }
        data = http_port.get_json(_GITHUB_RELEASE_API, headers=headers, timeout=15)
        tag = data.get("tag_name", "")
        return tag.lstrip("v") if tag else None
    except (ValueError, urllib.error.URLError, KeyError) as exc:
        logger.error("✗ Could not fetch latest RTK version: %s", exc)
        return None


def _verify_sha256(archive: Path, expected: str) -> bool:
    """Return True if archive matches expected SHA-256 hex digest (ADR-0108)."""
    import hashlib  # noqa: PLC0415

    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest == expected.lower():
        logger.info("✓ SHA-256 verified")
        return True
    logger.error("✗ SHA-256 mismatch: expected %s, got %s", expected, digest)
    return False


def _extract_rtk_from_archive(archive: Path, tmp: str) -> bool:
    """Extract the rtk binary from a tar.gz archive into tmp/. Returns True on success."""
    try:
        with tarfile.open(archive, "r:gz") as tf:
            members = tf.getmembers()
            rtk_member = next(
                (m for m in members if m.name.endswith("/rtk") or m.name == "rtk"),
                None,
            )
            if rtk_member is None:
                logger.error("✗ No 'rtk' binary found in archive")
                return False
            rtk_member.name = "rtk"
            tf.extract(rtk_member, path=tmp, filter="data")  # nosec B202
    except tarfile.TarError as exc:
        logger.error("✗ Failed to extract archive: %s", exc)
        return False
    if not (Path(tmp) / "rtk").exists():
        logger.error("✗ Extracted 'rtk' binary not found in %s", tmp)
        return False
    return True


def _install_via_binary(
    version: str,
    dest: Path,
    verify_sha256: str = "",
    http_port: HttpPort | None = None,
) -> int:
    """Download pre-built RTK binary from GitHub Releases (ADR-0108)."""
    plat = _detect_platform()
    if plat is None:
        return 1

    if http_port is None:
        from cornerstone.adapters.outbound.adapters import UrllibHttpAdapter

        http_port = UrllibHttpAdapter()

    resolved_version = version
    if version == "latest":
        latest = _fetch_latest_version(http_port=http_port)
        if latest is None or latest == "":
            return 1
        resolved_version = latest

    url = _BINARY_DOWNLOAD_URL.format(version=resolved_version, platform=plat)
    logger.info("[rtk] Downloading %s", url)

    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "rtk.tar.gz"
        try:
            http_port.download(url, archive, timeout=15)
        except (ValueError, OSError) as exc:
            logger.error("✗ Download failed: %s", exc)
            return 1

        if verify_sha256 and not _verify_sha256(archive, verify_sha256):
            return 1

        if not _extract_rtk_from_archive(archive, tmp):
            return 1

        shutil.copy2(str(Path(tmp) / "rtk"), str(dest))
        dest.chmod(0o755)

    return _finalize_install(dest, resolved_version, "binary")


def install_rtk(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    method: str = "binary",
    version: str = "latest",
    dest: Path | None = None,
    source: str = "",
    verify_sha256: str = "",
    http_port: HttpPort | None = None,
) -> int:
    """Install the RTK binary (ADR-0058 §1a, ADR-0108)."""
    dest_path = Path(dest or _DEFAULT_DEST).expanduser()
    dest_path.parent.mkdir(parents=True, exist_ok=True)

    if method == "binary":
        return _install_via_binary(
            version, dest_path, verify_sha256, http_port=http_port
        )
    if method == "cargo":
        return _install_via_cargo(version, dest_path)
    if method == "local":
        if not source:
            logger.error(
                "✗ --method local requires --source PATH (path to existing binary)"
            )
            return 1
        return _install_from_local(source, version, dest_path)
    logger.error("✗ Unknown install method: %r. Choose: binary | cargo | local", method)
    return 1


def _install_via_cargo(version: str, dest: Path) -> int:
    cargo = shutil.which("cargo")
    if not cargo:
        logger.error("✗ cargo not found in PATH — required for --method cargo")
        return 1
    cmd = [cargo, "install", "rtk-ai"]
    if version and version != "latest":
        cmd += ["--version", version]
    logger.info("[rtk] Running: %s", " ".join(cmd))
    try:
        result = subprocess.run(cmd, check=False)  # nosec B603
    except FileNotFoundError:
        logger.error("✗ cargo not found")
        return 1
    if result.returncode != 0:
        logger.error("✗ cargo install failed (exit %s)", result.returncode)
        return 1
    cargo_bin = Path.home() / ".cargo" / "bin" / "rtk"
    if cargo_bin.exists() and dest != cargo_bin:
        shutil.copy2(str(cargo_bin), str(dest))
        dest.chmod(0o755)
    return _finalize_install(dest, version, "cargo")


def _install_from_local(source: str, version: str, dest: Path) -> int:
    src = Path(source).expanduser()
    if not src.exists():
        logger.error("✗ Local source not found: %s", src)
        return 1
    shutil.copy2(str(src), str(dest))
    dest.chmod(0o755)
    return _finalize_install(dest, version, "local")


def _finalize_install(dest: Path, version: str, method: str) -> int:
    installed_ver = _probe_installed_version(dest)
    if installed_ver:
        logger.info("✓ RTK installed: %s at %s", installed_ver, dest)
    else:
        logger.warning("! RTK placed at %s but --version returned nothing", dest)

    root = Path.cwd()
    if (root / _MARKER_FILE).exists():
        _update_rtk_in_marker(
            root,
            {
                "install_method": method,
                "pinned_version": version if version != "latest" else installed_ver,
                "install_dest": str(dest),
            },
        )
    return 0


# ---------------------------------------------------------------------------
# init
# ---------------------------------------------------------------------------


def init_rtk(
    scope: str = "project",
    dry_run: bool = False,
    shell: str = "",
    yes: bool = False,
) -> int:
    """Activate RTK for the current session or globally (ADR-0058 §1b)."""
    root = Path.cwd()
    if scope == "global":
        return _init_global(dry_run, shell, yes, root)
    return _init_project(dry_run, root)


def _init_project(dry_run: bool, root: Path) -> int:
    script_path = root / "activate_rtk.sh"
    rtk_binary = Path(shutil.which("rtk") or str(_DEFAULT_DEST))

    # Use $HOME-relative path so activate_rtk.sh is portable across machines.
    try:
        rel = rtk_binary.parent.relative_to(Path.home())
        rtk_dir_expr = f'"$HOME/{rel}"'
    except ValueError:
        rtk_dir_expr = f'"{rtk_binary.parent}"'

    stanza = (
        f"#!/usr/bin/env bash\n"
        f"{_RTK_SENTINEL}\n"
        f"# Source this file to activate RTK token compression for this shell session.\n"
        f"export PATH={rtk_dir_expr}:$PATH\n"
        f"for _cmd in git pytest ls ruff; do\n"
        f'  alias "$_cmd"="rtk run -- $_cmd"\n'
        f"done\n"
        f'echo "[rtk] Token compression active (project scope)"\n'
    )

    if dry_run:
        print(f"[dry-run] Would write {script_path}:\n{stanza}")
        return 0

    try:
        script_path.write_text(stanza, encoding="utf-8")
    except OSError as e:
        logger.error("✗ Could not write %s: %s", script_path, e)
        return 1
    logger.info("✓ Wrote %s", script_path)
    logger.info("  To activate: source activate_rtk.sh")

    if (root / _MARKER_FILE).exists():
        _update_rtk_in_marker(root, {"scope": "project", "enabled": True})
    return 0


def _detect_shell_rc(shell: str) -> Path | None:
    current_shell = os.environ.get("SHELL", "")
    if shell == "bash" or (not shell and current_shell.endswith("bash")):
        return Path.home() / ".bashrc"
    if shell == "zsh" or (not shell and current_shell.endswith("zsh")):
        return Path.home() / ".zshrc"
    if shell == "fish":
        return Path.home() / ".config" / "fish" / "config.fish"
    if shell == "powershell" or platform.system() == "Windows":
        profile = os.environ.get("USERPROFILE", str(Path.home()))
        return (
            Path(profile)
            / "Documents"
            / "PowerShell"
            / "Microsoft.PowerShell_profile.ps1"
        )
    return None


def _init_global(dry_run: bool, shell: str, yes: bool, root: Path) -> int:
    rc_file = _detect_shell_rc(shell)
    if not rc_file:
        logger.error(
            "✗ Could not detect shell RC file. Use --shell bash|zsh|fish|powershell"
        )
        return 1

    stanza = (
        f"\n{_RTK_SENTINEL}\n"
        "# RTK (Rust Token Killer) — managed by cornerstone rtk init --scope global\n"
        "if command -v rtk &>/dev/null; then\n"
        "  for _cmd in git pytest ls ruff; do\n"
        '    alias "$_cmd"="rtk run -- $_cmd"\n'
        "  done\n"
        "fi\n"
    )

    if dry_run:
        print(f"[dry-run] Would append to {rc_file}:\n{stanza}")
        return 0

    if rc_file.exists() and _RTK_SENTINEL in rc_file.read_text(encoding="utf-8"):
        logger.info("✓ RTK stanza already in %s (idempotent)", rc_file)
        if (root / _MARKER_FILE).exists():
            _update_rtk_in_marker(root, {"scope": "global", "enabled": True})
        return 0

    if not yes:
        print(
            f"This will append RTK shell aliases to {rc_file}.\n"
            "This affects ALL shells on this machine. Proceed? [y/N] ",
            end="",
            flush=True,
        )
        if input().strip().lower() != "y":
            print("Aborted.")
            return 0

    with open(rc_file, "a", encoding="utf-8") as f:
        f.write(stanza)
    logger.info("✓ RTK aliases appended to %s", rc_file)
    logger.info("  Restart your shell or: source %s", rc_file)

    if (root / _MARKER_FILE).exists():
        _update_rtk_in_marker(root, {"scope": "global", "enabled": True})
    return 0


# ---------------------------------------------------------------------------
# status
# ---------------------------------------------------------------------------


def _probe_global_aliases_active() -> bool:
    try:
        result = subprocess.run(  # nosec B603, B607
            ["bash", "-c", "type git 2>/dev/null | grep -q rtk && echo yes || echo no"],
            capture_output=True,
            text=True,
            check=False,
        )
        return result.stdout.strip() == "yes"
    except Exception:  # pylint: disable=broad-exception-caught
        return False


def _print_rtk_status_human(info: dict[str, Any]) -> None:
    enabled = info.get("enabled", False)
    installed = info.get("installed", False)
    version_match = info.get("version_match")
    version = info.get("version")
    pinned = info.get("pinned_version")
    dest = info.get("install_dest")
    scope = info.get("scope", "none")

    if not enabled:
        print("! RTK (not configured)")
    elif installed and version_match is not False:
        print(f"✓ RTK ({version or 'unknown'}, {scope} scope)")
    elif not installed:
        print(f"✗ RTK (binary not found at {dest})")
    else:
        print(f"✗ RTK (version mismatch: installed={version}, pinned={pinned})")


def status_rtk(json_output: bool = False, base_dir: str = ".") -> int:
    """Report RTK integration state (ADR-0058 §1c)."""
    root = Path(base_dir).resolve()
    rtk = _read_rtk_marker(root)
    dest_str: str = rtk.get("install_dest", str(_DEFAULT_DEST))

    info: dict[str, Any] = {
        "enabled": rtk.get("enabled", False),
        "pinned_version": rtk.get("pinned_version"),
        "scope": rtk.get("scope", "none"),
        "install_dest": Path(dest_str).expanduser(),
    }

    installed_path = (
        info["install_dest"] if info["install_dest"].exists() else shutil.which("rtk")
    )
    info["installed"] = installed_path is not None
    info["version"] = (
        _probe_installed_version(info["install_dest"]) if info["installed"] else None
    )
    info["version_match"] = (
        (info["version"] == info["pinned_version"])
        if (info["version"] and info["pinned_version"])
        else None
    )
    info["aliases_active"] = (
        _probe_global_aliases_active() if info["scope"] == "global" else False
    )

    # OBLIGATORY: must be enabled AND installed AND version match (if pinned)
    ok = info["enabled"] and info["installed"] and info["version_match"] is not False
    exit_code = 0 if ok else 1

    if json_output:
        # Avoid Path object serialization issues
        json_info = info.copy()
        json_info["install_dest"] = str(json_info["install_dest"])
        print(json.dumps(json_info, indent=2))
    else:
        _print_rtk_status_human(info)

    return exit_code


# ---------------------------------------------------------------------------
# uninstall
# ---------------------------------------------------------------------------


def _remove_rtk_binary_files(rtk_marker: dict) -> None:
    dest_str = rtk_marker.get("install_dest", str(_DEFAULT_DEST))
    dest = Path(dest_str).expanduser()
    if dest.exists():
        dest.unlink()
        logger.info("✓ Removed binary at %s", dest)
    rtk_in_path = shutil.which("rtk")
    if rtk_in_path and Path(rtk_in_path) != dest:
        Path(rtk_in_path).unlink()
        logger.info("✓ Removed binary at %s", rtk_in_path)


def uninstall_rtk(
    scope: str = "project",
    remove_binary: bool = False,
    yes: bool = False,
) -> int:
    """Reverse RTK activation (ADR-0058 §1d)."""
    root = Path.cwd()
    rtk = _read_rtk_marker(root)
    effective_scope = scope or rtk.get("scope", "project")

    if effective_scope == "global":
        _remove_global_stanza(yes)
    else:
        script = root / "activate_rtk.sh"
        if script.exists():
            script.unlink()
            logger.info("✓ Removed %s", script)

    if remove_binary:
        _remove_rtk_binary_files(rtk)

    if (root / _MARKER_FILE).exists():
        _update_rtk_in_marker(root, {"enabled": False})
    logger.info("✓ RTK disabled in .cornerstone")
    return 0


def _remove_global_stanza(yes: bool) -> None:
    for rc_file in [Path.home() / ".bashrc", Path.home() / ".zshrc"]:
        if not rc_file.exists():
            continue
        content = rc_file.read_text(encoding="utf-8")
        if _RTK_SENTINEL not in content:
            continue
        if not yes:
            print(f"Remove RTK stanza from {rc_file}? [y/N] ", end="", flush=True)
            if input().strip().lower() != "y":
                continue
        # Remove from sentinel to end of that stanza (up to next blank-line boundary)
        cleaned = re.sub(
            rf"\n{re.escape(_RTK_SENTINEL)}\n.*?(?=\n\n|\Z)",
            "",
            content,
            flags=re.DOTALL,
        )
        rc_file.write_text(cleaned, encoding="utf-8")
        logger.info("✓ Removed RTK stanza from %s", rc_file)


# ---------------------------------------------------------------------------
# Health check (used by doctor.py)
# ---------------------------------------------------------------------------


def _check_rtk_health(project_root: Path) -> bool:
    """Return True if RTK state is healthy (ADR-0058 §3, ADR-0046 pattern)."""
    rtk = _read_rtk_marker(project_root)
    if not rtk.get("enabled", False):
        logger.error("✗ RTK: not enabled in .cornerstone")
        return False

    marker = _read_cornerstone_marker(project_root)
    adoption_stage = marker.get("adoption_stage")
    is_probationary = adoption_stage in PROBATIONARY_STAGES

    dest_str = rtk.get("install_dest", str(_DEFAULT_DEST))
    dest = Path(dest_str).expanduser()
    installed_path = dest if dest.exists() else shutil.which("rtk")

    if not installed_path:
        msg = f"RTK binary: not found (expected at {dest})"
        if is_probationary:
            logger.warning("! %s [probationary stage: %s]", msg, adoption_stage)
            return True  # downgrade to WARN for probationary projects
        logger.error("✗ %s", msg)
        logger.warning("  ! Hint: Run 'cornerstone rtk install' to fix this.")
        return False

    installed_ver = _probe_installed_version(dest)
    pinned_ver = rtk.get("pinned_version")
    if pinned_ver and installed_ver and installed_ver != pinned_ver:
        logger.warning(
            "! RTK version mismatch: installed=%s, pinned=%s", installed_ver, pinned_ver
        )
        return True  # mismatch is WARN, not FAIL

    if rtk.get("scope") == "global" and not _probe_global_aliases_active():
        logger.warning(
            "! RTK global scope: aliases not active (shell restart may be required)"
        )

    logger.info(
        "✓ RTK (%s, %s scope)", installed_ver or "unknown", rtk.get("scope", "project")
    )
    return True
