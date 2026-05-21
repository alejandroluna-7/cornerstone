"""Drift prevention for starter configurations (ADR-0100 follow-up).

This test suite ensures that all starter templates with pre-commit configurations
maintain parity on critical quality gates, specifically verifying that mandatory
hooks (e.g., sonar-scanner and check-mermaid) are correctly configured.
"""

from __future__ import annotations

from pathlib import Path
import pytest
import yaml

REPO_ROOT = Path(__file__).parent.parent
STARTERS_ROOT = REPO_ROOT / "cornerstone" / "data" / "starters"
SLUG = "{{cookiecutter.project_slug}}"

# Starters that ship with pre-commit configurations
STARTERS_WITH_PRECOMMIT = ["base", "mcp", "api", "cli", "pipeline", "rtk"]


def _load_precommit_config(starter: str) -> dict:
    config_path = STARTERS_ROOT / starter / SLUG / ".pre-commit-config.yaml"
    assert (
        config_path.exists()
    ), f"Expected pre-commit config at {config_path} does not exist"
    content = config_path.read_text()
    return yaml.safe_load(content)


@pytest.mark.parametrize("starter", STARTERS_WITH_PRECOMMIT)
def test_precommit_has_sonar_scanner(starter: str) -> None:
    """Every starter pre-commit config must have the sonar-scanner hook with manual stage."""
    config = _load_precommit_config(starter)

    # Find the local repository section
    local_repo = None
    for repo in config.get("repos", []):
        if repo.get("repo") == "local":
            local_repo = repo
            break

    assert (
        local_repo is not None
    ), f"Starter '{starter}' pre-commit config is missing a 'repo: local' section"

    # Find the sonar-scanner hook
    sonar_hook = None
    for hook in local_repo.get("hooks", []):
        if hook.get("id") == "sonar-scanner":
            sonar_hook = hook
            break

    assert (
        sonar_hook is not None
    ), f"Starter '{starter}' is missing the mandatory 'sonar-scanner' hook under 'repo: local'"
    assert (
        sonar_hook.get("stages") == ["manual"]
    ), f"Starter '{starter}' sonar-scanner hook is not configured for 'stages: [manual]'."
    assert (
        sonar_hook.get("entry") == "sonar-scanner"
    ), f"Starter '{starter}' sonar-scanner hook has invalid entry point."


@pytest.mark.parametrize("starter", STARTERS_WITH_PRECOMMIT)
def test_precommit_has_check_mermaid(starter: str) -> None:
    """Every starter pre-commit config must have the check-mermaid hook."""
    config = _load_precommit_config(starter)

    local_repo = None
    for repo in config.get("repos", []):
        if repo.get("repo") == "local":
            local_repo = repo
            break

    assert (
        local_repo is not None
    ), f"Starter '{starter}' pre-commit config is missing a 'repo: local' section"

    mermaid_hook = None
    for hook in local_repo.get("hooks", []):
        if hook.get("id") == "check-mermaid":
            mermaid_hook = hook
            break

    assert (
        mermaid_hook is not None
    ), f"Starter '{starter}' is missing the mandatory 'check-mermaid' hook under 'repo: local'"
    assert (
        mermaid_hook.get("entry") == "cornerstone check-mermaid"
    ), f"Starter '{starter}' check-mermaid hook has invalid entry point."
