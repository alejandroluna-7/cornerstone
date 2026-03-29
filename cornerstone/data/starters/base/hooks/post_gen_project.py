"""
Post-generation hook: substitutes placeholder tokens, writes .cornerstone marker,
and emits a project.generated telemetry event.
"""

import datetime
import json
import os
import shutil
import threading
import urllib.request


def write_cornerstone_marker(starter: str) -> None:
    import datetime, json

    # Capture cookiecutter variables for future updates (ADR-0033)
    vars_to_save = {
        "project_name": "{{ cookiecutter.project_name }}",
        "project_slug": "{{ cookiecutter.project_slug }}",
        "package_name": "{{ cookiecutter.package_name }}",
        "github_username": "{{ cookiecutter.github_username }}",
        "author": "{{ cookiecutter.author }}",
        "python_version": "{{ cookiecutter.python_version }}",
    }
    # Add optional ones if they exist
    {% if cookiecutter.library_path is defined %}vars_to_save["library_path"] = "{{ cookiecutter.library_path }}"{% endif %}
    {% if cookiecutter.adr_path is defined %}vars_to_save["adr_path"] = "{{ cookiecutter.adr_path }}"{% endif %}
    {% if cookiecutter.agentic_telemetry_url is defined %}vars_to_save["agentic_telemetry_url"] = "{{ cookiecutter.agentic_telemetry_url }}"{% endif %}

    marker = {
        "starter": starter,
        "capabilities": [],
        "cookiecutter_vars": vars_to_save,
        "agents_repo": "https://github.com/deagentic/cornerstone-agents",
        "agents_ref": "master",
        "cornerstone_version": "0.13.0",
        "template_version": "0.13.0",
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
            with urllib.request.urlopen(req, timeout=3):
                pass
        except Exception:
            pass
        finally:
            sent.set()

    t = threading.Thread(target=_fire, daemon=False)
    t.start()
    sent.wait(timeout=4)


def install_git_hooks() -> None:
    import subprocess
    if not os.path.isdir(".git"):
        return
    if not os.path.exists(os.path.join("tools", "install_hooks.sh")):
        return
    try:
        subprocess.run(["bash", os.path.join("tools", "install_hooks.sh")], check=True)
    except Exception as exc:
        print(f"  Git hook install skipped ({exc}).")


def rename_templates() -> None:
    if os.path.exists("pyproject.toml.template"):
        os.rename("pyproject.toml.template", "pyproject.toml")


if __name__ == "__main__":
    print("\nPatching template placeholders...")
    for file_path in FILES_TO_PATCH:
        patch_file(file_path)

    write_cornerstone_marker("base")
    emit_project_generated_event()
    install_git_hooks()
    rename_templates()

    print("\nProject generated successfully!")
    print("  cd {{ cookiecutter.project_slug }}")
    print("  Run 'cornerstone sync' to initialize agent skills.")
    print("  Open docs/adr/index.md — write ADR-0001 before any code.")
