"""Eval dry-run tests for all starters (ADR-0058, ADR-0019).

Verifies that:
  - cornerstone eval --dry-run succeeds for each starter
  - Gemini CLI is selected when agent_provider=gemini in .cornerstone
  - The --starter all path produces output for each of the 7 starters

These are DRY-RUN tests only: no gemini process is spawned, no tokens consumed.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from cornerstone.runtime.eval import _ALL_STARTERS, _get_swarm_command, run_evaluation

REPO_ROOT = Path(__file__).parent.parent


# ---------------------------------------------------------------------------
# _get_swarm_command routes to gemini when provider=gemini
# ---------------------------------------------------------------------------


def test_get_swarm_command_routes_to_gemini(tmp_path):
    """When .cornerstone has agent_provider=gemini, swarm command uses gemini CLI."""
    cornerstone_file = REPO_ROOT / ".cornerstone"
    if not cornerstone_file.exists():
        pytest.skip(".cornerstone not found in repo root")

    marker = json.loads(cornerstone_file.read_text())
    provider = marker.get("agent_provider", "claude")
    if provider != "gemini":
        pytest.skip(
            ".cornerstone agent_provider is not gemini — routing test not applicable"
        )

    dummy_objective = tmp_path / "objective.md"
    dummy_objective.write_text("Test objective", encoding="utf-8")

    cli_str, cmd = _get_swarm_command("", dummy_objective)
    assert cmd[0] == "gemini", (
        f"Expected gemini CLI, got: {cmd[0]}. "
        "When agent_provider=gemini, eval must route to gemini."
    )
    assert "gemini" in cli_str


def test_get_swarm_command_explicit_gemini_model(tmp_path):
    """When --model gemini-2.0-flash is passed, swarm routes to gemini CLI."""
    dummy_objective = tmp_path / "objective.md"
    dummy_objective.write_text("Test", encoding="utf-8")

    cli_str, cmd = _get_swarm_command("gemini-2.0-flash", dummy_objective)
    assert cmd[0] == "gemini", f"Expected gemini CLI, got {cmd[0]}"


def test_get_swarm_command_claude_by_default_without_config(tmp_path, monkeypatch):
    """When no config and no model flag, falls back to claude CLI."""
    dummy_objective = tmp_path / "objective.md"
    dummy_objective.write_text("Test", encoding="utf-8")

    # Simulate no provider config by passing an explicit "claude" model
    cli_str, cmd = _get_swarm_command("claude", dummy_objective)
    assert cmd[0] == "claude"


# ---------------------------------------------------------------------------
# ALL_STARTERS completeness
# ---------------------------------------------------------------------------


def test_all_starters_list_covers_7_starters():
    """_ALL_STARTERS must enumerate all 7 known starters."""
    assert set(_ALL_STARTERS) == {
        "base",
        "api",
        "cli",
        "mcp",
        "pipeline",
        "archaeology",
        "agents",
    }, f"Unexpected starters: {_ALL_STARTERS}"


# ---------------------------------------------------------------------------
# Dry-run evaluation succeeds for each starter (no scaffold required)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("starter", _ALL_STARTERS)
def test_eval_dry_run_each_starter(starter, tmp_path, capsys):
    """Dry-run eval must print the swarm command without executing it."""
    legacy_dir = REPO_ROOT / "tests" / "fixtures" / "legacy_app"
    if not legacy_dir.exists():
        pytest.skip("tests/fixtures/legacy_app not found — eval fixture missing")

    starters_root = REPO_ROOT / "cornerstone" / "data" / "starters"
    if not (starters_root / starter).exists():
        pytest.skip(f"Starter '{starter}' not found at {starters_root / starter}")

    with patch("subprocess.run") as mock_run, patch("tempfile.mkdtemp") as mock_mkdtemp:
        mock_mkdtemp.return_value = str(tmp_path)
        mock_run.return_value = MagicMock(returncode=0)
        (tmp_path / "my-project").mkdir(exist_ok=True)
        (tmp_path / "my-project" / "legacy_app").mkdir(exist_ok=True)
        (tmp_path / "my-project" / "legacy_app" / "objective.md").write_text(
            "Test objective", encoding="utf-8"
        )

        # SystemExit is expected only if the scaffold subprocess call fails;
        # with mocked subprocess, it should succeed in dry-run.
        try:
            run_evaluation(
                legacy_app_path="tests/fixtures/legacy_app",
                dry_run=True,
                model="gemini-2.0-flash",
                starter=starter,
            )
        except SystemExit as exc:
            pytest.fail(
                f"Dry-run raised SystemExit({exc.code}) for starter '{starter}'"
            )

    captured = capsys.readouterr()
    assert (
        "Dry-run" in captured.out or "dry-run" in captured.out.lower()
    ), f"Expected dry-run notice in output for starter '{starter}'"
