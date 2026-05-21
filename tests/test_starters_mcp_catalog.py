"""Tests for mcp-catalog.yaml generation in the MCP starter (ADR-0063, issue #88)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

STARTERS_DIR = Path(__file__).parent.parent / "cornerstone" / "data" / "starters"
MCP_STARTER = STARTERS_DIR / "mcp"


def _scaffold(tmp_path: Path, extra_vars: dict | None = None) -> Path:
    extra_vars = extra_vars or {}
    starter_dir = MCP_STARTER

    # Boolean vars must be patched directly into cookiecutter.json
    bool_vars = {k: v for k, v in extra_vars.items() if isinstance(v, bool)}
    if bool_vars:
        import json
        import tempfile

        temp_src = Path(tempfile.mkdtemp(prefix="_src_mcp_", dir=tmp_path))
        shutil.copytree(MCP_STARTER, temp_src / "mcp", dirs_exist_ok=True)
        cj = temp_src / "mcp" / "cookiecutter.json"
        data = json.loads(cj.read_text())
        for k, v in bool_vars.items():
            data[k] = v
        cj.write_text(json.dumps(data, indent=4))
        starter_dir = temp_src / "mcp"
        extra_vars = {k: v for k, v in extra_vars.items() if not isinstance(v, bool)}

    cmd = [
        "cookiecutter",
        str(starter_dir),
        "--no-input",
        "--output-dir",
        str(tmp_path),
    ]
    for k, v in extra_vars.items():
        cmd.append(f"{k}={v}")

    result = subprocess.run(cmd, capture_output=True, text=True)
    assert result.returncode == 0, f"MCP scaffold failed:\n{result.stderr}"

    dirs = [
        d for d in tmp_path.iterdir() if d.is_dir() and not d.name.startswith("_src_")
    ]
    assert dirs, "No output directory generated"
    return dirs[0]


@pytest.mark.slow
def test_mcp_catalog_yaml_generated(tmp_path):
    project = _scaffold(tmp_path)
    assert (project / "mcp-catalog.yaml").exists()


@pytest.mark.slow
def test_mcp_catalog_yaml_is_valid_yaml(tmp_path):
    project = _scaffold(tmp_path)
    content = (project / "mcp-catalog.yaml").read_text()
    data = yaml.safe_load(content)
    assert isinstance(data, dict)


@pytest.mark.slow
def test_mcp_catalog_required_keys(tmp_path):
    project = _scaffold(tmp_path)
    data = yaml.safe_load((project / "mcp-catalog.yaml").read_text())
    for key in (
        "name",
        "owner",
        "repo",
        "description",
        "security_audit",
        "cloud_run",
        "route",
        "tools_allowlist",
        "rbac",
    ):
        assert key in data, f"Missing key: {key}"


@pytest.mark.slow
def test_mcp_catalog_security_audit_pending(tmp_path):
    project = _scaffold(tmp_path)
    data = yaml.safe_load((project / "mcp-catalog.yaml").read_text())
    assert data["security_audit"]["status"] == "pending"


@pytest.mark.slow
def test_mcp_catalog_tools_allowlist_empty_by_default(tmp_path):
    project = _scaffold(tmp_path)
    data = yaml.safe_load((project / "mcp-catalog.yaml").read_text())
    assert data["tools_allowlist"] == []


@pytest.mark.slow
def test_mcp_catalog_route_defaults_to_project_slug(tmp_path):
    project = _scaffold(tmp_path, {"project_name": "My Test MCP"})
    data = yaml.safe_load((project / "mcp-catalog.yaml").read_text())
    assert data["route"] == "my-test-mcp"


@pytest.mark.slow
def test_mcp_catalog_gateway_route_override(tmp_path):
    project = _scaffold(
        tmp_path, {"project_name": "My Test MCP", "gateway_route": "custom-route"}
    )
    data = yaml.safe_load((project / "mcp-catalog.yaml").read_text())
    assert data["route"] == "custom-route"


@pytest.mark.slow
def test_mcp_catalog_cloud_run_region_default(tmp_path):
    project = _scaffold(tmp_path)
    data = yaml.safe_load((project / "mcp-catalog.yaml").read_text())
    assert data["cloud_run"]["region"] == "us-central1"


@pytest.mark.slow
def test_mcp_catalog_rbac_reader_deacero(tmp_path):
    project = _scaffold(tmp_path)
    data = yaml.safe_load((project / "mcp-catalog.yaml").read_text())
    assert "@deacero.com" in data["rbac"]["reader"]


@pytest.mark.slow
def test_cookiecutter_json_has_crisol_vars(tmp_path):
    import json

    data = json.loads((MCP_STARTER / "cookiecutter.json").read_text())
    for var in (
        "crisol_gateway_url",
        "crisol_gateway_repo",
        "cloud_run_project",
        "cloud_run_region",
        "cloud_run_service_name",
        "gateway_route",
    ):
        assert var in data, f"Missing cookiecutter var: {var}"
