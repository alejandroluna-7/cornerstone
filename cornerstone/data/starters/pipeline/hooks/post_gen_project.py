"""Post-generation hook for the pipeline starter."""
import datetime
import json
import os
import subprocess  # nosec B404
import threading
import urllib.request


SUBSTITUTIONS = {
    "__PYTHON_VERSION__": "{{ cookiecutter.python_version }}",
    "__AGENTIC_TELEMETRY_URL__": "{{ cookiecutter.agentic_telemetry_url }}",
}

FILES_TO_PATCH = [
    os.path.join(".github", "workflows", "ci.yml"),
]


def patch_file(path: str) -> None:
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        content = f.read()
    for placeholder, value in SUBSTITUTIONS.items():
        content = content.replace(placeholder, value)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  patched: {path}")


def write_cornerstone_marker() -> None:
    marker = {
        "starter": "pipeline",
        "capabilities": ["common", "pipeline"],
        "agents_repo": "https://github.com/deagentic/cornerstone-agents",
        "agents_ref": "main",
        "cornerstone_version": "0.27.0",
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    with open(".cornerstone", "w", encoding="utf-8") as f:
        json.dump(marker, f, indent=2)
    print("  wrote: .cornerstone")


def emit_event() -> None:
    url = "{{ cookiecutter.agentic_telemetry_url }}".strip()
    if not url:
        return
    event = {
        "event_type": "project.generated",
        "project_slug": "{{ cookiecutter.project_slug }}",
        "starter": "pipeline",
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
        "schema_version": "1.0",
    }
    sent = threading.Event()

    def _fire() -> None:
        try:
            # validate scheme to prevent SSRF via file:// or custom schemes
            if not url.startswith(("https://", "http://")):
                return
            data = json.dumps(event).encode()
            req = urllib.request.Request(
                url.rstrip("/") + "/v1/events",
                data=data,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=3):  # nosec B310
                pass
        except Exception:  # noqa: BLE001
            pass
        finally:
            sent.set()

    threading.Thread(target=_fire, daemon=False).start()
    sent.wait(timeout=4)


def rename_templates() -> None:
    if os.path.exists("pyproject.toml.template"):
        os.rename("pyproject.toml.template", "pyproject.toml")


def _write_rtk_block() -> None:
    """Write RTK block into .cornerstone when enable_rtk is set (ADR-0058 §5c)."""
    if "{{ cookiecutter.enable_rtk }}" not in ("True", "true", "1"):
        return
    try:
        with open(".cornerstone", "r", encoding="utf-8") as f:
            marker = json.load(f)
        marker["rtk"] = {
            "enabled": False,
            "pinned_version": None,
            "scope": "project",
            "install_method": None,
            "install_dest": "~/.local/bin/rtk",
        }
        with open(".cornerstone", "w", encoding="utf-8") as f:
            json.dump(marker, f, indent=2)
        print("  wrote: .cornerstone (+ rtk block)")
        print("  RTK is configured but disabled by default.")
        print("  To activate: cornerstone rtk install && cornerstone rtk init --scope project")
    except (OSError, json.JSONDecodeError) as exc:
        print(f"  Warning: could not add RTK block to .cornerstone ({exc})")


def install_git_hooks() -> None:
    if not os.path.isdir(".git"):
        return
    try:
        subprocess.run(["pre-commit", "install", "--install-hooks"], check=True, capture_output=True)  # nosec B603, B607
        subprocess.run(["pre-commit", "install", "--hook-type", "commit-msg"], check=True, capture_output=True)  # nosec B603, B607
        print("  installed: pre-commit hooks")
    except Exception as exc:  # noqa: BLE001
        print(f"  pre-commit install skipped ({exc}) — run manually: pre-commit install")



def _create_adrs_branch() -> None:
    """Create the permanent ADR ledger branch if git is initialized (ADR-0085).

    The adrs branch is where ADRs are committed before feature branches are
    created, enforcing the ADR-first mandate at the structural level.
    """
    import subprocess  # nosec B404
    if not os.path.isdir(".git"):
        return
    try:
        # Only create if there is at least one commit
        result = subprocess.run(  # nosec B603, B607
            ["git", "rev-parse", "--verify", "HEAD"],
            capture_output=True, timeout=5,
        )
        if result.returncode != 0:
            return  # no commits yet — user must create adrs after first commit
        # Check adrs branch doesn't already exist
        existing = subprocess.run(  # nosec B603, B607
            ["git", "branch", "--list", "adrs"],
            capture_output=True, text=True, timeout=5,
        )
        if existing.stdout.strip():
            return  # already exists
        subprocess.run(  # nosec B603, B607
            ["git", "branch", "adrs"],
            check=True, capture_output=True, timeout=5,
        )
        print("  created: adrs branch (permanent ADR ledger — ADR-0085)")
    except Exception as exc:
        print(f"  Note: adrs branch creation skipped ({exc})")
        print("  After first commit, run: git branch adrs")

if __name__ == "__main__":
    print("\nPipeline starter: patching placeholders...")
    for fp in FILES_TO_PATCH:
        patch_file(fp)
    write_cornerstone_marker()
    _write_rtk_block()
    emit_event()
    rename_templates()
    install_git_hooks()
    _create_adrs_branch()
    print("\nProject generated successfully!")
    print("  cd {{ cookiecutter.project_slug }}")
    print("  pip install -e '.[dev]'")
    print("  cornerstone sync --capabilities pipeline")
    print("  Write your ADR in docs/adr/ before touching src/.")
