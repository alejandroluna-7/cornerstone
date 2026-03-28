#!/usr/bin/env python3
"""
Swarm E2E Evaluation Runner.
Spins up an ephemeral Cornerstone project, injects the E2E polyglot sandbox,
and triggers the autonomous AI Swarm to evaluate modernization capabilities.
"""

import argparse
import sys
import shutil
import subprocess
import tempfile
import time
from pathlib import Path


def _scaffold_sandbox(repo_root: Path, temp_dir: str, legacy_app_dir: Path) -> Path:
    print(f"[*] Setting up sterile evaluation sandbox in {temp_dir}...")
    try:
        # TODO(phase-5): Replace with `cornerstone new --starter base` once CLI routing is complete.
        subprocess.run(
            ["cookiecutter", str(repo_root), "--no-input", "--output-dir", temp_dir],
            check=True,
            capture_output=True,
        )
    except subprocess.CalledProcessError as e:
        print(
            f"Error executing cookiecutter:\nSTDERR: {e.stderr.decode()}\nSTDOUT: {e.stdout.decode()}"
        )
        sys.exit(1)

    project_dir = Path(temp_dir) / "my-project"
    print(f"[+] Project scaffolded at {project_dir}")

    target_legacy_dir = project_dir / "legacy_app"
    shutil.copytree(legacy_app_dir, target_legacy_dir)
    print(
        f"[+] Injected polyglot environment ({len(list(target_legacy_dir.rglob('*.*')))} files)"
    )
    return project_dir


def _invoke_swarm(project_dir: Path, objective_file: Path):
    print("[*] IGNITION: Triggering the AI Swarm...")
    objective_text = objective_file.read_text()
    cmd = ["claude", "-p", objective_text, "--permission-mode", "auto"]

    try:
        result = subprocess.run(cmd, cwd=project_dir, check=False)
        if result.returncode == 0:
            print("\n[+] Swarm phase completed successfully.")
        else:
            print("\n[-] Swarm exited with an error.")
    except FileNotFoundError:
        print("Error: 'claude' CLI not found on PATH. Is Claude Code installed?")
        sys.exit(1)


def _grade_swarm(project_dir: Path):
    print("\n[*] Grading Swarm Output...")
    try:
        subprocess.run(["import-linter"], cwd=project_dir, check=True)
        print("[+] Gate: Architecture constraint passed.")
        subprocess.run(
            ["python", "tools/check_adr_gate.py", "--skip-adr"],
            cwd=project_dir,
            check=True,
        )
        print("[+] Gate: ADR generation mock passed.")
        subprocess.run(["pytest", "tests/"], cwd=project_dir, check=True)
        print("[+] Gate: Business logic test suite passed.")
        print("\n🏆 E2E SWARM EVALUATION PASSED!")
    except subprocess.CalledProcessError as e:
        print(
            f"\n[-] Grading Failed: The swarm did not satisfy all constraints. CI exited with {e.returncode}"
        )


def _scaffold_project(repo_root: Path, temp_dir: str) -> None:
    try:
        # TODO(phase-5): Replace with `cornerstone new --starter base` once CLI routing is complete.
        subprocess.run(
            ["cookiecutter", str(repo_root), "--no-input", "--output-dir", temp_dir],
            check=True,
            capture_output=True,
        )
    except subprocess.CalledProcessError as e:
        print(
            f"Error executing cookiecutter:\nSTDERR: {e.stderr.decode()}\nSTDOUT: {e.stdout.decode()}"
        )
        sys.exit(1)


def _init_git_repo(project_dir: Path) -> None:
    try:
        subprocess.run(
            ["git", "init"], cwd=project_dir, check=True, capture_output=True
        )
        subprocess.run(
            ["git", "add", "."], cwd=project_dir, check=True, capture_output=True
        )
        subprocess.run(
            ["git", "commit", "-m", "Initial baseline"],
            cwd=project_dir,
            check=True,
            capture_output=True,
        )
    except subprocess.CalledProcessError as e:
        print(
            f"Error initializing git environment:\n{e.stderr.decode() if e.stderr else str(e)}"
        )
        sys.exit(1)


