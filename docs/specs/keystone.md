# Spec: keystone/ (submodule)

| Field | Value |
|---|---|
| **Repository** | `keystone/` (git submodule within the Cornerstone monorepo) |
| **Starter** | `api` |
| **Wave** | 2 |
| **Status** | Active — normalisation required |
| **Related ADRs** | ADR-0013, ADR-0042, ADR-0050, ADR-0052, ADR-0058, ADR-0061, ADR-0083, ADR-0085, ADR-0086 |

---

## 1. Purpose

`keystone` is the centralised Knowledge Database (KDB) for the Cornerstone ecosystem. It stores, searches, and serves engineering knowledge: Architecture Decision Records, skill patterns, architectural patterns, and organisational conventions. AI agents query it via MCP tools to retrieve context before acting.

The submodule boundary is intentional: `keystone` has its own release cadence, its own test suite, and its own ADR ledger. It is a dependency of the Cornerstone runtime MCP server, not the other way around.

### 1.1 Distinction from crisol-context-mcp

| Layer | Repository | Domain | Audience |
|---|---|---|---|
| Engineering knowledge | `keystone/` | ADRs, skills, patterns, architectural decisions | Developers, AI agents |
| Operational knowledge | `crisol-context-mcp` | Policies, processes, team references | All staff, AI agents |

`keystone` does not store HR policies or financial procedures. `crisol-context-mcp` does not store ADRs or skill definitions.

---

## 2. Architecture

### 2.1 Hexagonal architecture

```
keystone/
  src/
    keystone/
      domain/
        wiki.py             # WikiPage entity and value objects
        search.py           # search port (interface)
      ports/
        kdb_port.py         # KDB read/write port interface
        embed_port.py       # embedding port interface
      adapters/
        inbound/
          mcp_tools.py      # MCP surface tools (@mcp.tool decorators)
        outbound/
          fs_adapter.py     # filesystem adapter: wiki/kb-XXXX.md
          gemini_embed_adapter.py  # Gemini text-embedding-004
          bm25_adapter.py   # BM25 search (rank_bm25 library)
          hybrid_search.py  # combines BM25 + semantic results
  tests/
    unit/
      test_wiki_domain.py
      test_search_domain.py
      test_fs_adapter.py
      test_bm25_adapter.py
      test_hybrid_search.py
      test_gemini_embed_adapter.py
    integration/
      test_mcp_tools.py
      test_fallback_search.py    # BM25-only path when Gemini unavailable
```

### 2.2 WikiPage domain model

```python
# domain/wiki.py

from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

class Scope(str, Enum):
    ORG = "org"
    PROJECT = "project"
    TEAM = "team"

class Confidence(str, Enum):
    VERIFIED = "verified"
    HYPOTHESIS = "hypothesis"
    DEPRECATED = "deprecated"

@dataclass
class WikiPage:
    id: str                          # kb-XXXX (zero-padded, 4 digits)
    title: str
    content: str                     # Markdown body
    scope: Scope
    confidence: Confidence
    domain_tags: list[str]           # e.g., ["architecture", "security"]
    stack_tags: list[str]            # e.g., ["python", "fastapi", "bigquery"]
    created_at: datetime
    updated_at: datetime
    author: Optional[str] = None
    project: Optional[str] = None   # required when scope == PROJECT
    team: Optional[str] = None      # required when scope == TEAM
    embedding: Optional[list[float]] = field(default=None, repr=False)
                                    # vector[3072] — Gemini text-embedding-004
```

**WikiPage file format** (`wiki/kb-XXXX.md`):

```markdown
---
id: kb-0001
title: "Hexagonal Architecture Standard"
scope: org
confidence: verified
domain_tags: [architecture]
stack_tags: [python]
created_at: "2026-01-15T10:00:00Z"
updated_at: "2026-03-20T14:30:00Z"
author: "<author-name>"
---

# Hexagonal Architecture Standard

<Markdown body>
```

### 2.3 Search engine — hybrid BM25 + semantic

The search engine combines two retrieval strategies:

**BM25 (lexical):** Uses `rank_bm25` to index the title and content of all WikiPages at startup. Fast, no external dependency. Returns a relevance score based on term frequency and inverse document frequency.

**Semantic (Gemini `text-embedding-004`):** Embeds the query and each WikiPage into 3072-dimensional vectors. Cosine similarity ranks results. Requires the `GEMINI_API_KEY` environment variable. The embedding is computed once per WikiPage and cached in the `embedding` field of the YAML front matter (serialised as a JSON array in the file). Re-embedding is triggered when the page content changes.

**Hybrid fusion:** Results from BM25 and semantic search are merged using Reciprocal Rank Fusion (RRF) with a configurable weight parameter:

