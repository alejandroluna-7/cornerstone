#!/usr/bin/env python3
import re
import os
from pathlib import Path

# Patterns from check_public_safety.py
REPLACEMENTS = [
    (r"192\.99\.38\.188", "<VPS_IP>"),  # nosafety
    (r"158\.69\.247\.40", "<WORKER_IP>"),  # nosafety
    (r"othris\.kronosb\.com", "<TUNNEL_HOST>"),  # nosafety
    (r"squit-mcp\.deacero\.us", "squit-mcp.example.com"),  # nosafety
    (r"884\s*M\s*MXN|884M\b", "<BUDGET>"),  # nosafety
    (r"645\s+repositorios|645\s+repos", "<REPO_COUNT> repos"),  # nosafety
    (r"13\s+millones\s+de\s+l[ií]neas", "<LOC_COUNT> lines"),  # nosafety
    (r"65\s+sistemas\s+legacy", "<LEGACY_COUNT> systems"),  # nosafety
]

SKIP_PATHS = [
    "tools/check_public_safety.py",
    "tools/sanitize_public_safety.py",
    ".git/",
    "site/",
    "__pycache__/",
]

BINARY_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".svg",
    ".ico",
    ".woff",
    ".woff2",
    ".ttf",
    ".eot",
    ".pdf",
    ".zip",
    ".tar",
    ".gz",
    ".bin",
    ".pyc",
}


def should_skip(path):
    p = str(path)
    return (
        any(skip in p for skip in SKIP_PATHS)
        or path.suffix.lower() in BINARY_EXTENSIONS
    )


def sanitize_file(path):
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        print(f"Error reading {path}: {e}")
        return

    new_content = content
    for pattern, replacement in REPLACEMENTS:
        new_content = re.sub(pattern, replacement, new_content, flags=re.IGNORECASE)

    if new_content != content:
        print(f"Sanitized: {path}")
        path.write_text(new_content, encoding="utf-8")


def main():
    for root, dirs, files in os.walk("."):
        for file in files:
            path = Path(root) / file
            if not should_skip(path):
                sanitize_file(path)


if __name__ == "__main__":
    main()
