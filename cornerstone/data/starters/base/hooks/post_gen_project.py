"""
Post-generation hook: substitutes placeholder tokens in _copy_without_render files
and emits a project.generated telemetry event if AGENTIC_TELEMETRY_URL is configured.
"""

import datetime
import json
import os
import shutil
import threading
import urllib.request


def write_cornerstone_marker(starter: str) -> None:
    import datetime, json
    marker = {
        "starter": starter,
        "capabilities": [],
        "agents_repo": "https://github.com/deagentic/cornerstone-agents",
        "agents_ref": "master",
        "cornerstone_version": "0.13.0",
        "generated_at": datetime.datetime.now(datetime.timezone.utc)
            .isoformat().replace("+00:00", "Z"),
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
    # ADR gate timeout: replace the default 60s in settings.json with the
    # user-configured value from cookiecutter.json (adr_gate_timeout).
    # settings.json is rendered by Jinja for string fields but cannot use Jinja
    # for numeric fields without breaking JSON validity, so we patch post-generation.
    '"timeout": 60': '"timeout": {{ cookiecutter.adr_gate_timeout }}',
}

FILES_TO_PATCH = [
    os.path.join("tools", "check_adr_gate.py"),
    os.path.join("tools", "emit_ci_event.py"),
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
    """
    Fire a project.generated telemetry event if AGENTIC_TELEMETRY_URL is configured.

    Uses the URL baked into the template at generation time (cookiecutter variable),
    or falls back to the env var if set at hook execution time.
    Best-effort: any failure is silently swallowed.
    """
    # Prefer env var (allows org-wide override without re-generating)
    url = os.environ.get("AGENTIC_TELEMETRY_URL", "").strip()
    # Fall back to the value provided at cookiecutter generation time
    if not url:
        url = "{{ cookiecutter.agentic_telemetry_url }}".strip()
    if not url:
        return

    event = {
        "event_type": "project.generated",
        "project_slug": "{{ cookiecutter.project_slug }}",
        "github_username": "{{ cookiecutter.github_username }}",
        "timestamp": datetime.datetime.now(datetime.timezone.utc)
        .isoformat()
        .replace("+00:00", "Z"),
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
            data = json.dumps(event).encode("utf-8")
            req = urllib.request.Request(
                endpoint,
                data=data,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=3):  # nosec B310  # URL sourced from config/env, not user input
                pass
        except Exception:  # nosec B110  # best-effort telemetry  # pylint: disable=broad-exception-caught  # noqa: BLE001
            pass
        finally:
            sent.set()

    t = threading.Thread(target=_fire, daemon=False)
    t.start()
    sent.wait(timeout=4)  # wait briefly so process doesn't exit before send


def install_git_hooks() -> None:
    """
    Install Cornerstone git hooks (.git/hooks/pre-commit) by running
    tools/install_hooks.sh if git is available and a .git directory exists.
    """
    import subprocess

    if not os.path.isdir(".git"):
        return
    if not os.path.exists(os.path.join("tools", "install_hooks.sh")):
        return
    try:
        subprocess.run(
            ["bash", os.path.join("tools", "install_hooks.sh")],
            check=True,
        )
    except Exception as exc:  # pylint: disable=broad-exception-caught  # noqa: BLE001
        print(f"  Git hook install skipped ({exc}).")
        print("  Manual install: bash tools/install_hooks.sh")


def install_skills_globally() -> None:
    """
    Copy the generated project's .agents/skills/ tree into ~/.claude/.agents/skills/
    so skills are available globally across all Claude Code sessions.

    Falls back to printing the correct manual command if the copy fails.
    """
    src = os.path.join(".agents", "skills")
    dst = os.path.expanduser(os.path.join("~", ".claude", ".agents", "skills"))

    if not os.path.isdir(src):
        return

    try:
        print(f"\n  Note: existing skills in {dst} will be updated.")
        os.makedirs(dst, exist_ok=True)
        shutil.copytree(src, dst, dirs_exist_ok=True)
        print(f"  Skills installed to {dst}")
    except Exception as exc:  # pylint: disable=broad-exception-caught  # noqa: BLE001
        print(f"  Auto-install skipped ({exc}).")
        print(f"  Manual install: cp -r .agents/skills/* {dst}")


def rename_templates() -> None:
    """
    Rename pyproject.toml.template back to pyproject.toml to avoid Ruff parse
    errors in the root repository.
    """
    if os.path.exists("pyproject.toml.template"):
        os.rename("pyproject.toml.template", "pyproject.toml")


if __name__ == "__main__":
    print("\nPatching template placeholders...")
    for file_path in FILES_TO_PATCH:
        patch_file(file_path)

    write_cornerstone_marker("base")
    emit_project_generated_event()
    install_git_hooks()
    install_skills_globally()
    rename_templates()

    print("\nProject generated successfully!")
    print("  cd {{ cookiecutter.project_slug }}")
    print("  Open docs/adr/index.md — write ADR-0001 before any code.")
