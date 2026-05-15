# FM-06 Implementation Spec: Keystone KDB Embedding Fallback

**Status:** Draft — Requires ADR before implementation
**Priority:** Critical
**Related ADRs:** TBD
**Related architecture:** `docs/architecture/learning_protocol_kdb.mermaid`
**Related source files:**
  - `keystone/keystone/src/keystone/adapters/gemini_embed_adapter.py`
  - `keystone/keystone/src/keystone/domain/search.py`
  - `keystone/keystone/src/keystone/domain/wiki.py`

---

## 1. Problem Statement

Keystone KDB semantic search depends entirely on `GeminiEmbedAdapter`, which calls
`text-embedding-004` from Google to produce embedding vectors. This creates a single point of
failure (SPOF) at three levels:

**Level 1 — API availability.** If the Gemini API is unreachable (outage, rate limit, expired key),
`hybrid_search()` receives zero-length query vectors for all pages missing embeddings. The RRF
fusion still runs, but semantic scores are all 0.0. The search silently degrades to BM25-only
behavior, but without any indication to the caller that degradation has occurred.

**Level 2 — Model deprecation.** Google deprecated `embedding-001` in August 2024. All vectors
produced by `embedding-001` became incompatible with its replacement because the embedding space
changed. The same will happen to `text-embedding-004`. When it is deprecated:
- Existing `kb-XXXX.md` files have frontmatter embedding vectors (or stored separately in the
  SearchEngine embeddings map) in the old embedding space.
- New ingestions use the replacement model's embedding space.
- Cosine similarity between old-space and new-space vectors is undefined (returns misleading scores).
- Result: search results become corrupted without any error.

**Level 3 — Dimension mismatch.** The `crisol_gateway.mermaid` diagram and some documentation
reference `vector[3072]`, while the actual `GeminiEmbedAdapter` uses `EMBEDDING_DIMENSION = 768`
(the native output of `text-embedding-004`). The 3072 dimension was associated with `embedding-001`.
This historical inconsistency in documentation confirms that a dimension change HAS already occurred
in this project's history. No migration tooling exists to handle the next occurrence.

**Current state of BM25:** BM25 is already implemented in `domain/search.py`. The `SearchEngine`
computes BM25 scores in `hybrid_search()` (lines 81–88). The gap is that when
`query_vector` is empty or all-zero, the RRF fusion still attempts semantic ranking (returning
0.0 for all pages), producing a combined score that is half-BM25, half-meaningless-zeros, rather
than pure BM25.

---

## 2. Goals

- Detect embedding adapter failure and degrade gracefully to BM25-only search.
- Log and surface degradation events so operators know search quality has dropped.
- Add vector schema versioning to `WikiPage` so the re-embedding migration tool can detect
  incompatible vectors.
- Provide a migration CLI command that re-embeds all pages under a new model.
- Define the `EmbeddingAdapter` protocol so alternative adapters (local, OpenAI, Cohere) can be
  plugged in without modifying `SearchEngine`.

## 3. Non-Goals

- Does not implement alternative embedding adapters beyond `GeminiEmbedAdapter` and `NullEmbedAdapter`.
  The protocol makes them pluggable; building them is out of scope.
- Does not add a persistent vector database. Embedding vectors remain in the `embeddings_map` dict
  loaded into `SearchEngine` at startup, and in the `WikiPage` frontmatter as a serialization cache.
- Does not change the BM25 algorithm or the RRF fusion formula.

---

## 4. `EmbeddingAdapter` Protocol

```python
# keystone/keystone/src/keystone/ports/embedding.py

from typing import Protocol, runtime_checkable


@runtime_checkable
class EmbeddingAdapter(Protocol):
    """
    Protocol for embedding adapters consumed by SearchEngine.

    Implementations must be stateless with respect to the text being embedded.
    An adapter instance may be shared across threads.

    is_available() should be cheap (no network call). Implementations should
    cache the availability state and refresh it lazily (e.g., after N failures).
    """

    def embed(self, text: str) -> list[float] | None:
        """
        Generates a semantic embedding vector for `text`.

        Returns:
            list[float]: Embedding vector of length model_dimension().
            None: Adapter is unavailable or the call failed. Callers MUST
                  handle None — they must not treat it as a zero vector.

        Implementations must NOT raise. All errors are represented by
        returning None. Callers use is_available() to distinguish
        transient unavailability from a broken adapter.
        """
        ...

    def is_available(self) -> bool:
        """
        Returns True if the adapter is currently able to produce embeddings.
        Must not make a network call on every invocation; use cached state.
        """
        ...

    def model_id(self) -> str:
        """
        Returns the canonical model identifier string.
        Example: "text-embedding-004", "text-embedding-3-large", "nomic-embed-text-v1"
        Used for schema versioning in WikiPage.embedding_model.
        """
        ...

    def model_dimension(self) -> int:
        """
        Returns the fixed output dimension of this model.
        Example: 768 for text-embedding-004, 3072 for embedding-001 (deprecated).
        Used for schema versioning in WikiPage.embedding_dim.
        """
        ...
```

