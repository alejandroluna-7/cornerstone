# ADR-0058 — RTK (Rust Token Killer) Integration into Cornerstone

**Date:** 2026-04-20
**Status:** Proposed
**Deciders:** Juan Jose Alban Ortiz
**Tracks:** https://github.com/deagentic/cornerstone/issues/68

---

## Context

### Problem 1 — Token consumption is the primary cost driver for agentic CI

Standard CLI tool outputs (e.g., `git status`, `pytest`, `ls`, `ruff check`) are
optimised for human reading. They contain ANSI codes, verbose progress bars, padding,
redundant headers, and repetition that provide no signal to an LLM but occupy scarce
context window space. For a Tier-3 (Claude Sonnet) session, a full `pytest` run with
100 tests can consume 8–15 k tokens before any agent reasoning begins.

The token budget concern is organisation-wide and documented in the project memory as:
`Claude=scarce/Tier-3-only`. Every token saved in tool output is a token available for
reasoning.

### Problem 2 — No existing Cornerstone mechanism addresses output compression

ADR-0053 addresses model routing (which provider to call). ADR-0029 and ADR-0030
address skill reuse and learning. No existing ADR addresses the volume of tokens that
tool output itself costs before the model even starts a response. This is a greenfield
integration.

### Problem 3 — Shell alias rewriting is invasive and must be opt-in

RTK operates by calling `rtk init -g`, which rewrites the user's global shell aliases
(`~/.bashrc`, `~/.zshrc`) so that `git`, `pytest`, `ls`, etc. automatically pipe
through the RTK proxy. This mutation is global, persistent, and affects all shells
on the machine — not just the current project. A post-generation hook or `cornerstone init`
silently calling `rtk init -g` without user consent would be a governance violation.

### Problem 4 — RTK is a Rust binary, not a Python package

RTK has no PyPI distribution. It cannot be listed in `pyproject.toml`'s
`[project.optional-dependencies]`. The install path is either `cargo install rtk-ai`,
a prebuilt binary download (GitHub Releases), or a local mirror for airgapped
environments. Cornerstone must support all three and must not assume network access.

### Problem 5 — `adoption_stage` integration is forward-compatible only

ADR-0055 (brownfield migration pipeline) introduces an `adoption_stage` field in the
`.cornerstone` marker schema. This field does not exist in the current codebase on the
`master` branch. RTK integration must read this field **if present** and must default
gracefully if absent. The integration must not block on ADR-0055 landing.

---

## Decision Drivers

- Reduce Tier-3 token costs for agents in Cornerstone-governed projects.
- Preserve user agency: RTK activation must be explicit and auditable.
- Support airgapped / offline environments (Grupo DeAcero OT/ICS networks).
- Follow the optional-check alignment pattern from ADR-0046: missing RTK must not
  fail `doctor` or `status` unless the project has explicitly enabled RTK in its
  `.cornerstone` marker.
- Match the CLI pattern of existing runtime commands (`doctor`, `upgrade`, `flow`):
  a `cornerstone/runtime/rtk.py` module dispatched from `_add_runtime_commands`.

---

## Decision

### 1. New subcommand: `cornerstone rtk`

Add a `rtk` subcommand group to the runtime command registry in
`cornerstone/cli.py::_add_runtime_commands`. It dispatches to a new module
`cornerstone/runtime/rtk.py`.

#### 1a. Subcommand: `cornerstone rtk install`

Downloads or builds the RTK binary and places it in a well-known location.

**Flags:**

| Flag | Default | Purpose |
|------|---------|---------|
| `--method` | `binary` | Install method: `binary` (prebuilt) \| `cargo` \| `local PATH` |
| `--version` | latest | Pinned semver, e.g. `0.4.2` |
| `--dest` | `~/.local/bin/rtk` | Binary destination path |
| `--verify-sha256` | (required with `binary`) | SHA-256 hex digest of the downloaded archive |
| `--offline` | `false` | Use a local archive file instead of fetching from network |
| `--mirror` | `""` | Override base download URL (for corporate mirrors or airgap) |

