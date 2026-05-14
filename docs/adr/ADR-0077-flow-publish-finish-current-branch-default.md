# ADR-0077: `cornerstone flow {feature,release,hotfix} {publish,finish}` — Default to Current Branch

**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz, Claude Opus 4.7 (agentic session)
**Date:** 2026-05-14
**Related:** ADR-0036 (GitHub Branch Strategy), ADR-0074 (master as alias of main)
**Supersedes:** —

---

## Context and Problem Statement

The `cornerstone flow` family wraps Git Flow operations through the canonical interface. Every subcommand that operates on a branch (`feature publish`, `feature finish`, `release publish`, `release finish`, `hotfix publish`, `hotfix finish`) currently **requires** the user to retype the branch name (or version) as a positional argument — even when the user is already standing on the branch.

This produces two failure modes that were observed in production today:

1. **Missing-arg error**: `cornerstone flow feature publish` exits with argparse's `the following arguments are required: name`, with no hint about what the name is or that the current branch could have been used.
2. **Invalid refspec from bad input**: `cornerstone flow feature publish "some name with spaces"` constructs the refspec `feature/some name with spaces` and forwards it to `git push -u origin ...`, which emits the opaque `fatal: refspec inválido` from git, without front-end validation.

Every other Git Flow CLI in the ecosystem (`git-flow`, `hub flow`, `gh`) defaults the branch operand to the currently checked-out branch when omitted. Forcing the user to retype is friction that compounds for any agentic or scripted workflow.

---

## Decision Drivers

- **Reduce friction on the canonical interface.** `cornerstone flow … publish/finish` is the gate-respecting alternative to raw `git push` / `git merge`. If using it costs more keystrokes than the alternative, the gate is undermined.
- **Catch bad input up-front with a clear message.** A name with whitespace, slashes, or other refspec-invalid characters should fail with a Cornerstone error message that names ADR-0036 and the rule, not with a low-level git error.
- **Keep the explicit form working.** Users who want to publish a branch other than the one they're on should still be able to pass an explicit name.
- **Don't expand scope.** The change is purely about argument default + validation. The underlying publish/finish semantics, ADR-0036 enforcement, and other Git Flow logic are untouched.

---

## Considered Options

1. **Make `name` optional; default to current branch (after stripping the kind prefix); validate explicit names up-front** (chosen).
2. Add a separate `--current` flag. — Adds a flag the user has to remember; worse UX than just defaulting.
3. Detect-but-prompt: ask "publish current branch X? [y/N]". — Friction for scripts and agents; non-interactive callers can't proceed.
4. Status quo + improve error messages only. — Doesn't address the underlying retype-the-name-you're-on problem.

---

## Decision Outcome

**Chosen option:** Option 1. The `name` positional argument becomes optional (`nargs="?"`) for `publish` and `finish` across `feature`, `release`, and `hotfix`. When omitted:

- The CLI reads the current branch via `git symbolic-ref --short HEAD`.
- If the current branch starts with `feature/` / `release/` / `hotfix/` matching the subcommand kind, the suffix is used as `name`.
- If it doesn't, the CLI errors with a clear message naming the expected prefix and pointing the user to either `git switch <branch>` or supplying the name explicitly.

When supplied, the name is validated synchronously before any git command is constructed: it must be non-empty, contain no whitespace, and match a conservative regex for git ref name characters (`[A-Za-z0-9._/-]+`, no leading `-`, no `..`). Invalid input exits with code 2 and an actionable message.

### Positive Consequences

- Users on the feature branch they want to publish can now type `cornerstone flow feature publish` with no argument and it does the right thing.
- The two observed error modes from production (missing-arg argparse error, opaque refspec failure) are replaced with clear messages that name the policy.
- Scripts and agents that already pass the name explicitly are unaffected.
- The canonical interface becomes cheaper to use than raw `git push`, restoring the incentive structure ADR-0036 depends on.

### Negative Consequences

- A user on, say, `main` who runs `cornerstone flow feature publish` will now get a Cornerstone error instead of an argparse error. The error explains the issue (you're not on a `feature/*` branch), but the failure point moves from argparse to the application layer. Acceptable trade-off.
- The validation regex is intentionally conservative. It rejects some legal-but-weird git ref names (`@`, `?`, `*`). If a real use case for those emerges, it can be loosened — currently no use case exists.

---

## Implementation Notes

- **`cornerstone/runtime/flow.py`:**
  - Add helpers `_current_branch() -> str | None` and `_resolve_name(kind: str, name: str | None) -> str` and `_validate_name(name: str, kind: str) -> None`.
  - `feature_publish`, `release_publish`, `hotfix_publish`, `feature_finish`, `release_finish`, `hotfix_finish` all call `_resolve_name(kind, name)` to compute the effective name; validation happens inside `_resolve_name`.
  - Error messages cite ADR-0036 for the branch-naming policy and ADR-0077 for the auto-detect behavior.
- **`cornerstone/cli.py`:**
  - Change `publish_p.add_argument("name", ...)` and `finish_p.add_argument("name", ...)` to `nargs="?"`, `default=None`.
- **`tests/test_runtime_flow.py`:**
  - Add tests for: omitted name + current feature branch → resolves; omitted name + non-feature branch → clear error; explicit name with space → validation error before git invocation; explicit name with `..` → validation error.
- **No change** to `start` subcommands. Starting a new branch requires an explicit name by definition (there's nothing to auto-detect from).

---

## Open Issues

- **Should the resolved name be echoed before the operation runs?** Yes — print `→ resolved <kind> name from current branch: <name>` so the user can see what the CLI inferred. Implemented in the change.
- **Should the regex also reject reserved git names (HEAD, FETCH_HEAD, etc.)?** Out of scope. Current scope is "fail before constructing refspec"; reserved names would be caught by git anyway with a clearer error than `refspec inválido`.
