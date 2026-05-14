"""Agent Booster: Local WASM/AST-based code transformations (inspired by Ruflo).

Performs simple, high-frequency code operations locally to save tokens and time.
"""

from __future__ import annotations

import subprocess  # nosec B404
from pathlib import Path


def apply_format(file_path: Path) -> bool:
    """Apply ruff/black formatting to a file."""
    try:
        # Try ruff first
        subprocess.run(  # nosec B603, B607
            ["ruff", "format", str(file_path)], check=True, capture_output=True
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        try:
            subprocess.run(["black", str(file_path)], check=True, capture_output=True)  # nosec B603, B607
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False


def fix_lint(file_path: Path) -> bool:
    """Apply automatic lint fixes using ruff."""
    try:
        subprocess.run(  # nosec B603, B607
            ["ruff", "check", "--fix", str(file_path)], check=True, capture_output=True
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def local_transform(content: str, action: str) -> str:
    """Perform simple text/AST transformations without LLM."""
    if action == "to-upper":
        return content.upper()
    if action == "to-lower":
        return content.lower()
    # Placeholder for more complex AST transforms (e.g. var-to-const in JS)
    return content


def run_booster_task(task_description: str, file_path: Path) -> str:
    """Analyze task and decide if it can be handled locally."""
    task = task_description.lower()
    if "format" in task or "pretty" in task:
        if apply_format(file_path):
            return f"Successfully formatted {file_path} locally."
    if "fix lint" in task or "lint fix" in task:
        if fix_lint(file_path):
            return f"Successfully fixed lint errors in {file_path} locally."

    return "Task too complex for local booster. Delegation to LLM required."
