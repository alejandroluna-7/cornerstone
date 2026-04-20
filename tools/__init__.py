"""
tools — Cornerstone Agentic CI utility scripts.

This package collects the operational tooling that drives the Cornerstone
template lifecycle.  Each module is designed to be invoked directly as a
CLI script **or** imported by CI pipelines and pre-commit hooks.

Modules
-------
cornerstone
    The ``cornerstone status`` CLI command (ADR-0016).  Verifies that the
    four pillars of a healthy agentic project are in place: a populated
    ``.env`` file, a reachable observability service, GitHub CLI
    authentication, and a fresh agent-skills sync stamp.

check_atomic_commit
    Git ``commit-msg`` hook that enforces the one-feature-per-commit policy
    (ADR-0014).  Validates Conventional Commits format and detects bundled
    concerns in the message body.

gitops_gate
    Pre-tool-use hook that intercepts Bash calls matching forbidden git/gh
    patterns (ADR-0047).  Emits a WARN permissionDecision with a remediation
    message; agents may bypass with ``[skip-gitops]``.  Bypass and warn events
    are appended to ``.gitops-gate.log``.

generate_stubs
    Spec-driven stub generator that reads ``.feature`` files and scaffolds
    Hexagonal Architecture skeletons (domain, ports, inbound adapter,
    outbound adapter) to bootstrap new bounded contexts rapidly.

refactor_agents
    Idempotent injector that stamps the standard
    *Collaboration & Learning Mandate* section into every ``SKILL.md``
    file under ``.agents/skills/``, keeping the distributed agent team
    aligned to the same collaborative philosophy.
"""
