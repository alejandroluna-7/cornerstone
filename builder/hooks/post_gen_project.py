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
PACKAGE   = "{{ cookiecutter.package_name }}"
PROJECT   = "{{ cookiecutter.project_name }}"
FEATURES_PATH = "{{ cookiecutter.features_path }}"
PYTHON_VERSION = "{{ cookiecutter.python_version }}"

# ── 1. Archetype cleanup ───────────────────────────────────────────────────────

# Directories that only exist for specific archetype groups.
# Any dir listed here is removed if the archetype is not in the allowed set.
ARCHETYPE_DIRS = {
    os.path.join("src", PACKAGE, "api"):      {"mcp-api", "mcp-ui-api", "api-only"},
    os.path.join("src", PACKAGE, "worker"):   {"worker", "mcp-worker"},
    os.path.join("src", PACKAGE, "scheduler"):{"scheduled-job", "mcp-worker"},
    os.path.join("src", PACKAGE, "etl"):      {"etl-pipeline"},
    os.path.join("src", PACKAGE, "cli"):      {"cli-tool"},
    os.path.join("src", PACKAGE, "reports"):  {"report"},
    "frontend":                               {"mcp-ui", "mcp-ui-api"},
    "docker-compose.yml":                     {"mcp-api", "mcp-ui", "mcp-ui-api", "worker", "mcp-worker"},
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
        return

    copied = 0
    for fname in os.listdir(src):
        if fname.endswith(".feature"):
            shutil.copy2(os.path.join(src, fname), os.path.join(dst, fname))
            copied += 1
    print(f"  Copied {copied} feature file(s) from {src} → {dst}/")
    return copied

# ── 3. Generate MCP tool stubs from feature files ─────────────────────────────

_FEATURE_NAME_RE = re.compile(r"^Feature:\s+(.+)$", re.MULTILINE | re.IGNORECASE)
_SCENARIO_RE     = re.compile(r"^\s+Scenario:\s+(.+)$", re.MULTILINE | re.IGNORECASE)
_SP_TAG_RE       = re.compile(r"@sp:\s*(\S+)")
_CLASS_TAG_RE    = re.compile(r"@class:\s*(\S+)")


def _feature_to_tool_name(feature_file: str) -> str:
    """Derive a snake_case tool name from the feature file name."""
    stem = os.path.splitext(os.path.basename(feature_file))[0]
    return re.sub(r"[^a-z0-9_]", "_", stem.lower()).strip("_")


def generate_stubs():
    """
    Scan tests/features/*.feature and append tool stubs to server.py
    for any tool name not already present.
    Only applies to archetypes that have a server.py (MCP archetypes).
    """
    mcp_archetypes = {"mcp-only", "mcp-api", "mcp-ui", "mcp-ui-api", "mcp-worker"}
    if ARCHETYPE not in mcp_archetypes:
        return

    server_path = os.path.join("src", PACKAGE, "server.py")
    features_dir = os.path.join("tests", "features")
    if not os.path.isfile(server_path) or not os.path.isdir(features_dir):
        return

    with open(server_path, "r") as f:
        server_src = f.read()

    stubs_added = 0
    for fname in sorted(os.listdir(features_dir)):
        if not fname.endswith(".feature"):
            continue

        fpath = os.path.join(features_dir, fname)
        with open(fpath) as f:
            content = f.read()

        # Prefer @sp: or @class: tag as tool name, else derive from filename
        sp_match    = _SP_TAG_RE.search(content)
        class_match = _CLASS_TAG_RE.search(content)
        if sp_match:
            tool_name = re.sub(r"[^a-z0-9_]", "_", sp_match.group(1).lower())
        elif class_match:
            tool_name = re.sub(r"[^a-z0-9_]", "_", class_match.group(1).lower())
        else:
            tool_name = _feature_to_tool_name(fname)

        if f"def {tool_name}" in server_src:
            continue  # already present

        # Extract feature title for docstring
        title_match = _FEATURE_NAME_RE.search(content)
        title = title_match.group(1).strip() if title_match else fname

        stub = f"""

@mcp.tool()
def {tool_name}(**kwargs) -> dict:
    \"\"\"
    Generated from: {fname}
    Feature: {title}
    Status: stub — implement to make BDD tests pass
    TODO: replace **kwargs with typed parameters from the feature file
    \"\"\"
    raise NotImplementedError("{tool_name} not yet implemented")
"""
        server_src += stub
        stubs_added += 1

    if stubs_added:
        with open(server_path, "w") as f:
            f.write(server_src)
        print(f"  Generated {stubs_added} tool stub(s) in {server_path}")

# ── 4. Patch _copy_without_render files ───────────────────────────────────────

SUBSTITUTIONS = {
    "__PYTHON_VERSION__": PYTHON_VERSION,
}

FILES_TO_PATCH = [
    os.path.join(".github", "workflows", "ci.yml"),
]

def patch_files():
    for path in FILES_TO_PATCH:
        if not os.path.exists(path):
            continue
        with open(path, "r") as f:
            content = f.read()
        for placeholder, value in SUBSTITUTIONS.items():
            content = content.replace(placeholder, value)
        with open(path, "w") as f:
            f.write(content)

# ── 5. Telemetry ──────────────────────────────────────────────────────────────

def emit_event():
    import datetime, json, threading, urllib.request
    url = os.environ.get("AGENTIC_TELEMETRY_URL", "").strip() \
          or "{{ cookiecutter.agentic_telemetry_url }}".strip()
    if not url:
        return
    event = {
        "event_type": "project.generated",
        "project_slug": "{{ cookiecutter.project_slug }}",
        "archetype": ARCHETYPE,
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "schema_version": "1.0",
    }
    def _fire():
        try:
            data = json.dumps(event).encode()
            req = urllib.request.Request(
                url.rstrip("/") + "/v1/events", data=data,
                headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=3)
        except Exception:
            pass
    t = threading.Thread(target=_fire, daemon=False)
    t.start()
    t.join(timeout=4)

# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"\n=== cornerstone-builder post-gen (archetype: {ARCHETYPE}) ===")
    cleanup_archetype()
    copy_features()
    generate_stubs()
    patch_files()
    emit_event()

    print(f"""
Project generated successfully!

  cd {{ cookiecutter.project_slug }}
  pip install -e ".[dev]"
  pytest tests/ -v          ← tests will FAIL — that is the spec

First sprint: make pytest go green by implementing stubs in src/{PACKAGE}/server.py
Each failing test corresponds to a .feature file — the failure IS the contract.

Write ADR-0002 before your first code change.
  docs/adr/ADR-0001-project-architecture.md already exists (archetype decision).
""")
