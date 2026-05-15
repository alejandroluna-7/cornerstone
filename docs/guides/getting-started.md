# Getting Started with Cornerstone

This guide walks you through the complete bootstrap path for Cornerstone's L0 layer:
installing the CLI, authenticating your device against a Cornerstone Server, creating
your first project, and preparing your environment for daily development. It also covers
cloning an existing Cornerstone project that a teammate already generated.

**What you will have at the end of this guide:**

- The `cornerstone` CLI installed and authenticated.
- A generated project with `.cornerstone`, `.env`, `.mcp.json`, and pre-commit hooks in place.
- A first successful `cornerstone sync` run that pulled agent skills into `.agents/skills/`.
- The ADR index open so you can begin the ADR-first workflow.

---

## Prerequisites

| Requirement | Minimum version | Install hint |
|---|---|---|
| Python | 3.11 | `pyenv install 3.11` or system package |
| pip | 23+ | bundled with Python |
| git | 2.35+ (sparse-checkout support) | system package |
| GitHub CLI (`gh`) | 2.x | `https://cli.github.com/` |
| A Cornerstone Server URL | — | Provided by your platform team as `https://cs.<your-org>.com` |

Authenticate `gh` before continuing:

```bash
gh auth login
```

---

## Step 1 — Install the CLI

Cornerstone ships as a single pip-installable package. Install it into your active
Python environment:

```bash
pip install git+https://github.com/deagentic/cornerstone
```

Verify the installation:

```bash
cornerstone version
```

Expected output:

```
cornerstone 0.x.x
```

The same `cornerstone` binary serves both **factory mode** (outside a project — for
scaffolding) and **runtime mode** (inside a project — for agent operations). Mode is
detected automatically from the presence of a `.cornerstone` file in the directory
tree. See [`./cli-reference.md`](./cli-reference.md) for the complete mode reference.

---

## Step 2 — Configure the Server URL

Before you can log in, tell the CLI where your Cornerstone Server lives:

```bash
cornerstone config set-url https://cs.<your-org>.com
```

This writes the URL to `~/.cornerstone/config`. All subsequent commands use it as
the base for API calls.

---

## Step 3 — Authenticate: the Device Flow

Cornerstone uses an OAuth2 Device Flow so you never paste credentials into a terminal.
Here is what happens step by step:

**Step 3a — Start the flow**

```bash
cornerstone login
```

The CLI contacts `POST https://cs.<your-org>.com/api/v1/auth/device` and receives a
short-lived device code and a login URL. It prints something like:

```
Open the following URL in your browser:
  https://cs.<your-org>.com/login?code=ABCD-1234

Waiting for authentication...
```

It simultaneously opens that URL in your default browser if the shell has a display
available.

**Step 3b — Authenticate via SSO**

