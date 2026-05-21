"""Mermaid diagram syntax validator (ADR-0084).

Validates standalone .mermaid files for common syntax issues.
Optionally delegates to @mermaid-js/mermaid-cli for full parse validation.
"""

from __future__ import annotations

import contextlib
import os
import subprocess  # nosec B404  # NOSONAR: mmdc validation requires subprocess; no Python API available
import sys


def _check_file(file_path: str) -> list[str]:
    with open(file_path, encoding="utf-8") as f:
        content = f.read()
    errors: list[str] = []
    if "\\n" in content:
        errors.append(
            "Literal '\\\\n' found. Use '<br/>' for line breaks in Mermaid labels."
        )
    if "`" in content:
        errors.append(
            "Backticks '`' found. These can break many Mermaid parsers. Use quotes or HTML entities."
        )
    return errors


def _validate_with_mmdc(file_path: str) -> list[str]:
    """Optional full validation using @mermaid-js/mermaid-cli (mmdc)."""
    output_file = file_path + ".tmp.svg"
    with contextlib.suppress(OSError):  # mmdc may not be installed; treat as optional
        result = subprocess.run(  # nosec B603,B607  # NOSONAR: shell=False+list form, no injection risk
            [
                "npx",
                "-p",
                "@mermaid-js/mermaid-cli",
                "mmdc",
                "-i",
                file_path,
                "-o",
                output_file,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if os.path.exists(output_file):
            os.remove(output_file)
        if result.returncode != 0:
            return [f"Mermaid CLI validation failed:\n{result.stderr}"]
    return []


def _find_mermaid_files() -> list[str]:
    found: list[str] = []
    for root, _, files in os.walk("."):
        for fname in files:
            if fname.endswith(".mermaid"):
                found.append(os.path.join(root, fname))
    return found


def main(files: list[str] | None = None, full: bool = False) -> int:
    files_to_check = files if files else _find_mermaid_files()
    success = True
    for fp in files_to_check:
        print(f"Checking {fp}...", end=" ", flush=True)
        errors = _check_file(fp)
        if full:
            errors.extend(_validate_with_mmdc(fp))
        if errors:
            print("FAILED")
            for err in errors:
                print(f"  - {err}")
            success = False
        else:
            print("OK")
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
