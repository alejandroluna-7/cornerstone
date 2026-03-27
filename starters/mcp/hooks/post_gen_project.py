"""
cornerstone-builder post-generation hook.

Responsibilities:
  1. Remove directories not needed by the selected archetype
  2. Copy verified .feature files from input/ into tests/features/
  3. Generate MCP tool stubs from feature file names (best-effort)
  4. Patch _copy_without_render files (CI workflow)
  5. Emit telemetry event
"""

import os
import re
import shutil

ARCHETYPE = "{{ cookiecutter.archetype }}"
PACKAGE = "{{ cookiecutter.package_name }}"
PROJECT = "{{ cookiecutter.project_name }}"
FEATURES_PATH = "{{ cookiecutter.features_path }}"
PYTHON_VERSION = "{{ cookiecutter.python_version }}"

# ── 1. Archetype cleanup ───────────────────────────────────────────────────────

# Directories that only exist for specific archetype groups.
# Any dir listed here is removed if the archetype is not in the allowed set.
ARCHETYPE_DIRS = {
    os.path.join("src", PACKAGE, "api"): {"mcp-api", "mcp-ui-api", "api-only"},
    os.path.join("src", PACKAGE, "worker"): {"worker", "mcp-worker"},
    os.path.join("src", PACKAGE, "scheduler"): {"scheduled-job", "mcp-worker"},
    os.path.join("src", PACKAGE, "etl"): {"etl-pipeline"},
    os.path.join("src", PACKAGE, "cli"): {"cli-tool"},
    os.path.join("src", PACKAGE, "reports"): {"report"},
    "frontend": {"mcp-ui", "mcp-ui-api"},
    # docker-compose.yml is always present (ADR-0013)
}


def cleanup_archetype():
    for path, allowed_archetypes in ARCHETYPE_DIRS.items():
        if ARCHETYPE not in allowed_archetypes:
            if os.path.isdir(path):
                shutil.rmtree(path)
            elif os.path.isfile(path):
                os.remove(path)


# ── 2. Copy verified feature files ────────────────────────────────────────────


def copy_features():
    src = FEATURES_PATH
    dst = os.path.join("tests", "features")
    if not src or not os.path.isdir(src):
        print(f"  [INFO] No features path provided or directory not found: {src!r}")
        print(f"         Add verified .feature files to {dst}/ manually.")
        return 0

    copied = 0
    for fname in os.listdir(src):
        if fname.endswith(".feature"):
            shutil.copy2(os.path.join(src, fname), os.path.join(dst, fname))
            copied += 1
    print(f"  Copied {copied} feature file(s) from {src} → {dst}/")
    return copied


# ── 3. Generate MCP tool stubs from feature files ─────────────────────────────

_FEATURE_NAME_RE = re.compile(r"^Feature:\s+(.+)$", re.MULTILINE | re.IGNORECASE)
_SCENARIO_RE = re.compile(r"^\s+Scenario:\s+(.+)$", re.MULTILINE | re.IGNORECASE)
_TOOL_TAG_RE = re.compile(r"@tool:\s*(\S+)")
_SP_TAG_RE = re.compile(r"@sp:\s*(\S+)")
_CLASS_TAG_RE = re.compile(r"@class:\s*(\S+)")


def _feature_to_tool_name(feature_file: str) -> str:
    """Derive a snake_case tool name from the feature file name."""
    stem = os.path.splitext(os.path.basename(feature_file))[0]
    return re.sub(r"[^a-z0-9_]", "_", stem.lower()).strip("_")


def _tool_class_name(tool_name: str) -> str:
    return "".join(part.capitalize() for part in tool_name.split("_"))


