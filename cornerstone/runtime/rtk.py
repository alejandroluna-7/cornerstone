"""RTK (Rust Token Killer) runtime integration (Issue #68)."""

import subprocess
import sys
from pathlib import Path


def run_rtk_init(is_global: bool = False) -> int:
    """
    Initialize RTK configuration.
    RTK (Rust Token Killer) is a high-performance CLI proxy that filters
    and compresses command outputs to reduce LLM token usage.
    """
    print(f"Initializing RTK (global={is_global})...")

    # Check if rtk is installed
    try:
        subprocess.run(["rtk", "--version"], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("Error: RTK is not installed or not in PATH.")
        print("Please install RTK first: https://github.com/rtk-ai/rtk")
        return 1

    cmd = ["rtk", "init"]
    if is_global:
        cmd.append("-g")

    try:
        # We use check=True to raise an exception on non-zero exit codes
        subprocess.run(cmd, check=True)
        print("RTK initialized successfully.")
        return 0
    except subprocess.CalledProcessError as e:
        print(f"Error initializing RTK: {e}")
        return e.returncode
    except Exception as e:
        print(f"Unexpected error initializing RTK: {e}")
        return 1