**Behaviour:**

1. Resolve the target version (from flag or from `.cornerstone` `rtk.version` if set).
2. If `--method binary` (default): download the release archive from
   `https://github.com/rtk-ai/rtk/releases/download/vVERSION/rtk-PLATFORM.tar.gz`
   (or `--mirror` override), verify the SHA-256, extract, and place the binary at
   `--dest`.
3. If `--method cargo`: run `cargo install rtk-ai --version VERSION` in a subprocess.
   Requires Cargo in `$PATH`. Suitable for developer workstations.
4. If `--method local PATH`: copy the binary from the local filesystem path. Used for
   airgapped networks and Grupo DeAcero OT/ICS environments where internet access is
   not available. PATH may point to a file on a USB mount or an internal mirror.
5. After placement, set the binary executable. Print the installed version via
   `rtk --version`.
6. Write `rtk.version` and `rtk.install_method` into the `.cornerstone` marker so that
   `status` and `doctor` can verify version consistency without re-probing the binary.

**Exit codes:** 0 = success; 1 = failure (binary not found, checksum mismatch, etc.)

**Why not `pyproject.toml` optional dependency:**
RTK is a Rust binary with no PyPI package. Even if a thin Python wrapper existed,
using pip to install a binary that rewrites shell aliases is an antipattern. The
`install` subcommand keeps install logic explicit and auditable.

---

#### 1b. Subcommand: `cornerstone rtk init`

Activates RTK compression for the current user session or globally.

**Flags:**

| Flag | Default | Purpose |
|------|---------|---------|
| `--scope` | `project` | `global` rewrites `~/.bashrc`/`~/.zshrc`; `project` writes a `.envrc` stanza (direnv) or a `activate_rtk.sh` sourcing helper |
| `--dry-run` | `false` | Print the shell stanzas that would be written without writing |
| `--shell` | auto-detect | `bash` \| `zsh` \| `fish`. On Windows: `powershell` (see Portability note) |

**Behaviour for `--scope global`:**

Equivalent to `rtk init -g`. Appends a stanza to the user's shell RC file to
register RTK aliases. Idempotent: checks for the `# rtk-cornerstone-managed` sentinel
comment before appending. Requires explicit user confirmation (interactive `y/N`)
unless `--yes` is passed.

**Behaviour for `--scope project` (recommended default):**

Writes an `activate_rtk.sh` file at the project root (gitignored by default) that,
when sourced, sets `PATH` and shell aliases only for the current shell session. This
avoids global mutation while still enabling RTK for agent sessions that source the
activation script.

A line is added to the project's `AGENTS.md` guidance section instructing agents to
source `activate_rtk.sh` before running tool commands. No global shell mutation occurs.

**Writes to `.cornerstone`:** Sets `rtk.scope` to `"global"` or `"project"` and
`rtk.enabled` to `true`.

---

#### 1c. Subcommand: `cornerstone rtk status`

Reports the current RTK integration state. Human-readable by default; `--json` for
machine-readable output (matching ADR-0016 pattern).

**Output fields:**

| Field | Source | Notes |
|-------|--------|-------|
| `installed` | `shutil.which("rtk")` or `--dest` probe | boolean |
| `version` | `rtk --version` stdout | string or null |
| `pinned_version` | `.cornerstone` `rtk.version` | string or null |
| `version_match` | installed == pinned | boolean or null |
| `scope` | `.cornerstone` `rtk.scope` | `"global"` \| `"project"` \| `"none"` |
| `enabled` | `.cornerstone` `rtk.enabled` | boolean |
| `aliases_active` | `type git \| grep rtk` | boolean (global scope only) |

**Exit codes (ADR-0046 optional-check pattern):**
- 0 when `rtk.enabled == false` (project has correctly opted out — not a problem).
- 0 when `rtk.enabled == true` and binary is installed, version matches pinned.
- 1 when `rtk.enabled == true` and binary is missing, or version mismatch, or
  `rtk --version` returns non-zero.

