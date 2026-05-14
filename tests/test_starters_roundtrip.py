import json
import subprocess
import pytest
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
STARTERS_ROOT = REPO_ROOT / "cornerstone" / "data" / "starters"

STARTERS = ["base", "mcp", "api"]


@pytest.fixture(params=STARTERS)
def generated_project(request, tmp_path):
    starter = request.param
    starter_path = STARTERS_ROOT / starter
    result = subprocess.run(
        [
            "cookiecutter",
            str(starter_path),
            "--no-input",
            "--output-dir",
            str(tmp_path),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"cookiecutter failed for {starter}:\n{result.stderr}"
    )
    project_dirs = [d for d in tmp_path.iterdir() if d.is_dir()]
    assert len(project_dirs) == 1, f"Expected 1 generated dir, got: {project_dirs}"
    return starter, project_dirs[0]


def test_cornerstone_marker_exists(generated_project):
    _, project_path = generated_project
    assert (project_path / ".cornerstone").exists()


def test_cornerstone_marker_is_valid_json(generated_project):
    _, project_path = generated_project
    marker_path = project_path / ".cornerstone"
    marker = json.loads(marker_path.read_text())
    assert "starter" in marker
    assert "cornerstone_version" in marker
    assert "generated_at" in marker


def test_cornerstone_marker_starter_value(generated_project):
    starter, project_path = generated_project
    marker = json.loads((project_path / ".cornerstone").read_text())
    assert marker["starter"] == starter


def test_mcp_json_exists(generated_project):
    _, project_path = generated_project
    assert (project_path / ".mcp.json").exists()


def test_mcp_json_has_mode_runtime(generated_project):
    _, project_path = generated_project
    mcp = json.loads((project_path / ".mcp.json").read_text())
    servers = mcp.get("mcpServers", {})
    assert servers, "mcpServers is empty"
    for server_config in servers.values():
        args = server_config.get("args", [])
        for i, arg in enumerate(args):
            if arg == "--mode" and i + 1 < len(args) and args[i + 1] == "runtime":
                return
    raise AssertionError(f'["--mode", "runtime"] not found in any server args: {mcp}')


def test_mcp_json_has_envfile(generated_project):
    _, project_path = generated_project
    mcp = json.loads((project_path / ".mcp.json").read_text())
    servers = mcp.get("mcpServers", {})
    cornerstone = servers.get("cornerstone", {})
    assert "envFile" in cornerstone, (
        f'"envFile" key missing from cornerstone server: {cornerstone}'
    )


def test_mcp_json_no_plaintext_squit_key(generated_project):
    _, project_path = generated_project
    raw = (project_path / ".mcp.json").read_text()
    assert "SQUIT_API_KEY" not in raw, '"SQUIT_API_KEY" appears as a value in .mcp.json'


def _text_files(project_path):
    patterns = ["*.py", "*.md", "*.json", "*.yml", "*.sh", "*.txt"]
    for pattern in patterns:
        for f in project_path.rglob(pattern):
            if ".git" not in f.parts:
                yield f


def _read_safe(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _find_archetype_refs(project_path):
    needle = "{{cookiecutter.archetype}}"
    return [str(f) for f in _text_files(project_path) if needle in _read_safe(f)]


def test_no_archetype_variable_in_generated_files(generated_project):
    _, project_path = generated_project
    offenders = _find_archetype_refs(project_path)
    assert not offenders, "{cookiecutter.archetype} found in:\n" + "\n".join(offenders)
