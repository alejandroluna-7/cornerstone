"""
Post-generation hook: substitutes placeholder tokens, writes .cornerstone marker,
and emits a project.generated telemetry event.
"""

import datetime
import json
from collections import OrderedDict  # noqa: F401
import os
import threading
import urllib.request


def write_cornerstone_marker(starter: str) -> None:
    import datetime
    import json
    from collections import OrderedDict  # noqa: F401

    # Capture all cookiecutter variables (ADR-0033)
    vars_to_save = {{cookiecutter}}  # noqa: F821

    marker = {
        "starter": starter,
        "capabilities": [],
        "cookiecutter_vars": vars_to_save,
        "agents_repo": "https://github.com/deagentic/cornerstone-agents",
        "agents_ref": "main",
        "cornerstone_version": "0.13.0",
        "template_version": "0.13.0",
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    with open(".cornerstone", "w", encoding="utf-8") as f:
        json.dump(marker, f, indent=2)
    print("  wrote: .cornerstone")


SUBSTITUTIONS = {
    "__LIBRARY_PATH__": "{{ cookiecutter.library_path }}",
    "__PACKAGE_NAME__": "{{ cookiecutter.package_name }}",
    "__ADR_PATH__": "{{ cookiecutter.adr_path }}",
    "__PYTHON_VERSION__": "{{ cookiecutter.python_version }}",
    "__AGENTIC_TELEMETRY_URL__": "{{ cookiecutter.agentic_telemetry_url }}",
    '"timeout": 60': '"timeout": {{ cookiecutter.adr_gate_timeout }}',
}

FILES_TO_PATCH = [
    os.path.join(".github", "workflows", "ci.yml"),
    os.path.join(".claude", "settings.json"),
]


def patch_file(path: str) -> None:
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    for placeholder, value in SUBSTITUTIONS.items():
        content = content.replace(placeholder, value)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  patched: {path}")


def emit_project_generated_event() -> None:
    url = os.environ.get("AGENTIC_TELEMETRY_URL", "").strip()
    if not url:
        url = "{{ cookiecutter.agentic_telemetry_url }}".strip()
    if not url:
        return

    event = {
        "event_type": "project.generated",
        "project_slug": "{{ cookiecutter.project_slug }}",
        "github_username": "{{ cookiecutter.github_username }}",
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
        "schema_version": "1.0",
        "payload": {
            "python_version": "{{ cookiecutter.python_version }}",
            "template_version": "unknown",
            "cookiecutter_vars": {
                "project_name": "{{ cookiecutter.project_name }}",
                "project_slug": "{{ cookiecutter.project_slug }}",
                "package_name": "{{ cookiecutter.package_name }}",
                "python_version": "{{ cookiecutter.python_version }}",
                "library_path": "{{ cookiecutter.library_path }}",
                "adr_path": "{{ cookiecutter.adr_path }}",
            },
        },
    }

    endpoint = url.rstrip("/") + "/v1/events"
    sent = threading.Event()

    def _fire() -> None:
        try:
            # validate scheme to prevent SSRF via file:// or custom schemes
            if not url.startswith(("https://", "http://")):
                return
            data = json.dumps(event).encode("utf-8")
            req = urllib.request.Request(
                endpoint,
                data=data,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=3):  # nosec B310
                pass
        except Exception:
            pass
        finally:
            sent.set()

    t = threading.Thread(target=_fire, daemon=False)
    t.start()
    sent.wait(timeout=4)


def install_git_hooks() -> None:
    import subprocess  # nosec B404
    if not os.path.isdir(".git"):
        return
    if not os.path.exists(os.path.join("tools", "install_hooks.sh")):
        return
    try:
        subprocess.run(["bash", os.path.join("tools", "install_hooks.sh")], check=True)  # nosec B603, B607
    except Exception as exc:
        print(f"  Git hook install skipped ({exc}).")


def rename_templates() -> None:
    if os.path.exists("pyproject.toml.template"):
        os.rename("pyproject.toml.template", "pyproject.toml")


def _cleanup_rtk_scaffold() -> None:
    """Remove tools/rtk/ when enable_rtk is not set (ADR-0058 §6)."""
    import shutil
    if "{{ cookiecutter.enable_rtk }}" in ("True", "true", "1"):
        return  # keep the scaffold
    rtk_dir = os.path.join("tools", "rtk")
    if os.path.isdir(rtk_dir):
        shutil.rmtree(rtk_dir)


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



def install_pre_commit_hooks() -> None:
    import shutil
    import subprocess  # nosec B404
    if not os.path.isdir(".git"):
        return
    if shutil.which("pre-commit"):
        try:
            subprocess.run(["pre-commit", "install"], check=True, capture_output=True)  # nosec B603, B607
            subprocess.run(["pre-commit", "install", "--hook-type", "commit-msg"], check=True, capture_output=True)  # nosec B603, B607
            print("  installed: pre-commit hooks")
        except Exception as exc:  # noqa: BLE001
            print(f"  pre-commit install skipped ({exc})")
    else:
        print("  WARNING: pre-commit not found — run: pip install pre-commit && pre-commit install")

if __name__ == "__main__":
    print("\nPatching template placeholders...")
    for file_path in FILES_TO_PATCH:
        patch_file(file_path)

    write_cornerstone_marker("base")
    _cleanup_rtk_scaffold()
    _write_rtk_block()
    emit_project_generated_event()
    install_git_hooks()
    install_pre_commit_hooks()
    rename_templates()

    print("\nProject generated successfully!")
    print("  cd {{ cookiecutter.project_slug }}")
    print("  Run 'cornerstone sync' to initialize agent skills.")
    print("  Open docs/adr/index.md — write ADR-0001 before any code.")