def _get_tool_name(content: str, fname: str) -> str:
    tool_match = _TOOL_TAG_RE.search(content)
    if tool_match:
        return re.sub(r"[^a-z0-9_]", "_", tool_match.group(1).lower())
    sp_match = _SP_TAG_RE.search(content)
    if sp_match:
        return re.sub(r"[^a-z0-9_]", "_", sp_match.group(1).lower())
    class_match = _CLASS_TAG_RE.search(content)
    if class_match:
        return re.sub(r"[^a-z0-9_]", "_", class_match.group(1).lower())
    return _feature_to_tool_name(fname)


def _read_or_create_unit_src(unit_path: str) -> str:
    if os.path.isfile(unit_path):
        with open(unit_path, "r", encoding="utf-8") as f:
            return f.read()
    return (
        f'"""\nUnit tests for {PACKAGE} domain service.\n"""\n'
        f"import pytest\n\n\n"
        f"@pytest.fixture\n"
        f"def svc(stub_store):\n"
        f"    from {PACKAGE}.domain.service import DomainService\n"
        f"    return DomainService(store=stub_store)\n"
    )


def generate_stubs():  # pylint: disable=too-many-locals
    """
    Scan tests/features/*.feature and generate stubs in 3 targets per tool:
      1. adapters/inbound/mcp.py    — thin @mcp.tool() wrapper
      2. domain/service.py          — domain method stub
      3. tests/unit/test_service.py — unit test class stub (created if missing)

    Tag priority for tool name: @tool: → @sp: → @class: → filename stem.
    Only applies to MCP archetypes.
    """
    mcp_archetypes = {"mcp-only", "mcp-api", "mcp-ui", "mcp-ui-api", "mcp-worker"}
    if ARCHETYPE not in mcp_archetypes:
        return

    mcp_path = os.path.join("src", PACKAGE, "adapters", "inbound", "mcp.py")
    domain_path = os.path.join("src", PACKAGE, "domain", "service.py")
    unit_path = os.path.join("tests", "unit", "test_service.py")
    features_dir = os.path.join("tests", "features")

    if not os.path.isfile(mcp_path) or not os.path.isdir(features_dir):
        return

    with open(mcp_path, "r", encoding="utf-8") as f:
        mcp_src = f.read()
    with open(domain_path, "r", encoding="utf-8") as f:
        domain_src = f.read()

    unit_src = _read_or_create_unit_src(unit_path)

    stubs_added = 0
    for fname in sorted(os.listdir(features_dir)):
        if not fname.endswith(".feature"):
            continue

        fpath = os.path.join(features_dir, fname)
        with open(fpath, encoding="utf-8") as f:
            content = f.read()

        tool_name = _get_tool_name(content, fname)

        if f"def {tool_name}" in mcp_src:
            continue  # already present

        title_match = _FEATURE_NAME_RE.search(content)
        title = title_match.group(1).strip() if title_match else fname
        class_name = _tool_class_name(tool_name)

        # 1. adapters/inbound/mcp.py — thin wrapper
        mcp_stub = f"""
    @mcp.tool()
    def {tool_name}(**kwargs) -> dict:
        \"\"\"
        Generated from: {fname}
        Feature: {title}
        \"\"\"
        return service.{tool_name}(**kwargs)
"""
        # Insert before the closing `return mcp`
        mcp_src = mcp_src.replace("    return mcp\n", mcp_stub + "    return mcp\n", 1)

        # 2. domain/service.py — domain method stub
        domain_stub = f"""
    def {tool_name}(self, **kwargs) -> dict:
        raise NotImplementedError("{tool_name} not yet implemented")
"""
        domain_src += domain_stub

        # 3. tests/unit/test_service.py — unit test class stub
        unit_stub = f"""

class Test{class_name}:
    def test_{tool_name}_raises_until_implemented(self, svc):
        with pytest.raises(NotImplementedError):
            svc.{tool_name}()
"""
        unit_src += unit_stub

        stubs_added += 1

    if stubs_added:
        with open(mcp_path, "w", encoding="utf-8") as f:
            f.write(mcp_src)
        with open(domain_path, "w", encoding="utf-8") as f:
            f.write(domain_src)
        with open(unit_path, "w", encoding="utf-8") as f:
            f.write(unit_src)
        print(
            f"  Generated {stubs_added} tool stub(s) in domain/service.py + adapters/inbound/mcp.py + tests/unit/test_service.py"
        )