This ensures a CI pipeline that runs `cornerstone rtk status` on a project that
legitimately has RTK disabled will not produce a false positive failure. The command
is a health probe, not a "require RTK" assertion. If a caller wants to assert RTK
is enabled (e.g., a policy check), they should inspect `--json` output and check
`enabled == true` explicitly in their own logic.

---

#### 1d. Subcommand: `cornerstone rtk uninstall`

Reverses RTK activation.

**Flags:** `--scope` (same as `init`), `--remove-binary` (default false).

**Behaviour:**

1. If `--scope global`: removes the `# rtk-cornerstone-managed` stanza from shell RC
   files. Requires confirmation unless `--yes`.
2. If `--scope project`: deletes `activate_rtk.sh`.
3. If `--remove-binary`: deletes the binary from its installed path.
4. Sets `rtk.enabled` to `false` in `.cornerstone`.

---

### 2. `.cornerstone` marker schema extension

Add an `rtk` object to the `.cornerstone` JSON schema:

```json
{
  "rtk": {
    "enabled": false,
    "version": null,
    "pinned_version": null,
    "scope": "project",
    "install_method": null,
    "install_dest": "~/.local/bin/rtk"
  }
}
```

`enabled: false` is the default. RTK must be explicitly activated. `doctor` and
`status` check RTK state **only if** `rtk.enabled` is `true`; if `rtk` key is absent
or `enabled` is `false`, both commands treat RTK as unconfigured and pass silently
(ADR-0046 optional-check pattern).

---

### 3. `cornerstone doctor` integration

Add a `_check_rtk` function to `cornerstone/runtime/doctor.py`. It is called inside
`run_doctor` after the existing checks.

**Pass/fail semantics (ADR-0046 pattern):**

- If `.cornerstone` has no `rtk` key, or `rtk.enabled == false`: the check is
  **skipped** (prints nothing, counts as neutral — not a failure).
- If `rtk.enabled == true` and `rtk` binary is not found in PATH or `install_dest`:
  FAIL — `✗ RTK binary: not found (expected at <dest>)`.
  Hint: `Run 'cornerstone rtk install' to fix this.`
  With `--fix`: runs `cornerstone rtk install` automatically using stored
  `install_method` and `pinned_version`.
- If `rtk.enabled == true` and binary is found but `installed_version != pinned_version`:
  WARN — `! RTK version mismatch: installed=X, pinned=Y`.
  With `--fix`: re-runs `cornerstone rtk install --version Y`.
- If `rtk.enabled == true` and `scope == "global"` but aliases are not active in the
  current shell: WARN (not FAIL) — shell restart may be required.

**`adoption_stage` forward compatibility:**
If `.cornerstone` contains `adoption_stage` and its value indicates a probationary
stage (e.g., `"exploring"` or `"piloting"` per ADR-0055 when it lands), the doctor
check downgrade to WARN regardless of RTK state. This prevents RTK from blocking
adoption-phase projects. Implementation: read `adoption_stage` with
`marker.get("adoption_stage")` and skip to WARN if value is in a configurable set
(`PROBATIONARY_STAGES = {"exploring", "piloting"}`). Default to no downgrade if the
field is absent (current state on `master`).

---

### 4. `cornerstone status` integration

Add an `rtk` entry to the checks dict in `cornerstone/runtime/status.py`.

```python
checks: dict[str, bool] = {
    "environment": _check_env(base_dir),
    "observability_service": _check_observability(base_dir),
    "github_auth": _check_github_auth(),
    "skills_sync": _check_skills_sync(base_dir),
    "rtk": _check_rtk(base_dir),   # NEW
}
```

`_check_rtk(base_dir)` returns:
- `True` (pass, silently) when `rtk.enabled` is absent or `false` in `.cornerstone`.
- `True` when `rtk.enabled == true` and the binary is found at the expected location
  and `installed_version == pinned_version`.
- `False` when `rtk.enabled == true` and any of: binary missing, version mismatch,
  or `rtk status` returns non-zero.

Human-readable output:

