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

cat > "$PRE_COMMIT" << 'HOOK'
#!/usr/bin/env bash
# Cornerstone ADR gate — pre-commit hook
# Blocks commits that modify guarded library source without a new ADR staged.
set -euo pipefail

# Files staged for this commit (all statuses)
STAGED=$(git diff --cached --name-only 2>/dev/null || true)

# Files that are new (Added) in this commit
NEW_FILES=$(git diff --cached --name-only --diff-filter=A 2>/dev/null || true)

# Commit message (read from COMMIT_EDITMSG if available, else empty)
COMMIT_MSG=""
if [[ -f ".git/COMMIT_EDITMSG" ]]; then
  COMMIT_MSG=$(cat ".git/COMMIT_EDITMSG")
fi

python tools/check_adr_gate.py \
  --changed-files "$STAGED" \
  --new-files     "$NEW_FILES" \
  --commit-message "$COMMIT_MSG"
HOOK

chmod +x "$PRE_COMMIT"
echo "[cornerstone:hooks] Installed: $PRE_COMMIT"
echo "[cornerstone:hooks] ADR gate will run on every commit."