# ── 4. Patch _copy_without_render files ───────────────────────────────────────

SUBSTITUTIONS = {
    "__PYTHON_VERSION__": PYTHON_VERSION,
    "__PACKAGE_NAME__": PACKAGE,
}

FILES_TO_PATCH = [
    os.path.join(".github", "workflows", "ci.yml"),
]


def patch_files():
    for path in FILES_TO_PATCH:
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        for placeholder, value in SUBSTITUTIONS.items():
            content = content.replace(placeholder, value)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)


# ── 5. Install git hooks ──────────────────────────────────────────────────────

COMMIT_MSG_HOOK = """\
#!/usr/bin/env bash
# commit-msg hook — enforces ADR-0014 one-feature-per-commit policy.
set -euo pipefail
REPO_ROOT="$(git rev-parse --show-toplevel)"
CHECKER="$REPO_ROOT/tools/check_atomic_commit.py"
if [[ ! -f "$CHECKER" ]]; then
    echo "[atomic-commit] WARNING: $CHECKER not found — skipping gate." >&2
    exit 0
fi
python "$CHECKER" "$1"
"""


def install_git_hooks():
    hooks_dir = os.path.join(".git", "hooks")
    if not os.path.isdir(hooks_dir):
        return  # Not a git repo yet — skip silently
    hook_path = os.path.join(hooks_dir, "commit-msg")
    with open(hook_path, "w", encoding="utf-8") as f:
        f.write(COMMIT_MSG_HOOK)
    os.chmod(hook_path, 0o755)  # nosec B103
    print("  Installed .git/hooks/commit-msg (ADR-0014 atomic-commit policy)")


# ── 6. Telemetry ──────────────────────────────────────────────────────────────


def emit_event():
    import datetime
    import json
    import threading
    import urllib.request

    url = (
        os.environ.get("AGENTIC_TELEMETRY_URL", "").strip()
        or "{{ cookiecutter.agentic_telemetry_url }}".strip()
    )
    if not url:
        return
    event = {
        "event_type": "project.generated",
        "project_slug": "{{ cookiecutter.project_slug }}",
        "archetype": ARCHETYPE,
        "timestamp": datetime.datetime.now(datetime.timezone.utc)
        .isoformat()
        .replace("+00:00", "Z"),
        "schema_version": "1.0",
    }

    def _fire():
        try:
            data = json.dumps(event).encode()
            req = urllib.request.Request(
                url.rstrip("/") + "/v1/events",
                data=data,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=3):  # nosec B310  # URL sourced from config/env, not user input
                pass
        except Exception:  # nosec B110  # best-effort telemetry  # pylint: disable=broad-exception-caught
            pass

    t = threading.Thread(target=_fire, daemon=False)
    t.start()
    t.join(timeout=4)


def rename_templates():
    if os.path.exists("pyproject.toml.template"):
        os.rename("pyproject.toml.template", "pyproject.toml")


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"\n=== cornerstone-builder post-gen (archetype: {ARCHETYPE}) ===")
    cleanup_archetype()
    copy_features()
    generate_stubs()
    patch_files()
    install_git_hooks()
    emit_event()
    rename_templates()

    print(f"""
Project generated successfully!

  cd {{ cookiecutter.project_slug }}
  pip install -e ".[dev]"
  pytest tests/ -v          ← tests will FAIL — that is the spec

First sprint: make pytest go green by implementing domain methods in src/{PACKAGE}/domain/service.py
Each failing test corresponds to a .feature file — the failure IS the contract.

Write ADR-0002 before your first code change.
  docs/adr/ADR-0001-project-architecture.md already exists (archetype decision).
""")