```
✓ RTK (v0.4.2, project scope)      # enabled, healthy
! RTK (not configured)              # enabled=false, neutral
✗ RTK (binary not found)            # enabled=true, unhealthy
```

JSON output adds a `"rtk"` boolean to the `"checks"` object, and a `"rtk_detail"`
string with version and scope for tooling consumers.

---

### 5. Starter template integration

**Starters that receive RTK wiring:** all starters that include an `AGENTS.md` file —
i.e., all starters in `cornerstone/data/starters/` except the `common/` shared
partials directory. This currently covers: `base`, `api`, `cli`, `mcp`, `pipeline`,
`archaeology`, `agents`.

**What is added to each starter:**

#### 5a. `AGENTS.md` guidance section

A dedicated `## Token Optimisation (RTK)` section is added to each starter's
`AGENTS.md` template. Content:

```markdown
## Token Optimisation (RTK)

If RTK (Rust Token Killer) is enabled for this project, source the activation
script before running dev commands:

    source activate_rtk.sh   # if scope=project
    # or ensure rtk init -g was run (scope=global)

Check RTK status: `cornerstone rtk status`
Install: `cornerstone rtk install --method binary --version <pinned>`
```

The section is conditional — it renders only if the `cookiecutter.json` variable
`enable_rtk` is `true` (default `false`). This keeps generated `AGENTS.md` clean for
projects that do not use RTK.

#### 5b. `cookiecutter.json` variable

Add `"enable_rtk": false` to each starter's `cookiecutter.json`. This controls
whether the RTK section is rendered in `AGENTS.md` and whether the post-gen hook
writes the `rtk` block into `.cornerstone`.

#### 5c. `post_gen_project.py` hook change

If `enable_rtk == true`, the post-gen hook writes the default `rtk` block into
`.cornerstone` (with `enabled: false`, scope `project`, and no version pinned). It
then **prints an invitation** — never silently activates RTK:

```
  RTK enabled in .cornerstone (disabled by default).
  To activate: cornerstone rtk install && cornerstone rtk init --scope project
```

The hook must NOT call `rtk init -g`. Global shell alias rewriting requires explicit
user consent and is out of scope for automated generation.

#### 5d. No `pyproject.toml` change

RTK is not a Python package. No `[project.optional-dependencies]` entry is added.

---

### 6. RTK Starter Archetype — not a full starter

A dedicated `rtk` Cornerstone starter (analogous to `pipeline` or `mcp`) is **not**
created. The rationale:

- Cornerstone starters are Python project archetypes. RTK filter development is a
  Rust concern (`filter.rs`, `Cargo.toml`) that has no natural place in a
  Python-shaped project.
- A full starter would require Rust toolchain checks, Cargo-based test infra, and
  a different ADR gate wiring — all out of scope for the current milestone.
- The risk of a half-implemented starter that passes CI but produces non-buildable
  Rust projects is higher than the value added.

**Alternative provided instead:** A `tools/rtk/` scaffold directory is placed in the
`base` starter. It contains:
- `filters/README.md` — explains how to write custom RTK filters.
- `filters/example_filter.toml` — a documented example TOML filter configuration.

This scaffold is rendered only if `enable_rtk == true` in `cookiecutter.json`. It
gives teams a starting point for custom filters without requiring a full Rust project
archetype.

**Future consideration:** If the team regularly builds Rust tools, a `rust-lib` or
`rust-cli` starter should be proposed in a future ADR. RTK filter development can
be scoped to that starter at that time.

---

### 7. Adoption stage awareness

**Current state:** The `adoption_stage` field is referenced in CHANGELOG entries for
ADR-0055 (brownfield pipeline) but is not present in the `master` branch codebase.
ADR-0055 itself has no file in `docs/adr/`.

**Design:** RTK integration implements a forward-compatible hook. All RTK-related
checks in `doctor.py` and `status.py` read the marker field via:

```python
adoption_stage = marker.get("adoption_stage", None)
```