```python
# hybrid_search.py (pseudocode)
def hybrid_search(query: str, top_k: int = 10) -> list[WikiPage]:
    bm25_results = bm25_adapter.search(query, top_k=top_k * 2)
    if gemini_embed_adapter.is_available():
        semantic_results = gemini_embed_adapter.search(query, top_k=top_k * 2)
        return rrf_merge(bm25_results, semantic_results, top_k=top_k)
    # FM-06: Gemini unavailable — BM25-only fallback
    return bm25_results[:top_k]
```

**FM-06:** `gemini_embed_adapter.is_available()` checks for the `GEMINI_API_KEY` environment variable and performs a lightweight connectivity check. If unavailable, the search falls back to BM25-only. This fallback is a hard requirement before v1 — the search surface must never be unavailable solely because Gemini is unreachable.

---

## 3. Interface Contracts

### 3.1 MCP surface tools

**`kdb_search`** — full-text + semantic search over all WikiPages.

```json
// Input
{
  "query": "hexagonal architecture python",
  "top_k": 5,
  "scope": "org",                    // optional filter
  "domain_tags": ["architecture"],   // optional filter
  "stack_tags": []                   // optional filter
}

// Output
{
  "results": [
    {
      "id": "kb-0001",
      "title": "Hexagonal Architecture Standard",
      "scope": "org",
      "confidence": "verified",
      "domain_tags": ["architecture"],
      "stack_tags": ["python"],
      "snippet": "...the domain layer must not import from adapters...",
      "score": 0.92,
      "search_mode": "hybrid"        // "hybrid" | "bm25_fallback"
    }
  ],
  "search_mode": "hybrid",
  "total_results": 1
}
```

**`kdb_get_project_context`** — retrieve all WikiPages scoped to a specific project.

```json
// Input
{"project": "<project-slug>", "confidence": "verified"}

// Output
{
  "project": "<project-slug>",
  "pages": [
    {
      "id": "kb-0042",
      "title": "Project Architecture Overview",
      "scope": "project",
      "confidence": "verified",
      "content": "<full markdown body>"
    }
  ]
}
```

**`kdb_get_org_adr`** — retrieve a specific ADR by number from the org-level knowledge base.

```json
// Input
{"adr_number": 13}

// Output
{
  "id": "kb-0013",
  "title": "ADR-0013: Hexagonal Architecture Standard",
  "scope": "org",
  "confidence": "verified",
  "content": "<full ADR markdown>"
}
```

**`kdb_list_patterns`** — list all verified architectural patterns.

```json
// Input
{"domain_tags": ["security"], "stack_tags": [], "confidence": "verified"}

// Output
{
  "patterns": [
    {
      "id": "kb-0077",
      "title": "JWT Validation Pattern",
      "scope": "org",
      "confidence": "verified",
      "domain_tags": ["security"],
      "stack_tags": ["fastapi", "python"],
      "snippet": "...validate JWT at the adapter boundary, not the domain..."
    }
  ],
  "total": 1
}
```

### 3.2 RBAC model (scope-based)

| Scope | Token requirement | Read | Write |
|---|---|---|---|
| `org` | Any valid Cornerstone project token | Yes | No (requires org admin token) |
| `project` | Project membership token for the specific project | Yes | Yes (project contributors) |
| `team` | Team membership token | Yes | Yes (team members) |

Write access to `org`-scoped pages is restricted to the Cornerstone maintainer team. All write operations are serialised (see FM-03).

### 3.3 Health endpoint

```
GET /health
```

Response (200 OK):

```json
{
  "status": "ok",
  "version": "<semver>",
  "search_mode": "hybrid",           // "hybrid" | "bm25_fallback"
  "pages_indexed": 142,
  "embedding_model": "text-embedding-004"
}
```

The `search_mode` field reflects the current state: if Gemini is unreachable, it returns `"bm25_fallback"`.

---

## 4. FM-03: Write Serialisation

**Problem:** The `fs_adapter.py` writes WikiPages to Markdown files on disk. If two concurrent write operations target the same file, the last writer wins and the earlier write is silently dropped. This is a data-corruption risk for org-scoped pages that may be updated by multiple agents simultaneously.

**Required mitigation (must be implemented before v1):**

Option A — File locking (simpler, suitable for single-instance deployments):

```python
# fs_adapter.py
import fcntl

def write_page(page: WikiPage) -> None:
    path = _page_path(page.id)
    with open(path, "a") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        try:
            _write_markdown(path, page)
        finally:
            fcntl.flock(lock_file, fcntl.LOCK_UN)
```

Option B — Write queue (suitable for multi-instance deployments):

A Redis or Cloud Tasks queue serialises write operations. The MCP write tools enqueue the operation and return a job ID. The client polls for completion.

**Decision:** Option A is sufficient for Wave 2 (single Cloud Run instance with `max-instances: 1`). Option B is required before scaling to multiple instances. This must be documented as an ADR in the `adrs` ledger branch before v1 is tagged.

---

## 5. FM-06: BM25-Only Fallback

**Problem:** Gemini `text-embedding-004` is the sole embedding provider. If the Gemini API is unavailable (quota exhausted, network partition, API key expired), the search surface returns no results.

