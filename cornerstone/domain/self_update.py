"""Runtime: cornerstone upgrade — checks for new CLI versions and auto-updates."""

import re
import subprocess  # nosec B404
import sys

from cornerstone import __version__


def _parse_version(version_str: str) -> tuple:
    """Convert version string to a comparable tuple (e.g., '0.27.1' -> (0, 27, 1))."""
    clean_v = re.sub(r"[^0-9.]", "", version_str)
    return tuple(int(x) for x in clean_v.split(".") if x)


def _fetch_remote_version(branch: str) -> str | None:
    """Fetch the latest version string from pyproject.toml via GitHub API."""
    result = subprocess.run(  # nosec B603, B607
        [
            "gh",
            "api",
            f"repos/deagentic/cornerstone/contents/pyproject.toml?ref={branch}",
            "-H",
            "Accept: application/vnd.github.v3.raw",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    for line in result.stdout.splitlines():
        if line.startswith("version = "):
            return line.split("=")[1].strip().strip('"')
    return None


def _print_changelog(branch: str, local_tuple: tuple) -> None:
    """Fetch and print CHANGELOG.md entries newer than the local version."""
    print("\n--- What's new in this update ---")
    changelog_res = subprocess.run(  # nosec B603, B607
        [
            "gh",
            "api",
            f"repos/deagentic/cornerstone/contents/CHANGELOG.md?ref={branch}",
            "-H",
            "Accept: application/vnd.github.v3.raw",
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    if changelog_res.returncode != 0:
        print("  (Could not fetch CHANGELOG.md)")
        print("---------------------------------\n")
        return

    showing = False
    for line in changelog_res.stdout.splitlines():
        if line.startswith("## ["):
            ver_str = line.split("[")[1].split("]")[0]
            try:
                v_tuple = _parse_version(ver_str)
                showing = v_tuple > local_tuple
            except Exception:  # pylint: disable=broad-exception-caught
                pass
        if showing:
            print(line)

    print("---------------------------------\n")


def _apply_update(branch: str, remote_version: str, yes: bool = False) -> int:
    """Prompt the user and execute the pip upgrade process."""
    if yes:
        ans = "y"
    else:
        try:
            ans = input(
                f"Do you want to update to {remote_version} now? [y/N]: "
            ).strip()
        except EOFError:
            print(
                "\nNo TTY detected — run 'cornerstone upgrade --yes' to update non-interactively."
            )
            return 1
    if ans.lower() != "y":
        print("Update aborted.")
        return 0

    print(f"\nInstalling {remote_version} via pip...")
    subprocess.run(  # nosec B603, B607
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--upgrade",
            f"git+https://github.com/deagentic/cornerstone.git@{branch}",
        ],
        check=True,
    )
    print(f"\n✓ Successfully updated Cornerstone to {remote_version}!")
    return 0


def _process_upgrade_check(
    branch: str, check_only: bool, remote_version: str, yes: bool = False
) -> int:
    if not check_only:
        print(f"Latest available version   : {remote_version}")

    local_tuple = _parse_version(__version__)
    remote_tuple = _parse_version(remote_version)

    if remote_tuple <= local_tuple:
        if not check_only:
            print("\n✓ You are already up to date!")
        return 0

    if check_only:
        print(
            f"\n[cornerstone] A new CLI version ({remote_version}) is available. "
            "Run 'cornerstone upgrade' to install.\n"
        )
        return 0

    _print_changelog(branch, local_tuple)
    return _apply_update(branch, remote_version, yes=yes)


def run_upgrade(
    branch: str = "master", check_only: bool = False, yes: bool = False
) -> int:
    """Check for updates, display changelog, and optionally run pip install."""
    if not check_only:
        print(f"Current Cornerstone CLI version: {__version__}")
        print("Checking for updates from origin...")

    try:
        remote_version = _fetch_remote_version(branch)
        if not remote_version:
            if not check_only:
                print("[!] Could not parse remote version from GitHub.")
            return 1

        return _process_upgrade_check(branch, check_only, remote_version, yes=yes)

    except subprocess.CalledProcessError as e:
        print("\n[!] Failed to check for updates via GitHub API.")
        print("    Ensure you are authenticated with 'gh auth login'.")
        print(f"    Error: {e.stderr if hasattr(e, 'stderr') and e.stderr else e}")
        return 1
    except KeyboardInterrupt:
        print("\nUpdate aborted.")
        return 1
