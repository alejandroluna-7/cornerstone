# ADR-0108 — RTK Pre-built Binary Download (`--method binary`)

**Status:** Accepted
**Date:** 2026-05-21
**Supersedes:** ADR-0058 Open Question #1 (checksum strategy)
**Related:** ADR-0058 (RTK Integration), ADR-0061

---

## Context

ADR-0058 §1a defines three installation methods for RTK: `cargo`, `local`, and `binary`.
The `binary` method downloads a pre-built release artifact from GitHub Releases and is the
only method that does **not** require Rust to be installed on the developer's machine.

As of ADR-0058 the binary method was stubbed with the comment:

> `--method binary is not yet implemented — ADR-0058 Open Question #1 must be resolved.`

Open Question #1 asked: *Where should SHA-256 checksums live — pinned in a repo file
(`tools/rtk_checksums.json`) or caller-supplied (`--verify-sha256`)?*

The question blocked implementation because:
- A pinned checksums file would need to be updated every time RTK releases — maintenance overhead.
- Bundling checksums without an automated update mechanism silently drifts out of date.

## Decision

### Checksum strategy: caller-supplied, optional

Checksums are **not** pinned in the repository. Instead, the `--verify-sha256` flag lets
callers supply a known-good hash:

```
cornerstone rtk install --method binary --verify-sha256 <sha256hex>
```

If `--verify-sha256` is omitted the download proceeds without verification (standard for
developer toolchain installers — `curl | sh` pattern). Security-conscious teams or CI
pipelines can supply the hash; interactive developers can omit it.

This resolves the maintenance burden (no file to update) while preserving the option
for pin-and-verify workflows.

### Platform detection

Platform strings follow the naming used in RTK GitHub Releases:

| Python `(system, machine)` | Platform string |
|---|---|
| `(Linux, x86_64)` | `linux-x64` |
| `(Linux, aarch64)` | `linux-arm64` |
| `(Darwin, x86_64)` | `macos-x64` |
| `(Darwin, arm64)` | `macos-arm64` |
| `(Windows, AMD64)` | `windows-x64` |

Unknown combinations return `None` and the download is aborted with a clear error.

### Version resolution

When `--version latest` is specified the implementation queries:

```
GET https://api.github.com/repos/rtk-ai/rtk/releases/latest
```

and extracts `tag_name` (e.g. `v0.4.2` → `0.4.2`). On network failure the install
aborts — we do not silently fall back to a hardcoded version.

### Download URL

```
https://github.com/rtk-ai/rtk/releases/download/v{version}/rtk-{platform}.tar.gz
```

The archive is extracted to a temporary directory and the `rtk` binary is moved to
`--dest` (default `~/.local/bin/rtk`).

### Default method changes from `cargo` to `binary`

The CLI default for `cornerstone rtk install --method` changes from `cargo` to `binary`.
This eliminates the Rust toolchain requirement for the standard install path.

## Consequences

- Developers without Rust can install RTK via `cornerstone rtk install` (no flags needed).
- `--method cargo` remains available for teams that prefer building from source.
- Security-conscious CI pipelines pass `--verify-sha256` to lock the artifact.
- `tests/test_runtime_rtk.py::test_install_rtk_binary_method_returns_1` is deleted; new
  tests cover platform detection, version resolution, and download success/failure paths.

## Implementation notes

- HTTP downloads use `urllib.request` (stdlib only — no new dependency).
- `tarfile` (stdlib) handles extraction.
- Network calls are testable via `unittest.mock.patch`.
