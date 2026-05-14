# ADR-0076: Pre-Commit Empty-File Check for `docs/adr/` and `cornerstone/`

**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz, Claude Opus 4.7 (agentic session)
**Date:** 2026-05-14
**Related:** ADR-0014 (atomic commits), ADR-0050 (policy gate parity), ADR-0068 (ADR-gate pre-commit enforcement)
**Supersedes:** —

---

## Context and Problem Statement

Commit `437d1a6` ("fix(quality): resolve S2631, S2142, S1172, S1066 type/logging/param issues") landed an **empty `docs/adr/ADR-0072-resolve-conflicts.md`** file (0 bytes, no title, no content). The file then *collided* with `ADR-0072-fix-architectural-inconsistencies.md`, creating a duplicate-slot integrity break.

The empty file was caught only during an after-the-fact audit. No pre-commit hook prevented it. The existing `pre-commit-hooks` suite includes `check-added-large-files`, but not its symmetric opposite. The result is that an editor that opens a file, writes nothing, and saves can silently introduce an empty file into a directory whose entire purpose is to carry content (an ADR with no body is not an ADR; an empty `.py` module that ships as part of a hexagonal layer is a structure bug).

We need a cheap, scoped gate that prevents empty files from being committed under the directories where they are unambiguously wrong.

---

## Decision Drivers

- **Prevent repeat of the ADR-0072 ghost-file incident.** The cost of the audit was nontrivial; the cost of preventing the recurrence is one ~50-line Python script and four lines in `.pre-commit-config.yaml`.
- **Scope tightly to where empty files are meaningless.** `docs/adr/` and `cornerstone/` are unambiguous. Empty fixture files, empty `.gitkeep` markers, and empty test placeholders are legitimate in other directories and should not be blocked.
- **Stay consistent with existing local-hook patterns.** `tools/check_adr_gate.py`, `tools/check_public_safety.py`, `tools/check_hexagonal_structure.py` all live in `tools/` and are invoked via `language: python` local hooks. The new gate follows the same shape.
- **Two modes** — `--mode staged` (pre-commit speed) and `--mode all` (CI / audit). Mirrors `check_public_safety.py`.
- **No new dependencies.** Standard library only.

---

## Considered Options

1. **Add a custom local hook `check-empty-files`, scoped to `docs/adr/` and `cornerstone/`** (chosen).
2. Globbing-only in `.pre-commit-config.yaml` (no Python). — Hard to express "empty file" via pre-commit's built-in `files:` regex; would also depend on a hypothetical upstream hook.
3. Forbid empty files **everywhere** in the repo. — Breaks legitimate cases (`.gitkeep`, empty `__init__.py`, empty fixtures).
4. Do nothing; rely on code review. — Already failed once (ADR-0072 ghost); humans miss zero-byte files.

---

## Decision Outcome

**Chosen option:** Option 1. Implement as a single Python script `tools/check_empty_files.py`, wired into `.pre-commit-config.yaml` under the existing `repo: local` block, and run on every commit.

### Positive Consequences

- The ADR-0072 ghost-file pattern cannot recur in the protected directories.
- The check runs in <50 ms on a clean tree; negligible commit-time cost.
- `--mode all` makes it auditable by CI and by humans (`python tools/check_empty_files.py --mode all` gives a clean go/no-go).
- Scope can be widened later by extending the default `--paths` list — no architectural decision needed for routine additions.

### Negative Consequences

- One more local hook to maintain. Mitigated by the script being a single, self-contained file with no dependencies.
- The check is bypassable via `git commit --no-verify`. Bypass audit follows the standing project policy (logs in `.gitops-gate.log`-style if/when the bypass is detected post-commit).

---

## Implementation Notes

- **`tools/check_empty_files.py`:** `--mode {staged,all}`, optional `--paths` argument (default: `docs/adr/`, `cornerstone/`). Walks the configured paths, reports each empty file with its path, exits 1 if any found. In `staged` mode, intersects the scan with `git diff --cached --name-only --diff-filter=AM` so unchanged tree files don't fail the commit.
- **`.pre-commit-config.yaml`:** New local hook `check-empty-files`, `entry: python tools/check_empty_files.py --mode staged`, `pass_filenames: false`, `always_run: true`. Placed alongside the existing `check-hexagonal-structure`, `check-public-safety`, `adr-gate` local hooks.
- **Default paths** are intentionally restrictive (only `docs/adr/` and `cornerstone/`). Other directories opt in via PR + ADR if a recurring problem emerges there.

---

## Open Issues

- **Should `services/` be included by default?** Probably yes once the observability service stabilizes, but out of scope for this ADR (no observed incident there).
- **Empty `__init__.py` files inside `cornerstone/`** — these are legitimate Python package markers. The script treats `__init__.py` (any depth, any package) as exempt by name, so they pass.
- **Empty `*.inbox` files inside `.swarm/`** — these are intentional swarm-protocol queue placeholders (empty inbox = no pending messages) shipped by every starter. The script exempts the `.inbox` suffix globally. If a new placeholder file type emerges, extend `_EXEMPT_SUFFIXES` (no ADR needed for routine additions; surface in a code review).