---

## 5. `GeminiEmbedAdapter` (Updated)

The existing `GeminiEmbedAdapter` is updated to implement the `EmbeddingAdapter` protocol.

Key changes from the current implementation (`gemini_embed_adapter.py`):

1. `embed()` returns `list[float] | None` instead of `list[float]`. It catches all exceptions
   and returns `None` rather than a zero vector. Zero vectors are semantically misleading
   (they would cosine-similarity to 0.0 with everything, polluting RRF results).

2. `is_available()` caches the last successful/failed call timestamp. Returns `False` for
   60 seconds after any API failure (backoff window), avoiding repeated API calls during an outage.

3. `model_id()` returns `"text-embedding-004"`.

4. `model_dimension()` returns `768`. (Note: `embedding-001` returned `3072`. Any existing
   `wiki/` files with 3072-dimension vectors are incompatible with the current adapter and must
   be re-embedded. The migration tool in section 10 handles this.)

```python
# Updated signature only — full implementation follows from the protocol

class GeminiEmbedAdapter:
    MODEL_ID = "text-embedding-004"
    MODEL_DIMENSION = 768  # Native output dimension of text-embedding-004

    def embed(self, text: str) -> list[float] | None:
        try:
            response = self.client.models.embed_content(
                model=self.MODEL_ID, contents=text
            )
            if not response.embeddings or not response.embeddings[0].values:
                self._record_failure()
                return None
            self._record_success()
            return [float(x) for x in response.embeddings[0].values]
        except Exception:
            self._record_failure()
            return None

    def is_available(self) -> bool:
        return self._consecutive_failures < self.FAILURE_THRESHOLD

    def model_id(self) -> str:
        return self.MODEL_ID

    def model_dimension(self) -> int:
        return self.MODEL_DIMENSION
```

---

## 6. `NullEmbedAdapter`

```python
# keystone/keystone/src/keystone/adapters/null_embed_adapter.py

class NullEmbedAdapter:
    """
    No-op embedding adapter. Always returns None from embed().

    Use cases:
    - Force BM25-only mode during testing.
    - Placeholder when no embedding provider is configured.
    - Returned by CachedEmbedAdapter after the failure threshold is exceeded.
    """

    def embed(self, text: str) -> list[float] | None:
        return None

    def is_available(self) -> bool:
        return False

    def model_id(self) -> str:
        return "null"

    def model_dimension(self) -> int:
        return 0
```

---

## 7. `CachedEmbedAdapter`