If `adoption_stage` is not `None` and its value is in the configured probationary set
(`{"exploring", "piloting"}` — drawn from ADR-0055 when it lands), the RTK doctor
check emits a WARN instead of FAIL. The rationale: a project in early adoption is still
instrumented in a pilot mode; requiring RTK to be fully installed could block adoption.

If `adoption_stage` is absent (the current case on `master`), behaviour is identical
to a fully-adopted project with no special handling. The `PROBATIONARY_STAGES` constant
is defined in `cornerstone/runtime/rtk.py` and imported by `doctor.py`, making it a
single source of truth when ADR-0055 lands and the constant needs to be updated.

---

## Alternatives Considered

### A. Shell-level output truncation in hook scripts

**Description:** Add a `PostToolUse` hook that truncates tool output beyond a
configurable character limit (e.g., 4096 chars) before passing it to the LLM context.

**Rejected because:**
- Truncation is lossy: it can cut off the last line of a failing test, the actual
  error message, or the stack trace — exactly the signal the agent needs.
- It requires per-tool tuning of safe truncation points; no universal heuristic exists.
- RTK does semantic compression (filters noise, retains signal); truncation does not.

### B. Agent-side summarisation via LLM

**Description:** Add a `PostToolUse` hook that sends tool output to a Haiku/Flash
(Tier-2) model call with a summarisation prompt before injecting it into the main
context.

**Rejected because:**
- Introduces a second LLM call per tool use — adds latency (200–800 ms) and cost
  that may exceed the savings from reduced context.
- The summariser can hallucinate or drop important error details.
- Adds a dependency on a Tier-2 model being available and authenticated, which is not
  guaranteed in CI.
- RTK operates at sub-10ms; a Tier-2 call cannot match that latency profile.

### C. Per-command output length limits in `.cornerstone`

**Description:** Add a `max_output_bytes` field to `.cornerstone` that the Cornerstone
hook infrastructure enforces by piping tool output through `head -c N`.

**Rejected because:**
- Same truncation problem as Option A.
- Requires Cornerstone to intercept and proxy every shell command, which is a large
  and fragile scope expansion.
- `head -c N` is not ANSI-aware and will corrupt terminal output mid-sequence.
- RTK's semantic filtering is strictly better than byte-count truncation.

### D. Require RTK as part of the Cornerstone base developer environment (always-on)

**Description:** Make RTK a hard prerequisite: `cornerstone doctor` always fails if
RTK is not installed, regardless of project settings.

**Rejected because:**
- Violates ADR-0046 (optional-check alignment): dependencies that are not universally
  required must not cause hard failures.
- RTK is a Rust binary that requires a separate install step; not all environments have
  `cargo` or network access (OT/ICS environments at Grupo DeAcero).
- Forces RTK on projects where developers may have separate workflow constraints
  (Windows-only teams, sandboxed CI runners without Rust toolchain).

---

## Module and File Map

| File | Change |
|------|--------|
| `cornerstone/cli.py` | `_add_runtime_commands`: add `rtk` subparser group with `install`, `init`, `status`, `uninstall` subcommands; `_run_runtime_core`: dispatch `rtk` to `_runtime_rtk` |
| `cornerstone/runtime/rtk.py` | New module. Contains: `install_rtk`, `init_rtk`, `status_rtk`, `uninstall_rtk`, `_check_rtk_health`, `_read_rtk_marker`, `PROBATIONARY_STAGES` |
| `cornerstone/runtime/doctor.py` | Add `_check_rtk(project_root, fix)` and include in `run_doctor` checks list |
| `cornerstone/runtime/status.py` | Add `_check_rtk(base_dir)` and include in `check_status` checks dict; extend JSON output with `rtk_detail` |
| `cornerstone/data/starters/*/cookiecutter.json` | Add `"enable_rtk": false` variable to all starters |
| `cornerstone/data/starters/*/{{cookiecutter.project_slug}}/AGENTS.md` | Add conditional `## Token Optimisation (RTK)` section (rendered when `enable_rtk=true`) |
| `cornerstone/data/starters/base/{{cookiecutter.project_slug}}/tools/rtk/` | New directory: `filters/README.md`, `filters/example_filter.toml` (rendered when `enable_rtk=true`) |
| `cornerstone/data/starters/base/hooks/post_gen_project.py` | Extend to write `rtk` block into `.cornerstone` when `enable_rtk=true`; print activation invitation |
| `tests/test_runtime_rtk.py` | New test module (unit + integration) |

