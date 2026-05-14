#!/usr/bin/env python3
import sys
import os
import re
import subprocess
import argparse


def check_file(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    errors = []

    # 1. Check for literal \n in labels (should use <br/>)
    if re.search(r'\[".*\\n.*"\]', content) or re.search(r"\(.*\\n.*\)", content):
        # This is a bit complex due to different node shapes, but let's look for common ones
        if "\\n" in content:
            # Check if it's inside a label
            # We already fixed them, so let's be strict
            errors.append(
                "Literal '\\n' found. Use '<br/>' for line breaks in Mermaid labels."
            )

    # 2. Check for unescaped special characters in labels
    # This is hard to do perfectly with regex, but we can look for obvious unquoted labels with pipes or brackets
    # Actually, let's check for pipes | inside brackets [] or braces {} or parens () that are NOT escaped
    # This is what we fixed.

    # Check for unquoted labels containing special characters
    # e.g. ID[Label | with pipe] -> should be ID["Label | with pipe"] or ID["Label &#124; with pipe"]
    # Actually, even quoted ones with literal pipes can fail in some parsers.

    # 3. Check for backticks
    if "`" in content:
        errors.append(
            "Backticks '`' found. These can break many Mermaid parsers. Use quotes or HTML entities."
        )

    # 4. Check for unescaped brackets/braces/pipes in labels
    # We'll look for strings that look like labels but contain [ ] { } | without being escaped
    # This is a heuristic.

    return errors


def validate_with_mmdc(file_path):
    """Try to validate using mermaid-cli if available."""
    try:
        # We use a temp file for output because mmdc requires it
        output_file = file_path + ".tmp.svg"
        result = subprocess.run(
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
        )
        if os.path.exists(output_file):
            os.remove(output_file)

        if result.returncode != 0:
            return [f"Mermaid CLI validation failed:\n{result.stderr}"]
    except Exception:
        # If npx/mmdc is not available, we just skip this part
        pass
    return []


def find_mermaid_files():
    """Discover all mermaid files in the current directory."""
    files_to_check = []
    for root, _, files in os.walk("."):
        for file in files:
            if file.endswith(".mermaid"):
                files_to_check.append(os.path.join(root, file))
    return files_to_check


def process_file(file_path, full_validation):
    """Check a single mermaid file for errors."""
    print(f"Checking {file_path}...", end=" ", flush=True)
    errors = check_file(file_path)
    if full_validation:
        errors.extend(validate_with_mmdc(file_path))
    if errors:
        print("FAILED")
        for err in errors:
            print(f"  - {err}")
        return False
    print("OK")
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Check Mermaid files for common syntax issues."
    )
    parser.add_argument("files", nargs="*", help="Files to check.")
    parser.add_argument(
        "--full", action="store_true", help="Perform full validation using mermaid-cli."
    )
    args = parser.parse_args()

    files_to_check = args.files or find_mermaid_files()
    success = True
    for file_path in files_to_check:
        if not process_file(file_path, args.full):
            success = False

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