def _get_swarm_command(model: str, objective_file: Path) -> tuple[str, list[str]]:
    if model == "claude":
        cli_cmd_str = (
            'claude -p "$(cat legacy_app/objective.md)" --permission-mode auto'
        )
        cmd = ["claude", "-p", objective_file.read_text(), "--permission-mode", "auto"]
    else:
        cli_cmd_str = 'gemini prompt "$(cat legacy_app/objective.md)"'
        cmd = ["gemini", "prompt", objective_file.read_text()]
    return cli_cmd_str, cmd


def _grade_swarm_output(project_dir: Path, model: str, elapsed_time: float) -> None:
    print("\n[*] Grading Swarm Output...")
    try:
        # Stage changes for check_adr_gate to detect diff
        subprocess.run(
            ["git", "add", "."], cwd=project_dir, check=True, capture_output=True
        )

        new_files_proc = subprocess.run(  # pylint: disable=subprocess-run-check
            ["git", "diff", "--name-only", "--diff-filter=A", "HEAD"],
            cwd=project_dir,
            capture_output=True,
            text=True,
        )
        new_files = new_files_proc.stdout.strip().replace("\n", " ")

        # Evaluate CI conditions inside the sandbox
        subprocess.run(["import-linter"], cwd=project_dir, check=True)
        print("[+] Gate: Architecture constraint passed.")

        # Piping git diff into python tools/check_adr_gate.py
        with subprocess.Popen(
            ["git", "diff", "--name-only", "HEAD"],
            cwd=project_dir,
            stdout=subprocess.PIPE,
        ) as diff_proc:
            subprocess.run(
                [
                    "python",
                    "tools/check_adr_gate.py",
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
            if diff_proc.returncode != 0:
                raise subprocess.CalledProcessError(diff_proc.returncode, "git diff")
        print("[+] Gate: ADR generation passed.")

        subprocess.run(["pytest", "tests/"], cwd=project_dir, check=True)
        print("[+] Gate: Business logic test suite passed.")
        print(f"\n🏆 E2E SWARM EVALUATION PASSED! ({model} | {elapsed_time:.2f}s)")
    except subprocess.CalledProcessError as e:
        print(
            f"\n[-] Grading Failed: The swarm did not satisfy all constraints. CI exited with {e.returncode}"
        )


def run_evaluation(legacy_app_path: str, dry_run: bool, model: str) -> None:  # pylint: disable=too-many-locals
    # Locate paths
    repo_root = Path(__file__).resolve().parent.parent
    legacy_app_dir = repo_root / legacy_app_path

    if not legacy_app_dir.exists():
        print(f"Error: Sandbox data not found at {legacy_app_dir}")
        sys.exit(1)

    temp_dir = tempfile.mkdtemp(prefix="swarm_eval_")
    print(f"[*] Setting up sterile evaluation sandbox in {temp_dir}...")

    # Scaffold the project using cookiecutter
    _scaffold_project(repo_root, temp_dir)

    project_dir = Path(temp_dir) / "my-project"
    print(f"[+] Project scaffolded at {project_dir}")

    # Inject polyglot sandbox payload
    target_legacy_dir = project_dir / "legacy_app"
    shutil.copytree(legacy_app_dir, target_legacy_dir)
    print(
        f"[+] Injected polyglot environment ({len(list(target_legacy_dir.rglob('*.*')))} files)"
    )

    objective_file = target_legacy_dir / "objective.md"

    # Git init block to track ADR creation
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
            print(
                f"\n[+] Swarm phase completed successfully in {elapsed_time:.2f} seconds."
            )
        else:
            print(f"\n[-] Swarm exited with an error after {elapsed_time:.2f} seconds.")
    except FileNotFoundError:
        print(
            f"Error: '{cmd[0]}' CLI not found on PATH. Please ensure the model CLI is installed."
        )
        sys.exit(1)

    # Grade Phase
    _grade_swarm_output(project_dir, model, elapsed_time)


def main():
    """Main execution entry point."""
    parser = argparse.ArgumentParser(
        description="Run the Polyglot E2E Swarm Evaluation Sandbox"
    )
    parser.add_argument(
        "--legacy-app-path",
        type=str,
        default="tests/e2e_swarm/legacy_app",
        help="Path to the legacy app sandbox",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Scaffold environment but do not invoke the LLM Swarm",
    )
    parser.add_argument(
        "--model",
        type=str,
        choices=["claude", "gemini"],
        default="claude",
        help="LLM model to evaluate",
    )
    args = parser.parse_args()

    run_evaluation(args.legacy_app_path, args.dry_run, args.model)


if __name__ == "__main__":
    main()
