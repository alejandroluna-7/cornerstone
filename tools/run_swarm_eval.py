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
from pathlib import Path


def _scaffold_sandbox(repo_root: Path, temp_dir: str, legacy_app_dir: Path) -> Path:
    print(f"[*] Setting up sterile evaluation sandbox in {temp_dir}...")
    try:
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
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    legacy_app_dir = repo_root / args.legacy_app_path

    if not legacy_app_dir.exists():
        print(f"Error: Sandbox data not found at {legacy_app_dir}")
        sys.exit(1)

    with tempfile.TemporaryDirectory() as temp_dir:
        project_dir = _scaffold_sandbox(repo_root, temp_dir, legacy_app_dir)
        objective_file = project_dir / "legacy_app" / "objective.md"

        if args.dry_run:
            print("[*] Dry-run enabled. The Swarm will not be invoked.")
            print(f"[*] To manually evaluate, cd into {project_dir} and run:")
            print(
                '    claude -p "$(cat legacy_app/objective.md)" --permission-mode auto'
            )
        else:
            _invoke_swarm(project_dir, objective_file)
            _grade_swarm(project_dir)


if __name__ == "__main__":
    main()