**Required mitigation (must be implemented before v1):**

1. `gemini_embed_adapter.py` must implement `is_available() -> bool` that returns `False` on any exception (network error, quota error, invalid key).
2. `hybrid_search.py` must call `is_available()` before attempting semantic search and fall back to BM25-only results.
3. The fallback must be logged at WARNING level with the exception message.
4. The health endpoint must reflect the fallback state in `search_mode`.
5. A test must verify that `kdb_search` returns BM25 results when `GEMINI_API_KEY` is absent or invalid.

```python
# gemini_embed_adapter.py
class GeminiEmbedAdapter:
    def is_available(self) -> bool:
        if not os.getenv("GEMINI_API_KEY"):
            return False
        try:
            # Lightweight ping: embed a single character
            self._embed(".")
            return True
        except Exception:
            logger.warning("Gemini text-embedding-004 unavailable; falling back to BM25")
            return False
```

---

## 6. Quality Requirements

| Gate | Requirement |
|---|---|
| Pre-commit hooks | ruff, ruff-format, ADR gate, public-safety scan, hexagonal check, cognitive complexity |
| CI pipeline | policy-gates → tests → roundtrip → SonarQube |
| Test coverage | >= 90% on domain logic, all adapters, all MCP tools, BM25 fallback path |
| RTK | `cornerstone rtk init --scope project` enabled |
| Branches | `main` <- `staging` <- `feature/*` / `hotfix/*`; permanent `adrs` ledger branch |
| SonarQube gate | No new critical/blocker findings; coverage >= 90% |

### 6.1 Test surface

```
tests/
  unit/
    test_wiki_domain.py          # WikiPage creation, validation, serialisation
    test_search_domain.py        # search port interface compliance
    test_fs_adapter.py           # read/write/list WikiPages; file locking (FM-03)
    test_bm25_adapter.py         # BM25 indexing and search; returns ranked results
    test_hybrid_search.py        # RRF merge logic; FM-06 fallback when Gemini absent
    test_gemini_embed_adapter.py # is_available() returns False on bad key; embedding shape
  integration/
    test_mcp_tools.py            # all four MCP tools return correct output shape
    test_fallback_search.py      # kdb_search returns BM25 results when GEMINI_API_KEY unset
    test_scope_rbac.py           # project-scoped pages not returned for wrong project token
```

---

## 7. Open Gaps

| ID | Description | Status | Mitigation | Owner |
|---|---|---|---|---|
| FM-03 | Knowledge Bridge write operations have no serialisation — concurrent writes corrupt Markdown artifacts | Open | File locking (Option A) must be implemented in `fs_adapter.py` before v1. See section 4. | Keystone team |
| FM-06 | Gemini `text-embedding-004` is a SPOF — if unavailable, search returns nothing | Open | BM25-only fallback must be implemented before v1. See section 5. `is_available()` check must be covered by tests. | Keystone team |

---

## 8. Implementation Checklist

### Repository bootstrap (submodule)

- [ ] Confirm submodule is pinned to a specific commit SHA in the parent `.gitmodules`
- [ ] Enable `cornerstone rtk init --scope project`
- [ ] Create `adrs` ledger branch; write ADR-0001 (local) declaring hexagonal architecture and hybrid search
- [ ] Configure branch protection: `main` and `staging` require 1 review + CI green

### Domain model

- [ ] Implement `WikiPage` dataclass with all fields
- [ ] Implement `wiki/kb-XXXX.md` serialisation/deserialisation in `fs_adapter.py`
- [ ] Define port interfaces (`kdb_port.py`, `embed_port.py`) as Python abstract base classes

### Search engine

- [ ] Implement `bm25_adapter.py` using `rank_bm25`; index built at startup from `wiki/` directory
- [ ] Implement `gemini_embed_adapter.py` with `is_available()` check (FM-06)
- [ ] Implement `hybrid_search.py` with RRF fusion and BM25-only fallback (FM-06)
- [ ] Add embedding cache: re-compute only when page content changes

### Write serialisation (FM-03)

- [ ] Implement file locking in `fs_adapter.py` write path
- [ ] Document single-instance constraint (`max-instances: 1`) in deployment config
- [ ] Write ADR for write serialisation in `adrs` ledger branch

### MCP tools

- [ ] Implement all four MCP tools in `mcp_tools.py`
- [ ] Implement RBAC scope check using project/team token claim
- [ ] Health endpoint reflects `search_mode` state

### Quality gates

- [ ] Pre-commit hooks installed
- [ ] Domain + adapter + MCP tool coverage >= 90%
- [ ] BM25 fallback path covered by dedicated test (FM-06)
- [ ] File locking covered by concurrent-write test (FM-03)
- [ ] SonarQube project created; quality gate >= 90% coverage

### FM resolution

- [ ] FM-03: File locking implemented and tested; ADR written in `adrs` branch
- [ ] FM-06: BM25 fallback implemented, tested, and reflected in health endpoint
