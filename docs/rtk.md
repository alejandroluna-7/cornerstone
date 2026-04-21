# RTK Integration — Rust Token Killer

RTK (Rust Token Killer) is an optional CLI proxy that reduces LLM token consumption
by 60–90% by filtering and compressing the output of common developer commands (`git`,
`pytest`, `ruff`, `ls`, etc.) before they enter the agent's context window.

At Grupo DeAcero, where Claude Sonnet (Tier-3) is the primary agent model and token
budget is the primary cost constraint, RTK is the highest-leverage optimisation
available per session.

---

## How it works

RTK intercepts shell command output at the terminal level. When active, commands like
`git status` or `pytest` pipe their output through the RTK proxy, which:

1. Strips ANSI codes, progress bars, and redundant headers.
2. Removes lines that match noise patterns (padding, blank lines, version banners).
3. Replaces long repeated patterns (file paths, stack frames) with short tokens.
4. Truncates verbose middle sections while preserving first and last lines.

The result reaches the agent 60–90% smaller — with signal intact, noise removed.
RTK operates in under 10 ms; it adds no meaningful latency.

---

## Prerequisites

RTK is a Rust binary with no PyPI distribution. Install it via one of three methods:

| Method | Command | When to use |
|--------|---------|-------------|
| Prebuilt binary | `cornerstone rtk install --method binary` | Most environments — fastest |
| Cargo (source) | `cornerstone rtk install --method cargo` | Developer workstations with Rust toolchain |
| Local file | `cornerstone rtk install --method local /path/to/archive` | Airgapped / OT-ICS networks |

> **Airgapped environments (Grupo DeAcero OT-ICS):** Download the release archive from
> an internal mirror and pass it with `--method local`. Always provide `--verify-sha256`
> for supply chain integrity.

---

## Installation

### 1. Enable RTK in your project

Set `enable_rtk: true` in `.cornerstone` or pass it when scaffolding a new project
with `cornerstone new --starter base` (answer `yes` to the `enable_rtk` prompt).

Alternatively, add it manually:

```json
{
  "rtk": {
    "enabled": true,
    "version": null,
    "scope": "project",
    "install_method": null,
    "install_dest": "~/.local/bin/rtk"
  }
}
```

### 2. Install the RTK binary

```bash
# Default: prebuilt binary to ~/.local/bin/rtk
cornerstone rtk install --method binary

# Pin to a specific version (recommended for reproducible CI)
cornerstone rtk install --method binary --version 0.4.2 --verify-sha256 <hex>

# Airgapped: from local archive
cornerstone rtk install --method local /mnt/usb/rtk-linux-x64.tar.gz --verify-sha256 <hex>

# From source (requires cargo in PATH)
cornerstone rtk install --method cargo --version 0.4.2
```

### 3. Activate for the current project

```bash
# Writes activate_rtk.sh at the project root (gitignored)
cornerstone rtk init --scope project
```

This creates `activate_rtk.sh` — a shell script that sets `PATH` and shell aliases
only for the current terminal session. No global shell mutation occurs.

To enable globally (rewrites `~/.bashrc` / `~/.zshrc`):

```bash
cornerstone rtk init --scope global   # prompts for confirmation
```

### 4. Source the activation script

```bash
source activate_rtk.sh
```

Add this to your agent session startup or to the project's `.envrc` (direnv).

---

## Verifying the installation

```bash
cornerstone rtk status
```

Sample output:

```
✓ RTK (v0.4.2, project scope)
  installed:      true
  version:        0.4.2
  pinned_version: 0.4.2
  version_match:  true
  scope:          project
  enabled:        true
```

For machine-readable output (e.g., CI scripts):

```bash
cornerstone rtk status --json
```

`cornerstone doctor` also reports RTK health when `rtk.enabled: true` in `.cornerstone`.

---

## Custom filters

Projects can define project-specific RTK filter rules in `tools/rtk/filters/`.
RTK loads all `.toml` files in that directory at startup.

Use cases:
- Strip noise from a project-specific test runner or build tool.
- Truncate long BigQuery / SQL query output to keep only errors and summary.
- Redact connection strings or credentials that may appear in CLI output.

See `tools/rtk/filters/README.md` and `tools/rtk/filters/example_filter.toml`
in your generated project for a fully-documented template.

---

## Uninstall

```bash
# Remove activation script (project scope)
cornerstone rtk uninstall --scope project

# Remove shell aliases (global scope)
cornerstone rtk uninstall --scope global

# Also remove the binary from disk
cornerstone rtk uninstall --scope project --remove-binary
```

---

## Starter template integration

When a new project is scaffolded with `enable_rtk: true`, Cornerstone:

1. Writes the default `rtk` block into `.cornerstone` (disabled by default — explicit
   activation is required).
2. Includes a `## Token Optimisation (RTK)` section in `AGENTS.md` with activation
   instructions for agents.
3. Scaffolds `tools/rtk/filters/` with a documented example filter template.

To enable RTK on an existing project, add the `rtk` block to `.cornerstone` manually
and run `cornerstone rtk install && cornerstone rtk init --scope project`.

---

## Platform support

| Platform | Scope | Notes |
|----------|-------|-------|
| Linux (bash/zsh) | global + project | Full support |
| macOS (zsh) | global + project | Full support |
| Windows (PowerShell) | project only | Use `activate_rtk.ps1`; global scope writes `$PROFILE` stanza |
| Airgapped / OT-ICS | project (local install) | `--method local` + `--verify-sha256` required |

---

## Token savings reference

| Command | Typical output | After RTK | Reduction |
|---------|---------------|-----------|-----------|
| `git status` (100 changed files) | ~4 000 tokens | ~400 tokens | 90% |
| `pytest` (200 tests, all pass) | ~12 000 tokens | ~1 200 tokens | 90% |
| `ruff check` (clean) | ~300 tokens | ~50 tokens | 83% |
| `ls -la` (100 files) | ~2 500 tokens | ~600 tokens | 76% |
| `pip install` (20 deps) | ~3 000 tokens | ~300 tokens | 90% |

---

## Reference

- Architecture decision: [ADR-0058 — RTK Integration](adr/ADR-0058-rtk-integration.md)
- RTK upstream: https://github.com/rtk-ai/rtk
- GitHub issue: https://github.com/deagentic/cornerstone/issues/68
