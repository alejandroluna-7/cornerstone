# ADR-0081: SonarQube Quality Remediation and Architectural Refactoring

## Status

Accepted

## Context

A recent SonarQube scan of the `DAGENTIC-CornerStone` project identified several code smells, security vulnerabilities, and technical debt items. These findings include:
- Redundant exception handling in `sync.py`.
- Mypy type mismatches in `patterns.py`.
- Plaintext API tokens committed in `.mcp.json`.
- Broken CI references in the `graph-service` subproject.
- High cognitive complexity in several runtime modules (`rtk.py`, `detect.py`, `adr.py`, `adopt.py`) due to excessive return statements and function arguments.

## Decision

We have implemented a comprehensive quality remediation phase:
1.  **Security:** Sanitized plaintext credentials in `.mcp.json` by replacing them with environment variable references.
2.  **Logic Fixes:** Removed redundant exception classes from `sync.py` and added explicit type hints to `patterns.py`.
3.  **CI Reliability:** Corrected the path to the root `adr_gate.py` in the `graph-service` GitHub Actions workflow.
4.  **Refactoring:**
    *   `rtk.py`: Grouped status fields into a single dictionary to reduce function parameter counts and local variable proliferation.
    *   `detect.py`: Refactored language detection into a loop-based implementation to reduce return statement counts.
    *   `adr.py` & `adopt.py`: Consolidated logical branches to reduce return statement counts.
    *   `doctor.py`: Replaced broad `Exception` catches with specific error types.
5.  **Coverage:** Added missing unit tests to close coverage gaps in core CLI and runtime modules.

## Rationale

Adhering to SonarQube quality gates and maintaining low cognitive complexity is essential for the long-term sustainability of the framework. Security remediation is a zero-tolerance mandate. By refactoring these modules, we ensure the codebase remains readable and maintainable by both human engineers and AI agents.