```python
# keystone/keystone/src/keystone/adapters/cached_embed_adapter.py

import hashlib
import time
import logging
from collections import OrderedDict
from keystone.ports.embedding import EmbeddingAdapter
from keystone.adapters.null_embed_adapter import NullEmbedAdapter

logger = logging.getLogger(__name__)

_SENTINEL_NONE = object()  # Distinguishes "cached None" from "not in cache"


class CachedEmbedAdapter:
    """
    Wrapper adapter that adds:
    1. Content-hash-based caching (avoids re-embedding identical text).
    2. Retry with exponential backoff on transient failures.
    3. Automatic fallback to NullEmbedAdapter after FAILURE_THRESHOLD consecutive failures.

    The cache is in-memory and not persisted across process restarts.
    For persistent caching, the caller should store vectors in WikiPage.embedding_vector.
    """

    FAILURE_THRESHOLD: int = 5
    # After this many consecutive failures, delegate to NullEmbedAdapter permanently.

    MAX_CACHE_SIZE: int = 1024
    # LRU cache size. Each entry is a list[float] of ~3KB (768 floats * 4 bytes).
    # 1024 entries ≈ 3MB RAM — acceptable for a single-node deployment.

    BACKOFF_SECONDS: list[float] = [1.0, 2.0, 4.0]
    # Wait times between retries on failure. len() must be < FAILURE_THRESHOLD.

    def __init__(self, delegate: EmbeddingAdapter) -> None:
        self._delegate = delegate
        self._cache: OrderedDict[str, list[float] | object] = OrderedDict()
        self._consecutive_failures: int = 0
        self._fallback: NullEmbedAdapter = NullEmbedAdapter()
        self._degraded: bool = False

    def embed(self, text: str) -> list[float] | None:
        if self._degraded:
            return self._fallback.embed(text)

        cache_key = hashlib.sha256(text.encode()).hexdigest()
        if cache_key in self._cache:
            cached = self._cache[cache_key]
            self._cache.move_to_end(cache_key)  # LRU update
            return None if cached is _SENTINEL_NONE else cached  # type: ignore[return-value]

        vector = self._embed_with_retry(text)

        # Evict oldest entry if cache is full
        if len(self._cache) >= self.MAX_CACHE_SIZE:
            self._cache.popitem(last=False)

        self._cache[cache_key] = vector if vector is not None else _SENTINEL_NONE
        return vector

    def _embed_with_retry(self, text: str) -> list[float] | None:
        for attempt, wait in enumerate(self.BACKOFF_SECONDS + [0.0]):
            result = self._delegate.embed(text)
            if result is not None:
                self._consecutive_failures = 0
                return result
            self._consecutive_failures += 1
            if self._consecutive_failures >= self.FAILURE_THRESHOLD:
                logger.error(
                    "CachedEmbedAdapter: %d consecutive failures from %s. "
                    "Switching to BM25-only mode (NullEmbedAdapter).",
                    self._consecutive_failures,
                    self._delegate.model_id(),
                )
                self._degraded = True
                return None
            if wait > 0:
                time.sleep(wait)
        return None

    def is_available(self) -> bool:
        return not self._degraded and self._delegate.is_available()

    def model_id(self) -> str:
        return self._delegate.model_id() if not self._degraded else "null"

    def model_dimension(self) -> int:
        return self._delegate.model_dimension() if not self._degraded else 0
```

---

## 8. `WikiPage` Schema Changes

**Breaking change:** `WikiPage` uses `extra='forbid'`. Adding new fields requires a schema migration
for all existing `wiki/kb-XXXX.md` files. The migration tool (section 10) handles this.

```python
# keystone/keystone/src/keystone/domain/wiki.py (updated)

from typing import Literal, Optional, List
from pydantic import BaseModel, Field, ConfigDict
import datetime


class WikiPage(BaseModel):
    model_config = ConfigDict(extra='forbid')

    # ... all existing fields unchanged ...

    # New fields (FM-06) — Optional with defaults for backward compatibility
    # during migration. After migration, these should be required.
    embedding_model: str | None = Field(
        None,
        description=(
            "Model ID used to generate the embedding vector for this page. "
            "Example: 'text-embedding-004'. None means the page has not been embedded. "
            "SearchEngine must reject vectors from pages whose embedding_model differs "
            "from the active adapter's model_id()."
        ),
    )
    embedding_dim: int | None = Field(
        None,
        description=(
            "Dimension of the embedding vector. Must match the active adapter's "
            "model_dimension(). Stored alongside embedding_model for fast mismatch detection "
            "without loading the full vector. "
            "Historical values: 3072 (embedding-001, deprecated), 768 (text-embedding-004)."
        ),
    )
```

**Mismatch detection in `SearchEngine`:**

When loading `embeddings_map` from stored pages, the server MUST filter out vectors whose
`embedding_model` does not match the active adapter's `model_id()`:

```python
def _filter_compatible_embeddings(
    pages: list[WikiPage],
    embeddings_map: dict[str, list[float]],
    active_model_id: str,
) -> dict[str, list[float]]:
    """
    Returns a filtered embeddings_map containing only entries whose
    source page has a matching embedding_model.

    Incompatible vectors are excluded (not an error; they simply fall back to
    BM25 for those pages until re-embedding runs).
    """
    compatible_ids = {
        page.id
        for page in pages
        if page.embedding_model == active_model_id
    }
    excluded_count = len(embeddings_map) - len(compatible_ids & embeddings_map.keys())
    if excluded_count > 0:
        logger.warning(
            "SearchEngine: %d pages have incompatible embedding model. "
            "They will use BM25-only scoring until re-embedded. "
            "Run: cornerstone keystone re-embed --model %s",
            excluded_count,
            active_model_id,
        )
    return {k: v for k, v in embeddings_map.items() if k in compatible_ids}
```

---

## 9. `SearchEngine.hybrid_search()` Changes

The method signature changes to accept an optional query vector:

