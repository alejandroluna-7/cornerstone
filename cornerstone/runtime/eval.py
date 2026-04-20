"""Runtime: swarm evaluation runner — absorbed from tools/run_swarm_eval.py (ADR-0026 Phase 5)."""
# pylint: disable=unused-argument

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def _scaffold_project(temp_dir: str) -> None:
    """Scaffold a base project using the cornerstone CLI."""
    try:
        subprocess.run(
            ["cornerstone", "--mode", "factory", "new"],
            check=True,
            capture_output=True,
            env={"CORNERSTONE_PROJECT_NAME": "my-project"},
        )
    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode() if e.stderr else str(e)
        print(f"Error scaffolding project:\n{stderr}")
        sys.exit(1)


def _scaffold_via_cookiecutter(repo_root: Path, temp_dir: str) -> None:
    """Fallback: scaffold using cookiecutter directly."""
    try:
        subprocess.run(
            ["cookiecutter", str(repo_root), "--no-input", "--output-dir", temp_dir],
            check=True,
            capture_output=True,
        )
    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode() if e.stderr else str(e)
        print(f"Error executing cookiecutter:\n{stderr}")
        sys.exit(1)


def _init_git_repo(project_dir: Path) -> None:
    try:
        for cmd in [
            ["git", "init"],
            ["git", "add", "."],
            ["git", "commit", "-m", "Initial baseline"],
        ]:
            subprocess.run(cmd, cwd=project_dir, check=True, capture_output=True)
    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode() if e.stderr else str(e)
        print(f"Error initializing git:\n{stderr}")
        sys.exit(1)


def _get_swarm_command(model: str, objective_file: Path) -> tuple[str, list[str]]:
    from cornerstone.context import get_llm_config

    # Explicit model arg overrides config (empty string means "use config")
    if model:
        provider = model
    else:
        provider, _, _ = get_llm_config()

    if provider == "claude" or not provider:
        cli_str = 'claude -p "$(cat legacy_app/objective.md)" --permission-mode auto'
        cmd = ["claude", "-p", objective_file.read_text(), "--permission-mode", "auto"]
    else:
        cli_str = 'gemini prompt "$(cat legacy_app/objective.md)"'
        cmd = ["gemini", "prompt", objective_file.read_text()]
    return cli_str, cmd


def _grade_swarm_output(project_dir: Path, model: str, elapsed_time: float) -> None:
    print("\n[*] Grading Swarm Output...")
    try:
        subprocess.run(
            ["git", "add", "."], cwd=project_dir, check=True, capture_output=True
        )

        new_files_proc = subprocess.run(
            ["git", "diff", "--name-only", "--diff-filter=A", "HEAD"],
            cwd=project_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        new_files = new_files_proc.stdout.strip().replace("\n", " ")

        subprocess.run(["import-linter"], cwd=project_dir, check=True)
        print("[+] Gate: Architecture constraint passed.")

        with subprocess.Popen(
            ["git", "diff", "--name-only", "HEAD"],
            cwd=project_dir,
            stdout=subprocess.PIPE,
        ) as diff_proc:
            subprocess.run(
                [
                    "cornerstone",
                    "--mode",
                    "runtime",
                    "adr-gate",
                    "--commit-message",
                    "Swarm execution",
                    "--new-files",
                    new_files,
                ],
                cwd=project_dir,
                stdin=diff_proc.stdout,
                check=True,
            )
            diff_proc.wait()
        print("[+] Gate: ADR generation passed.")

        subprocess.run(["pytest", "tests/"], cwd=project_dir, check=True)
        print(
            f"[+] Gate: Tests passed.\n🏆 E2E SWARM EVALUATION PASSED! ({model} | {elapsed_time:.2f}s)"
        )
    except subprocess.CalledProcessError as e:
        print(f"\n[-] Grading Failed: CI exited with {e.returncode}")


def run_evaluation(legacy_app_path: str, dry_run: bool, model: str) -> None:
    """Run the Polyglot E2E Swarm Evaluation Sandbox."""
    repo_root = Path(__file__).resolve().parent.parent.parent
    legacy_app_dir = repo_root / legacy_app_path

    if not legacy_app_dir.exists():
        print(f"Error: Sandbox data not found at {legacy_app_dir}")
        sys.exit(1)

    temp_dir = tempfile.mkdtemp(prefix="swarm_eval_")
    print(f"[*] Setting up sterile evaluation sandbox in {temp_dir}...")

    _scaffold_via_cookiecutter(repo_root, temp_dir)

    project_dir = Path(temp_dir) / "my-project"
    print(f"[+] Project scaffolded at {project_dir}")

    target_legacy_dir = project_dir / "legacy_app"
    shutil.copytree(legacy_app_dir, target_legacy_dir)
    print(
        f"[+] Injected polyglot environment ({len(list(target_legacy_dir.rglob('*.*')))} files)"
    )

    objective_file = target_legacy_dir / "objective.md"
    _init_git_repo(project_dir)

    cli_cmd_str, cmd = _get_swarm_command(model, objective_file)

    if dry_run:
        print("[*] Dry-run enabled. The Swarm will not be invoked.")
        print(f"[*] To manually evaluate, cd into {project_dir} and run:")
        print(f"    {cli_cmd_str}")
        return

    print(f"[*] IGNITION: Triggering the AI Swarm ({model})...")
    start_time = time.time()

    try:
        result = subprocess.run(cmd, cwd=project_dir, check=False)
        elapsed_time = time.time() - start_time
        if result.returncode == 0:
            print(f"\n[+] Swarm phase completed successfully in {elapsed_time:.2f}s.")
        else:
            print(f"\n[-] Swarm exited with an error after {elapsed_time:.2f}s.")
    except FileNotFoundError:
        print(f"Error: '{cmd[0]}' CLI not found on PATH.")
        sys.exit(1)

    _grade_swarm_output(project_dir, model, elapsed_time)
