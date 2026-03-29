"""
Post-generation hook: writes .cornerstone marker and emits telemetry.
"""

import datetime
import json
import os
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
        "capabilities": ["server"],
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
            "starter": "api",
            "python_version": "{{ cookiecutter.python_version }}",
            "cookiecutter_vars": {
                "project_name": "{{ cookiecutter.project_name }}",
                "project_slug": "{{ cookiecutter.project_slug }}",
                "package_name": "{{ cookiecutter.package_name }}",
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


if __name__ == "__main__":
    write_cornerstone_marker("api")
    emit_project_generated_event()

    print("\nProject generated successfully!")
    print("  cd {{ cookiecutter.project_slug }}")
    print("  Run 'cornerstone sync' to initialize agent skills.")
    print("  cp .env.example .env  # then fill in POSTGRES_PASSWORD")
    print("  docker compose up -d")
    print("  docker compose exec api alembic upgrade head")
    print("  Open http://localhost:8000 to view the dashboard.")
    print("  Open docs/adr/index.md — write ADR-0001 before any code.")
