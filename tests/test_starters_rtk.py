"""RTK wiring verification tests (ADR-0058 §5).

Scope: structural wiring tests — verifies that:
  - All 7 starters scaffold without error (default mode, enable_rtk=true by default)
  - The rtk block appears in .cornerstone for starters with post_gen hooks by default
  - The AGENTS.md RTK section renders by default (starters with AGENTS.md)
  - tools/rtk/filters/ scaffold exists in base by default
  - When enable_rtk=false is passed explicitly, all RTK artifacts are absent

Token comparison note: these tests measure the presence and structure of RTK wiring,
not actual LLM token counts. Real token measurement requires a live RTK binary
(--method local/cargo) and is deferred to a separate benchmark suite.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parent.parent
STARTERS_ROOT = REPO_ROOT / "cornerstone" / "data" / "starters"

ALL_STARTERS = ["base", "api", "cli", "mcp", "pipeline", "archaeology", "agents"]
HOOK_STARTERS = ["base", "api", "cli", "mcp", "pipeline"]  # have post_gen hooks

# archaeology has a pre-existing Jinja2 parse error in its CI YAML template
# (${{ github.event... }} conflicts with Jinja2 delimiters) — unrelated to RTK.
# Scaffolding tests for archaeology are marked as expected failures.
KNOWN_BROKEN_SCAFFOLD = {"archaeology"}


def _scaffold(starter: str, tmp_path: Path, extra_vars: dict | None = None) -> Path:
    import shutil

    starter_dir = STARTERS_ROOT / starter

    if extra_vars and any(isinstance(v, bool) for v in extra_vars.values()):
        # CLI string "false" is truthy in Jinja2 — patch a temp cookiecutter.json
        # so boolean overrides are seen as actual Python False by the template.
        temp_src = tmp_path / f"_src_{starter}"
        shutil.copytree(starter_dir, temp_src)
        cj = temp_src / "cookiecutter.json"
        data = json.loads(cj.read_text())
        for k, v in extra_vars.items():
            if isinstance(v, bool):
                data[k] = v
        cj.write_text(json.dumps(data, indent=4))
        starter_dir = temp_src
        extra_vars = {k: v for k, v in extra_vars.items() if not isinstance(v, bool)}

    cmd = [
        "cookiecutter",
        str(starter_dir),
        "--no-input",
        "--output-dir",
        str(tmp_path),
    ]
    if extra_vars:
        for k, v in extra_vars.items():
            cmd.append(f"{k}={v}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert (
        result.returncode == 0
    ), f"cookiecutter failed for '{starter}':\n{result.stderr}"
    dirs = [
        d for d in tmp_path.iterdir() if d.is_dir() and not d.name.startswith("_src_")
    ]
    assert len(dirs) == 1, f"Expected 1 generated dir for {starter}, got: {dirs}"
    return dirs[0]


# ---------------------------------------------------------------------------
# All starters scaffold without error (base mode)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("starter", ALL_STARTERS)
def test_all_starters_scaffold_without_error(starter, tmp_path):
    """All 7 starters must scaffold cleanly with default vars (enable_rtk=true)."""
    if starter in KNOWN_BROKEN_SCAFFOLD:
        pytest.xfail(
            f"Starter '{starter}' has known pre-existing scaffold failure (Jinja2/CI YAML)"
        )
    project_dir = _scaffold(starter, tmp_path)
    assert project_dir.exists()


@pytest.mark.parametrize("starter", ALL_STARTERS)
def test_cornerstone_marker_exists_for_all_starters(starter, tmp_path):
    if starter in KNOWN_BROKEN_SCAFFOLD:
        pytest.xfail(f"Starter '{starter}' has known pre-existing scaffold failure")
    project_dir = _scaffold(starter, tmp_path)
    assert (
        project_dir / ".cornerstone"
    ).exists(), f".cornerstone missing from {starter} starter"


# ---------------------------------------------------------------------------
# RTK block absent when explicitly disabled (enable_rtk=false)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("starter", HOOK_STARTERS)
def test_no_rtk_block_when_disabled(starter, tmp_path):
    """Explicit enable_rtk=false must NOT include rtk block in .cornerstone."""
    project_dir = _scaffold(starter, tmp_path, extra_vars={"enable_rtk": False})
    marker = json.loads((project_dir / ".cornerstone").read_text())
    assert (
        "rtk" not in marker
    ), f"rtk block unexpectedly present in {starter} .cornerstone with enable_rtk=false"


# ---------------------------------------------------------------------------
# RTK block present in updated mode (enable_rtk=true)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("starter", HOOK_STARTERS)
def test_rtk_block_written_when_enabled(starter, tmp_path):
    """When enable_rtk=true, .cornerstone must contain an rtk block."""
    project_dir = _scaffold(starter, tmp_path, extra_vars={"enable_rtk": "true"})
    marker = json.loads((project_dir / ".cornerstone").read_text())
    assert (
        "rtk" in marker
    ), f"rtk block missing from {starter} .cornerstone with enable_rtk=true"


@pytest.mark.parametrize("starter", HOOK_STARTERS)
def test_rtk_block_structure(starter, tmp_path):
    """The rtk block must have the fields defined in ADR-0058 §2."""
    project_dir = _scaffold(starter, tmp_path, extra_vars={"enable_rtk": "true"})
    marker = json.loads((project_dir / ".cornerstone").read_text())
    rtk = marker["rtk"]
    assert "enabled" in rtk
    assert "scope" in rtk
    assert "pinned_version" in rtk
    assert "install_dest" in rtk
    assert (
        rtk["enabled"] is False
    ), "RTK must be disabled by default (explicit opt-in required)"
    assert rtk["scope"] == "project"


# ---------------------------------------------------------------------------
# AGENTS.md RTK section renders when enable_rtk=true
# ---------------------------------------------------------------------------


def _find_agents_md(project_dir: Path) -> Path | None:
    agents_md = project_dir / "AGENTS.md"
    if agents_md.exists():
        return agents_md
    return None


@pytest.mark.parametrize("starter", ALL_STARTERS)
def test_agents_md_rtk_section_absent_when_disabled(starter, tmp_path):
    """Explicit enable_rtk=false: AGENTS.md must NOT contain the RTK section."""
    if starter in KNOWN_BROKEN_SCAFFOLD:
        pytest.xfail(f"Starter '{starter}' has known pre-existing scaffold failure")
    project_dir = _scaffold(starter, tmp_path, extra_vars={"enable_rtk": False})
    agents_md = _find_agents_md(project_dir)
    if agents_md is None:
        pytest.skip(f"No AGENTS.md in {starter} starter")
    content = agents_md.read_text(encoding="utf-8")
    assert (
        "Token Optimisation (RTK)" not in content
    ), f"RTK section should not render in {starter} AGENTS.md when enable_rtk=false"


@pytest.mark.parametrize("starter", ALL_STARTERS)
def test_agents_md_rtk_section_present_when_enabled(starter, tmp_path):
    """When enable_rtk=true, AGENTS.md must contain the RTK section."""
    if starter in KNOWN_BROKEN_SCAFFOLD:
        pytest.xfail(f"Starter '{starter}' has known pre-existing scaffold failure")
    project_dir = _scaffold(starter, tmp_path, extra_vars={"enable_rtk": "true"})
    agents_md = _find_agents_md(project_dir)
    if agents_md is None:
        pytest.skip(f"No AGENTS.md in {starter} starter")
    content = agents_md.read_text(encoding="utf-8")
    assert (
        "Token Optimisation (RTK)" in content
    ), f"RTK section missing from {starter} AGENTS.md with enable_rtk=true"
    assert (
        "activate_rtk.sh" in content
    ), f"activate_rtk.sh reference missing from {starter} AGENTS.md with enable_rtk=true"


# ---------------------------------------------------------------------------
# Base starter: tools/rtk/filters scaffold
# ---------------------------------------------------------------------------


def test_base_starter_rtk_filters_absent_when_disabled(tmp_path):
    """Explicit enable_rtk=false: tools/rtk/ must NOT exist in base starter."""
    project_dir = _scaffold("base", tmp_path, extra_vars={"enable_rtk": False})
    rtk_dir = project_dir / "tools" / "rtk"
    assert not rtk_dir.exists(), "tools/rtk/ should not exist when enable_rtk=false"


def test_base_starter_rtk_filters_present_when_enabled(tmp_path):
    """When enable_rtk=true, tools/rtk/filters/ must exist in base starter (ADR-0058 §6)."""
    project_dir = _scaffold("base", tmp_path, extra_vars={"enable_rtk": "true"})
    rtk_dir = project_dir / "tools" / "rtk" / "filters"
    assert (
        rtk_dir.exists()
    ), "tools/rtk/filters/ missing from base starter with enable_rtk=true"
    assert (rtk_dir / "README.md").exists(), "tools/rtk/filters/README.md missing"


# ---------------------------------------------------------------------------
# Comparison: base (default) vs updated (enable_rtk=true) marker diff
# ---------------------------------------------------------------------------


def test_rtk_block_is_the_only_marker_diff_for_base(tmp_path):
    """enable_rtk=false removes exactly 'rtk' key from .cornerstone — no other keys change."""
    disabled_dir = tmp_path / "disabled"
    enabled_dir = tmp_path / "enabled"
    disabled_dir.mkdir()
    enabled_dir.mkdir()

    disabled_project = _scaffold("base", disabled_dir, extra_vars={"enable_rtk": False})
    enabled_project = _scaffold("base", enabled_dir)  # default is now true

    disabled_marker = json.loads((disabled_project / ".cornerstone").read_text())
    enabled_marker = json.loads((enabled_project / ".cornerstone").read_text())

    added_keys = set(enabled_marker) - set(disabled_marker)
    assert added_keys == {
        "rtk"
    }, f"Expected only 'rtk' key added by default; got extra keys: {added_keys}"
    removed_keys = set(disabled_marker) - set(enabled_marker)
    assert not removed_keys, f"Keys unexpectedly removed: {removed_keys}"