---

## Portability Notes

| Platform | `rtk init -g` target | Binary source | Notes |
|----------|---------------------|---------------|-------|
| Linux (bash/zsh) | `~/.bashrc` / `~/.zshrc` | GitHub Releases `.tar.gz` | Primary target. Full support. |
| macOS (zsh) | `~/.zshrc` | GitHub Releases `.tar.gz` | Supported. |
| Windows (PowerShell) | `$PROFILE` | GitHub Releases `.zip` | Partial support. `cornerstone rtk init --scope global --shell powershell` writes a `$PROFILE` stanza. The `activate_rtk.sh` approach is not available; use `activate_rtk.ps1` instead. Note this in the implementation. |
| Airgapped / OT-ICS | N/A | `--method local PATH` | Pass the archive from an internal mirror. SHA-256 verification is mandatory in airgapped mode. |

---

## Consequences

**Positive:**
- 60–90% token reduction on common dev commands (`git status`, `pytest`, `ls`, `ruff`)
  for agents in Cornerstone-governed projects that opt in.
- Reduction in Tier-3 (Claude) session costs, which are the scarce resource at
  Grupo DeAcero (per project memory).
- RTK status is observable via `cornerstone status --json`, enabling future
  cost-tracking dashboards.
- Adoption is opt-in and explicit, preserving developer agency and auditability.
- Airgapped install path (`--method local`) satisfies OT/ICS network constraints.
- SHA-256 pinning and `pinned_version` in `.cornerstone` enable reproducible installs
  across CI runners.

**Negative:**
- Adds a Rust binary dependency that has no pip equivalent; developers unfamiliar with
  Rust toolchains may find the install step unexpected.
- `cornerstone rtk install --method cargo` requires `cargo` in PATH, which is not
  part of the standard Cornerstone developer environment spec.
- `--scope global` shell alias rewriting is persistent and affects all shells on the
  machine; a user who uninstalls RTK without running `cornerstone rtk uninstall` will
  have dangling aliases pointing to a missing binary.
- RTK's compression heuristics are opaque: there is no per-project audit log of what
  was filtered out. If RTK discards signal that the agent needed, the error will
  manifest as an incorrect agent action, not as a visible failure.
- Windows support is partial; PowerShell path requires separate testing and a
  platform-detection shim in `rtk.py`.

**Neutral:**
- `cornerstone doctor` and `cornerstone status` behaviour is unchanged for projects
  that have not set `rtk.enabled = true` (ADR-0046 optional-check pattern).
- No existing starter-generated projects are affected until they explicitly opt in
  via `cornerstone rtk install && cornerstone rtk init`.
- ADR-0055 (`adoption_stage`) is a forward-compatible hook: absent field = no
  behaviour change; field present = WARN downgrade for probationary stages.
- RTK itself is a third-party binary. Cornerstone does not maintain, fork, or vendor
  it. Version pinning in `.cornerstone` is the sole governance mechanism.

---

## Questions for the Implementation Team

1. Should the SHA-256 digest for each RTK release version be maintained in a
   `tools/rtk_checksums.json` file inside the Cornerstone repo, or should it be
   passed by the caller at install time? (Trade-off: pinned file = easier UX but
   requires a Cornerstone release to update; caller-supplied = flexible but
   error-prone.)

2. Does the `activate_rtk.sh` project-scope approach integrate with the project's
   existing `direnv` usage, or does it require a separate `source` call in the
   agent's shell initialisation?

3. Should `cornerstone rtk status --json` be added to the CI `emit-event` telemetry
   payload so RTK adoption can be tracked in the Observability service?

4. When ADR-0055 lands, what are the exact string values for the `adoption_stage`
   field that should populate `PROBATIONARY_STAGES`?