```python
def hybrid_search(
    self,
    query_text: str,
    query_vector: list[float] | None,  # None = BM25-only mode
    rrf_k: int = 60,
) -> list[WikiPage]:
    """
    Performs Hybrid Search using Reciprocal Rank Fusion (RRF).

    When query_vector is None OR the adapter is unavailable:
    - Semantic ranking is skipped entirely (not assigned 0.0 scores).
    - BM25 scores are normalized to [0, 1] and returned as the sole ranking.
    - A degradation warning is logged once per SearchEngine instance per session.

    This is a behavior change from the current implementation, which assigns
    semantic scores of 0.0 when query_vector is empty (subtly biasing RRF).
    """
    if query_vector is None:
        return self._bm25_only_search(query_text)

    # ... existing RRF logic for when query_vector is present ...
```

```python
def _bm25_only_search(self, query_text: str) -> list[WikiPage]:
    """
    Pure BM25 search. Used when embedding adapter is unavailable.
    BM25 scores are normalized to [0, 1] for consistent result ordering.
    """
    with self._lock:
        if not self.pages or not self.bm25:
            return []
        pages_snapshot = list(self.pages)
        bm25_snapshot = self.bm25

    tokenized_query = query_text.lower().split()
    raw_scores = bm25_snapshot.get_scores(tokenized_query)

    max_score = max(raw_scores) if max(raw_scores) > 0 else 1.0
    normalized = [(i, s / max_score) for i, s in enumerate(raw_scores)]
    ranked = sorted(normalized, key=lambda x: x[1], reverse=True)

    if not self._degradation_logged:
        logger.warning(
            "SearchEngine: operating in BM25-only mode (embedding adapter unavailable). "
            "Semantic search is disabled. Re-enable by restoring the embedding adapter."
        )
        self._degradation_logged = True

    return [pages_snapshot[i] for i, _ in ranked]
```

The `_degradation_logged` flag ensures the warning is emitted once per SearchEngine instance, not
on every search call.

---

## 10. Re-Embedding Migration Tool

### CLI Command

```
cornerstone keystone re-embed --model <new-model-id> [--dry-run] [--batch-size N]
```

### Behavior

1. Load all `wiki/kb-XXXX.md` files from the KDB base path.
2. Filter pages whose `embedding_model` is absent or does not match `<new-model-id>`.
3. For each such page, call the active `EmbeddingAdapter.embed(page.content)`.
4. On success: update `WikiPage.embedding_model = <new-model-id>`,
   `WikiPage.embedding_dim = adapter.model_dimension()`.
5. Write to a temp path first, then `os.replace()` (atomic, same as `FSAdapter.save_page()`).
6. On failure: log the error, skip the page, continue with the rest. Report failures at the end.

**Atomicity guarantee:** The migration writes each page individually (not in a transaction).
If the process is interrupted mid-migration, the partially-migrated state is recoverable: the next
run re-embeds only pages that still have the old `embedding_model`. This is idempotent.

### `--dry-run`

Reports how many pages would be re-embedded and what the estimated cost is (based on character
count × known per-token rates for the target model), without making any API calls or writes.

### Implementation Sketch

```python
# cornerstone/cli/commands/keystone.py

import click
from pathlib import Path
from keystone.adapters.fs_adapter import FSAdapter
from keystone.adapters.cached_embed_adapter import CachedEmbedAdapter
from keystone.adapters.gemini_embed_adapter import GeminiEmbedAdapter


@click.command("re-embed")
@click.option("--model", required=True, help="Target embedding model ID")
@click.option("--dry-run", is_flag=True, default=False)
@click.option("--batch-size", default=50, show_default=True)
@click.pass_context
def re_embed(ctx: click.Context, model: str, dry_run: bool, batch_size: int) -> None:
    """
    Re-embed all KDB wiki pages using the specified model.

    Safe to interrupt and resume: already-migrated pages are skipped.
    """
    kdb_path = Path(ctx.obj["kdb_base_path"])
    adapter = CachedEmbedAdapter(GeminiEmbedAdapter())
    # In future: adapter = resolve_adapter(model) to support non-Gemini models

    fs = FSAdapter(kdb_path)
    pages = [fs.load_page(p) for p in kdb_path.glob("wiki/kb-*.md")]
    to_migrate = [p for p in pages if p.embedding_model != model]

    click.echo(f"Pages to re-embed: {len(to_migrate)} / {len(pages)}")

    if dry_run:
        total_chars = sum(len(p.content) for p in to_migrate)
        click.echo(f"Estimated characters: {total_chars:,}")
        return

    failed = []
    for i in range(0, len(to_migrate), batch_size):
        batch = to_migrate[i:i + batch_size]
        for page in batch:
            vector = adapter.embed(page.title + " " + page.content)
            if vector is None:
                failed.append(page.id)
                continue
            updated = page.model_copy(update={
                "embedding_model": model,
                "embedding_dim": len(vector),
            })
            fs.save_page(f"wiki/{page.id}.md", updated)
        click.echo(f"Processed {min(i + batch_size, len(to_migrate))}/{len(to_migrate)}")

    if failed:
        click.echo(f"Failed to re-embed {len(failed)} pages: {failed}", err=True)
        raise SystemExit(1)
    click.echo("Re-embedding complete.")
```

