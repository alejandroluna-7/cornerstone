# ADR-0056: `cornerstone upgrade --yes` — Non-Interactive Flag for Upgrade Command

**Status:** Accepted
**Deciders:** Juan Jose Alban Ortiz
**Date:** 2026-04-16

## Context

`cornerstone upgrade` calls `input()` to confirm before installing. When run without a TTY (hooks, CI, piped commands), this raises `EOFError` and exits with an unhandled traceback instead of a clean error message.

## Decision

Add `--yes` / `-y` flag to `cornerstone upgrade` that skips the confirmation prompt. Wrap the existing `input()` call to catch `EOFError` and print an actionable message pointing to `--yes`.

## Rationale

The fix is additive (new optional flag, no breaking change). The EOFError crash is a bug, not intentional behavior. Non-interactive upgrade is a standard pattern (`apt-get -y`, `pip install --yes`).