In the browser window, complete your corporate SSO login (LDAP, SAML, or OIDC,
depending on your organization's identity provider). The server validates your identity,
maps your groups to RBAC roles, and generates a scoped API key tied to your account.

**Step 3c — Automatic callback (preferred)**

If the CLI has network access to `localhost`, the server redirects the browser to a
temporary listener (`http://localhost:<port>/callback?api_key=...`). The CLI catches the
callback, stores the key, and exits cleanly:

```
Authentication successful at cs.<your-org>.com.
Credentials written to ~/.cornerstone/credentials (chmod 600).
```

**Step 3d — Manual fallback (FM-13 risk)**

If the automatic callback fails (headless server, corporate firewall, browser sandboxing),
the server displays the API key directly on the browser screen. You must copy it and
paste it when the CLI prompts:

```
Automatic callback failed. Paste your API key:
> <paste-key-here>
```

> **FM-13 Security Note:** The manual flow means your API key appears in plain text in
> a browser window and — if you paste it into a terminal — potentially in shell history
> (`~/.zsh_history`, `~/.bash_history`) and in terminal recording sessions (tools like
> `script`, `ttyrec`, or multiplexer logs). Mitigate this risk by:
>
> - Storing the key directly: `export CORNERSTONE_API_KEY=<key>` in a secrets manager,
>   not in your shell profile.
> - Appending a space before the paste command (prevents bash history recording on many
>   shells): ` cornerstone login`.
> - Revoking and rotating the key immediately if the terminal session was recorded.

---

## Step 4 — Create Your First Project

### 4a — List available starters

```bash
cornerstone starters
```

Expected output (abbreviated):

```
base         General-purpose hexagonal skeleton. ADR-first, skills, telemetry.
cli          Dual-mode CLI application with fastmcp adapter.
api          FastAPI microservice with PostgreSQL and Alembic.
mcp          MCP-only server. No CLI overhead.
pipeline     Kedro batch/streaming pipeline with MCP exposure.
archaeology  Legacy reverse-engineering. Produces verified BDD specs.
agents       Skill repository with evals, soul.md, and ADR gate.
rtk          RTK token-compression integration (ADR-0083).
```

### 4b — Scaffold a project

```bash
cornerstone new --starter api --name billing-service
```

The CLI runs in **factory mode** (no `.cornerstone` found in the current tree). It
contacts the server, which:

1. Validates your API key and RBAC role.
2. Resolves skill URLs for the `api` archetype.
3. Generates `.env` variable names and `.mcp.json` pointers.
4. Checks whether `template-api` exists in your org's GitHub. If not, it clones it
   from the public community and pushes it to your org (cold-start bootstrap).
5. Creates a new repo `billing-service` in your org from that template.
6. Grants you collaborator access if you do not already have it.

The server responds with the clone URL, skill URLs, and environment scaffolds. The CLI
then:

```
Cloning into 'billing-service'...
Writing .cornerstone...
Writing .env (secret scaffold — no values written)...
Writing .mcp.json...
Running cornerstone sync...
Running git init...
Running pre-commit install...
Creating 'adrs' branch (ADR-0085 ledger)...
```

When it finishes you have a ready-to-code project directory:

```
billing-service/
  .cornerstone          # Marker: starter, capabilities, agents_repo, agents_ref
  .env                  # Scaffold with empty variable names (ADR-0006)
  .mcp.json             # Runtime MCP pointer for agent tools
  .agents/
    skills/             # Populated by cornerstone sync
  .github/
    workflows/          # ci.yml, build.yml, docs.yml
  src/
    billing_service/
      domain/
      ports/
      adapters/
  tests/
    unit/
    integration/
    features/
    step_defs/
  docs/
    adr/
      index.md
  pyproject.toml
  .pre-commit-config.yaml
  AGENTS.md
```

### 4c — Inspect the .cornerstone marker

```bash
cat billing-service/.cornerstone
```

Expected content:

```yaml
starter: api
capabilities:
  - common
  - api
agents_repo: github.com/deagentic/cornerstone-agents
agents_ref: main
agent_provider: gemini
cornerstone_version: "0.x.x"
```

Every `cornerstone` runtime command in `billing-service/` reads this file to know which
skills to load, which agents repository to sync from, and which LLM provider to use.

---

## Step 5 — Populate Your .env

The generated `.env` contains scaffolded variable names with empty values (per
[ADR-0006](../adr/ADR-0006-env-scaffold-and-secrets-at-generation-time.md)).
**Do not commit real secrets.**

```bash
cat billing-service/.env
```

```
# Cornerstone Runtime
AGENTIC_TELEMETRY_URL=
CORNERSTONE_API_KEY=

# Project-specific
DATABASE_URL=
SQUIT_API_KEY=
```

Fill in values locally using your secrets manager:

```bash
# Example: pull from Vault or 1Password CLI
op read "op://Engineering/billing-service/DATABASE_URL" > /dev/null  # verify
export DATABASE_URL=$(op read "op://Engineering/billing-service/DATABASE_URL")
```

Or populate `.env` directly (which `python-dotenv` will load at runtime):

```bash
# Inside billing-service/
echo 'DATABASE_URL=postgresql://user:pass@localhost/billing' >> .env
```

Never commit `.env` with populated values. Confirm `.gitignore` excludes it:

```bash
grep '\.env' billing-service/.gitignore
# Expected: .env
```

---

## Step 6 — Verify the Pre-commit Hooks

The post-generation hook ran `pre-commit install`. Confirm the hooks are active:

```bash
cd billing-service
pre-commit run --all-files
```

Expected: all hooks pass on the freshly generated files. Common hooks installed:

| Hook | What it checks |
|---|---|
| `ruff` | Style and import order |
| `ruff-format` | Code formatting |
| `trailing-whitespace` | Trailing spaces |
| `check-yaml` | Valid YAML syntax |
| `flake8-cognitive-complexity` | Function complexity (max 11) |
| `check_hexagonal_structure` | Domain does not import adapters |
| `check_public_safety` | No secrets, PII, or hostnames in staged diff |
| `adr_gate` | ADR exists before structural changes |

---

## Step 7 — Run Your First Sync

`cornerstone sync` was already run automatically during generation. Run it manually to
confirm the skills are present and up to date:

```bash
cd billing-service
cornerstone sync
```

Expected output:

```
Fetching skills from github.com/deagentic/cornerstone-agents @ main ...
Capabilities: common, api
Sparse-checkout paths: common/, capabilities/api/
No local changes detected — all skills up to date.
```

Skills land in `.agents/skills/`:

```bash
ls .agents/skills/
# common/   api/
ls .agents/skills/common/
# architect/  code-reviewer/  technical-writer/ ...
```

---

## Step 8 — Open the ADR Index

Every structural decision in Cornerstone must be preceded by an ADR. Open the index to
see the pre-populated ADR template and understand the workflow before you write your
first line of business logic:

```bash
cat docs/adr/index.md
```

The full ADR-first branch workflow is in [`./governance-and-telemetry.md`](./governance-and-telemetry.md).
The short version: all ADRs are committed to the `adrs` ledger branch before any
feature branch is created.

---

## Cloning an Existing Cornerstone Project

If your team already scaffolded a project and pushed it to the org's GitHub, you clone
it like any git repository, then initialize the runtime environment.

### Clone and install

```bash
git clone https://github.com/<org>/billing-service.git
cd billing-service
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Restore pre-commit hooks

```bash
pre-commit install
```

### Pull skills

The `.cornerstone` file is already present in the cloned repo. Run sync to populate
`.agents/skills/`:

```bash
cornerstone sync
```

### Populate .env

The `.env` scaffold is committed (with empty values). Ask a teammate or your secrets
manager for the real values, then populate locally. Never commit a populated `.env`.

### Verify the runtime is healthy

```bash
cornerstone status
```

Expected output:

```
cornerstone status
  project : billing-service
  starter : api
  version : 0.x.x
  sync    : up-to-date
  doctor  : OK
```

If any check fails, run:

```bash
cornerstone doctor --fix
```

`doctor` inspects the `.cornerstone` marker, `.agents/skills/` completeness, pre-commit
hook installation, and `.env` scaffold parity. `--fix` attempts automated remediation
(re-running sync, reinstalling hooks, and refreshing the `.env` scaffold).

---

## Troubleshooting

### `cornerstone: command not found`

The package was not installed in the active environment. Verify:

```bash
which python
pip show cornerstone-agentic-ci
```

Reinstall if missing: `pip install git+https://github.com/deagentic/cornerstone`.

### `cornerstone login` times out

The device code has a 5-minute TTL. If it expires, rerun `cornerstone login` to get a
fresh code. If the server is unreachable, verify the URL with:

```bash
cornerstone config get-url
curl https://cs.<your-org>.com/api/v1/healthz
```

### `cornerstone sync` fails with sparse-checkout error

Your git version may be below 2.35. Check:

```bash
git --version
```

If below 2.35, upgrade via your system package manager. `sparse-checkout` with the
`--filter=blob:none` flag requires git 2.36+ for best performance, but 2.35 is the
functional minimum.

### Pre-commit hooks fail on first run

Generated files are deliberately minimal. If `ruff` flags something in the archetype
itself, open a GitHub issue against `deagentic/cornerstone` with the exact error. Do
not bypass hooks with `--no-verify`.

---

## Next Steps

| Goal | Guide |
|---|---|
| Learn every CLI command and flag | [`./cli-reference.md`](./cli-reference.md) |
| Understand starters and skills sync | [`./starters-and-skills.md`](./starters-and-skills.md) |
| Run a pipeline (Archaeology, TDD+BDD) | [`./pipelines.md`](./pipelines.md) |
| Configure governance gates and telemetry | [`./governance-and-telemetry.md`](./governance-and-telemetry.md) |