---

## 11. Degradation Telemetry

The following telemetry events MUST be emitted (via existing telemetry pipeline):

| Event | When | Fields |
|---|---|---|
| `kdb.embedding_degraded` | CachedEmbedAdapter switches to NullEmbedAdapter | `model_id`, `failure_count` |
| `kdb.search_bm25_only` | `_bm25_only_search()` is called | `query_length_chars` |
| `kdb.reembed_started` | Migration tool starts | `model_id`, `page_count` |
| `kdb.reembed_completed` | Migration tool finishes | `model_id`, `success_count`, `failure_count` |
| `kdb.vector_model_mismatch` | Incompatible vectors detected at startup | `active_model_id`, `incompatible_count` |

---

## 12. Testing Requirements

All new tests in `keystone/keystone/tests/unit/test_embedding_adapters.py` and
`keystone/keystone/tests/integration/test_bm25_fallback.py`.

- Unit tests:
  - `NullEmbedAdapter.embed()` always returns None.
  - `NullEmbedAdapter.is_available()` always returns False.
  - `CachedEmbedAdapter`: second call with identical text returns cached result without calling delegate.
  - `CachedEmbedAdapter`: after FAILURE_THRESHOLD failures, `is_available()` returns False and all
    subsequent `embed()` calls return None without calling delegate.
  - `CachedEmbedAdapter`: LRU eviction: 1025th unique text evicts oldest entry.
  - `_filter_compatible_embeddings()`: vector with `embedding_model="embedding-001"` is excluded
    when active model is `"text-embedding-004"`. Log warning is emitted.
  - `WikiPage` schema: `embedding_model=None` is valid (for legacy pages pre-migration).
  - `WikiPage` schema: `embedding_model="unknown-model"` is valid (no enum restriction — future-proof).

- Fallback behavior tests:
  - `SearchEngine.hybrid_search(query_text, query_vector=None)` returns BM25-ranked results.
  - Results in BM25-only mode match the expected BM25 ranking (not randomized).
  - Degradation warning is logged exactly once per SearchEngine instance, not per call.
  - `hybrid_search()` with a valid `query_vector` continues to use RRF (not BM25-only).

- Migration tool tests (integration, requires temp filesystem):
  - `re-embed --dry-run` reports correct page count and does not write any files.
  - `re-embed` updates `embedding_model` and `embedding_dim` for all pages with wrong model.
  - `re-embed` skips pages already on the target model (idempotent).
  - `re-embed` continues after a single page failure and reports failures at end.
  - Interrupted migration (kill process mid-run): remaining pages have original `embedding_model`;
    re-running completes the migration.

---

## 13. Open Questions (for ADR phase)

1. Should `embedding_vector` itself be stored in the `WikiPage` frontmatter (as a YAML list),
   or only in the in-memory `embeddings_map`? Storing in frontmatter makes it portable across
   restarts without re-embedding, but bloats wiki files significantly (768 floats ≈ 6KB per page).
2. What is the correct FAILURE_THRESHOLD for `CachedEmbedAdapter`? 5 is a starting point. A
   transient network hiccup should not switch the system to BM25-only mode permanently within
   a single agent session.
3. Should re-embedding be a background process triggered by `kdb.vector_model_mismatch` telemetry,
   or always a manual `cornerstone keystone re-embed` command?
4. When the active adapter is `NullEmbedAdapter`, should new ingestions still store `WikiPage`
   entries without embeddings (allowing re-embed later), or should ingestion be blocked?

---

## 14. References

- `keystone/keystone/src/keystone/adapters/gemini_embed_adapter.py` — current implementation
- `keystone/keystone/src/keystone/domain/search.py` — current `SearchEngine` and BM25 integration
- `keystone/keystone/src/keystone/domain/wiki.py` — `WikiPage` Pydantic model (extra='forbid')
- `docs/architecture/learning_protocol_kdb.mermaid` — KDB ingestion pipeline
- `fm-03-knowledge-bridge-serialization.md` — `FSAdapter` changes that interact with this spec
- Google AI: `text-embedding-004` model card and deprecation policy
