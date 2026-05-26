"""Outbound adapters package for Cornerstone CLI (ADR-0091). # [skip-adr]"""

from __future__ import annotations

from cornerstone.adapters.outbound.adapters import (
    CookiecutterTemplateEngineAdapter,
    SubprocessGitHubCliAdapter,
    SubprocessGitAdapter,
    SubprocessProcessAdapter,
    UrllibHttpAdapter,
)

__all__ = [
    "SubprocessProcessAdapter",
    "SubprocessGitAdapter",
    "SubprocessGitHubCliAdapter",
    "UrllibHttpAdapter",
    "CookiecutterTemplateEngineAdapter",
]
