#!/usr/bin/env bash
# install_hooks.sh — Install Cornerstone git hooks into .git/hooks/
#
# Run once after cloning or generating the project:
#   bash tools/install_hooks.sh
#
# Hooks installed:
#   pre-commit  — ADR gate: blocks commits that modify library source
#                 code without a new ADR file staged alongside.

set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || echo ".")"
HOOKS_DIR="$REPO_ROOT/.git/hooks"

if [[ ! -d "$HOOKS_DIR" ]]; then
  echo "[cornerstone:hooks] ERROR: .git/hooks not found. Is this a git repository?" >&2
  exit 1
fi

# ── pre-commit ────────────────────────────────────────────────────────────────
PRE_COMMIT="$HOOKS_DIR/pre-commit"

CORNERSTONE_BANNER="# cornerstone:adr-gate"

HOOK_BODY='#!/usr/bin/env bash
# cornerstone:adr-gate — ADR gate pre-commit hook (DO NOT REMOVE THIS LINE)
# Blocks commits that modify guarded library source without a new ADR staged.
# Installed by tools/install_hooks.sh — re-run to update.
set -euo pipefail

STAGED=$(git diff --cached --name-only 2>/dev/null || true)
NEW_FILES=$(git diff --cached --name-only --diff-filter=A 2>/dev/null || true)
COMMIT_MSG=""
if [[ -f ".git/COMMIT_EDITMSG" ]]; then
  COMMIT_MSG=$(cat ".git/COMMIT_EDITMSG")
fi

python tools/check_adr_gate.py \
  --changed-files "$STAGED" \
  --new-files     "$NEW_FILES" \
  --commit-message "$COMMIT_MSG"'

if [[ -f "$PRE_COMMIT" ]]; then
  if grep -q "cornerstone:adr-gate" "$PRE_COMMIT" 2>/dev/null; then
    # Already installed by Cornerstone — overwrite safely (update in place)
    echo "$HOOK_BODY" > "$PRE_COMMIT"
    chmod +x "$PRE_COMMIT"
    echo "[cornerstone:hooks] Updated existing Cornerstone hook: $PRE_COMMIT"
  else
    # A non-Cornerstone hook exists — append a call rather than overwriting
    echo "" >> "$PRE_COMMIT"
    echo "# --- BEGIN cornerstone:adr-gate (appended by install_hooks.sh) ---" >> "$PRE_COMMIT"
    echo 'STAGED=$(git diff --cached --name-only 2>/dev/null || true)' >> "$PRE_COMMIT"
    echo 'NEW_FILES=$(git diff --cached --name-only --diff-filter=A 2>/dev/null || true)' >> "$PRE_COMMIT"
    echo 'COMMIT_MSG=$(cat .git/COMMIT_EDITMSG 2>/dev/null || true)' >> "$PRE_COMMIT"
    echo 'python tools/check_adr_gate.py --changed-files "$STAGED" --new-files "$NEW_FILES" --commit-message "$COMMIT_MSG"' >> "$PRE_COMMIT"
    echo "# --- END cornerstone:adr-gate ---" >> "$PRE_COMMIT"
    echo "[cornerstone:hooks] Appended ADR gate to existing hook: $PRE_COMMIT"
    echo "[cornerstone:hooks] WARNING: existing hook was preserved — verify merged behavior."
  fi
else
  echo "$HOOK_BODY" > "$PRE_COMMIT"
  chmod +x "$PRE_COMMIT"
  echo "[cornerstone:hooks] Installed: $PRE_COMMIT"
fi

echo "[cornerstone:hooks] ADR gate will run on every commit."
