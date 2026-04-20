# Agent Directives

## Mandatory Initialization — Every Session, No Exceptions

The `bootstrap-context` SessionStart hook automatically injects `AGENTS.md` and
the domain context file into your session. Confirm you received them before acting.

**Step 1 — Confirm AGENTS.md was injected**
If you did NOT receive `AGENTS.md` in your session context, read it manually:
`read_file AGENTS.md`

**Step 2 — Verify environment**
Check if `.venv` exists. If not, run:
```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m cornerstone.cli --mode runtime init
.venv/bin/python -m cornerstone.cli --mode runtime sync
```

**Step 3 — Load context file**
Run `git status --porcelain` to see modified files, then load:
- Files under `cornerstone/` → read `.agents/AGENTS.cli.md`
- Files under `services/` → read `.agents/AGENTS.server.md`
- Anything else → read `.agents/AGENTS.archaeology.md`

**Step 4 — GitOps & Commit Policies**
- **Gitflow:** Follow Gitflow (main/staging).
- **Semantic Versioning:** Adhere to Semantic Versioning.
- **Commits:** Use Atomic and Conventional Commits.

Do not proceed until all four steps are complete.

---

## Hook Behavior — READ THIS TO AVOID SELF-BLOCKING

This project uses `BeforeTool` hooks that emit structured JSON. You MUST
interpret these correctly or you will incorrectly conclude you are blocked.

### `decision: "allow"` = PROCEED

If a hook outputs `"decision": "allow"` (or no `"decision"` field at all),
your tool call **is permitted**. Proceed immediately.

### `decision: "deny"` = BLOCKED

Only `"decision": "deny"` actually prevents your tool call. The `"reason"`
field will tell you exactly what to do.

### ⚠️  GITOPS GATE warnings are advisory

If you see a `systemMessage` containing `GITOPS GATE — ADVISORY — NOT A BLOCK`,
that is a **warning only**. Your shell command was **allowed**. Do not stop,
do not ask the user for help, do not conclude you are blocked. The warning text
is informational — read it, note the guidance, and continue your work.

### ADR Gate

The ADR gate blocks `write_file` / `replace` on `.py`, `.sh`, `.yml`, `.yaml`
files **only when no ADR is pending**. If blocked:
1. Write the ADR first: `docs/adr/ADR-NNNN-<title>.md`
2. Retry your edit.
Or include `[skip-adr]` in your message for trivial fixes.

### Tool names in this project (Gemini CLI)

| Operation         | Tool name              |
|-------------------|------------------------|
| Shell execution   | `run_shell_command`    |
| Write/create file | `write_file`           |
| Edit file content | `replace`              |
| Read file         | `read_file`            |
| List directory    | `list_directory`       |
| Search files      | `glob`, `grep_search`  |
| Ask user          | `ask_user`             |
| Web fetch         | `web_fetch`            |
