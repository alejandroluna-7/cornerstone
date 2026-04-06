#!/bin/bash
# tools/ensure_venv.sh - Ensures the local .venv is initialized according to AGENTS.md

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="$PROJECT_ROOT/.venv"

if [ ! -d "$VENV_DIR" ]; then
    echo "--- INITIALIZING VENV ---"
    python3 -m venv "$VENV_DIR"
    source "$VENV_DIR/bin/activate"
    pip install -e ".[dev]"
    cornerstone --mode runtime init
    cornerstone --mode runtime sync
    echo "--- VENV INITIALIZED ---"
else
    # Optionally, verify the environment or run sync if needed.
    # For now, we follow the AGENTS.md mandate which focuses on existence.
    exit 0
fi
