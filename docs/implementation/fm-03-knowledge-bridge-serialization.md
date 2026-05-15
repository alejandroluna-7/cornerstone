# FM-03 Implementation Spec: Knowledge Bridge Write Serialization

**Status:** Draft — Requires ADR before implementation
**Priority:** Blocker
**Related ADRs:** TBD
**Related architecture:** `docs/architecture/learning_protocol_kdb.mermaid`

---

## 1. Problem Statement

Multiple agents can invoke the `learning-protocol` concurrently. Each invocation writes to one or
more of three targets:

- `docs/findings/FINDINGS.md` — raw findings ledger (append-only, sequential entry numbering)
- `docs/knowledge/learning_log.md` — session learning log (append-only, timestamped)
- Keystone KDB via `fs_adapter.py` — writes `wiki/kb-XXXX.md` files (one per WikiPage)

**What is NOT the gap:** `fs_adapter.py` already implements single-writer atomic writes using a
temp file + `os.replace()` pattern (see `keystone/keystone/src/keystone/adapters/fs_adapter.py`,
lines 47–62). `search.py` uses `threading.RLock` for intra-process thread safety (lines 14–16).

**What IS the gap:** These primitives protect only within a single process. When multiple agent CLI
processes run in parallel on the same machine (or across NFS-mounted shared volumes), there is no
cross-process coordination:

1. Two agents both read `FINDINGS.md`, determine the next entry is `F-042`, and both write `F-042`
   with different content. One write is silently lost.
2. Two agents both call `kdb-ingestor` for `kb-0017.md` simultaneously. The temp-file swap races;
   one write lands on top of the other with no error.
3. `learning_log.md` receives interleaved partial writes because Python's `open(path, 'a')` is not
   atomic across processes even on local POSIX filesystems.

**Observed failure modes:** Git conflicts on commit (if agents commit frequently), or silent data
corruption when `learning_log.md` contains truncated lines from a race.

---

## 2. Goals

- Prevent concurrent agents from corrupting `FINDINGS.md`, `learning_log.md`, or KDB wiki files.
- Keep the solution deployable without new infrastructure for the common single-machine case.
- Provide a stronger option for parallel agent swarm deployments.
- Do not change the write API for existing callers more than adding a serializer parameter.

## 3. Non-Goals

- Does not solve distributed consensus across multiple machines with separate filesystems.
  (NFS mounts are in scope as a known shared-filesystem case.)
- Does not rewrite `fs_adapter.py`'s atomic write logic — that is already correct for single-writer.
- Does not add a database. All solutions work on the existing filesystem layout.

---

## 4. Solution Options

### Option A: File-based locking using `portalocker` (RECOMMENDED for v1)

`portalocker` wraps `fcntl.flock` on POSIX and `LockFileEx` on Windows. It provides cross-process
advisory locking on a dedicated lock file (not the target file itself).

**Rationale for selection:**
- Zero new infrastructure. Works on a plain VPS, developer laptop, or NFS mount.
- The dominant concurrency pattern for Cornerstone v1 is 2–4 agents on a single machine.
  `portalocker` handles this reliably with well-understood failure modes.
- The lock is released automatically if the agent process crashes (OS releases `flock`).
- Library is MIT-licensed, actively maintained, used in production systems (e.g., pip).

**Limitations:**
- Advisory locking. A rogue agent that bypasses `WriteSerializer` can still corrupt files.
  Acceptable: all writers go through `WriteSerializer`; there are no out-of-band writers.
- NFS: `fcntl.flock` behavior on NFS depends on `lockd`. Works correctly on NFSv4 with `lockd`.
  On NFSv3, use `portalocker.LOCK_EX | portalocker.LOCK_NB` with a retry loop.

### Option B: Git-commit-based serialization

Agents serialize writes by creating a Git commit to "claim" the write window. Concurrent writers
detect conflicts as merge conflicts during `git commit`.

**Assessment:** Rejected for v1. Git commit latency (50–500ms) is too high for high-frequency
learning-protocol invocations. Merge conflicts are surfaced as errors to the user, not handled
transparently. Commits during agent sessions also pollute Git history with micro-commits.
May be appropriate for batch ingestion pipelines (future).

### Option C: Filesystem queue (Redis or directory-based)

A dedicated queue (Redis or a directory of job files) serializes writes. A single writer process
dequeues and applies writes.

**Assessment:** Rejected for v1. Requires deploying Redis or a long-running daemon process. This
is inconsistent with Cornerstone's "zero extra infrastructure" principle for community deployments.
Revisit if agent swarms exceed 10 concurrent processes writing to the same targets.

---

## 5. `WriteSerializer` Interface

```python
# cornerstone/runtime/serialization.py

from __future__ import annotations

import contextlib
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterator


class WriteSerializer(ABC):
    """
    Abstract base for cross-process write serializers.

    All writes to shared mutable files (FINDINGS.md, learning_log.md,
    KDB wiki files) MUST go through a WriteSerializer.

    Usage as context manager:
        serializer = FileSerializer(lock_dir=Path(".locks"))
        with serializer.lock("findings"):
            serializer.append(content, path=FINDINGS_PATH)

    Usage with explicit acquire/release (for cases where lock must span
    multiple operations):
        acquired = serializer.acquire(key="kdb", timeout=30.0)
        if not acquired:
            raise TimeoutError("Could not acquire KDB write lock")
        try:
            serializer.write(content, path=kb_path)
        finally:
            serializer.release(key="kdb")
    """

    @abstractmethod
    def acquire(self, key: str, timeout: float = 30.0) -> bool:
        """
        Acquires the lock for `key`. Returns True if acquired within `timeout`
        seconds, False otherwise. Non-blocking variant: pass timeout=0.0.

        `key` is a logical name, not a file path. Implementations map it to
        a lock file or other coordination primitive.
        """
        ...

    @abstractmethod
    def release(self, key: str) -> None:
        """
        Releases the lock for `key`. Must be idempotent (safe to call even if
        not held; logs a warning but does not raise).
        """
        ...

    @abstractmethod
    def write(self, content: str, path: Path) -> None:
        """
        Atomically overwrites `path` with `content`. Must be called only while
        holding the lock for the relevant key.

        Implementations MUST use a temp-file + os.replace() pattern to guarantee
        atomicity at the filesystem level.
        """
        ...

    @abstractmethod
    def append(self, content: str, path: Path) -> None:
        """
        Appends `content` to `path`. The file is created if it does not exist.
        Must be called only while holding the lock for the relevant key.

        Uses atomic write: read existing content, append, write atomically.
        This avoids the non-atomic open(path, 'a') race even within the lock.
        """
        ...

    @contextlib.contextmanager
    def lock(self, key: str, timeout: float = 30.0) -> Iterator[None]:
        """
        Context manager that acquires and releases the lock for `key`.

        Raises TimeoutError if the lock cannot be acquired within `timeout` seconds.
        """
        acquired = self.acquire(key=key, timeout=timeout)
        if not acquired:
            raise TimeoutError(
                f"WriteSerializer: could not acquire lock '{key}' within {timeout}s. "
                "Another agent may be writing. Retry or check for stale lock files."
            )
        try:
            yield
        finally:
            self.release(key=key)
```

---

## 6. `FileSerializer` Implementation

```python
# cornerstone/runtime/serialization.py (continued)

import os
import portalocker  # portalocker >= 2.7.0
from typing import Any


class FileSerializer(WriteSerializer):
    """
    Cross-process write serializer using portalocker (fcntl.flock on POSIX).

    Lock files are created in `lock_dir` with names `<key>.lock`.
    Lock files are never deleted (safe to reuse across invocations).

    Thread safety: each instance uses a per-key dict of open file handles.
    Do not share a FileSerializer instance across threads without external
    synchronization.
    """

    def __init__(self, lock_dir: Path) -> None:
        self.lock_dir = lock_dir
        self.lock_dir.mkdir(parents=True, exist_ok=True)
        self._handles: dict[str, Any] = {}

    def _lock_path(self, key: str) -> Path:
        # Sanitize key to prevent path traversal
        safe_key = key.replace("/", "_").replace("..", "_")
        return self.lock_dir / f"{safe_key}.lock"

    def acquire(self, key: str, timeout: float = 30.0) -> bool:
        lock_path = self._lock_path(key)
        fh = lock_path.open("a+")
        try:
            portalocker.lock(fh, portalocker.LOCK_EX, timeout=timeout)
            self._handles[key] = fh
            return True
        except portalocker.LockException:
            fh.close()
            return False

    def release(self, key: str) -> None:
        fh = self._handles.pop(key, None)
        if fh is None:
            import logging
            logging.getLogger(__name__).warning(
                "WriteSerializer.release('%s') called but lock not held", key
            )
            return
        portalocker.unlock(fh)
        fh.close()

    def write(self, content: str, path: Path) -> None:
        temp_path = path.with_suffix(path.suffix + ".tmp")
        temp_path.write_text(content, encoding="utf-8")
        temp_path.replace(path)

    def append(self, content: str, path: Path) -> None:
        existing = path.read_text(encoding="utf-8") if path.exists() else ""
        self.write(existing + content, path)
```

---

## 7. `GitSerializer` Implementation (future / batch use)

```python
class GitSerializer(WriteSerializer):
    """
    Write serializer that uses Git's own locking (via index.lock) as the
    coordination primitive. Suitable for batch ingestion pipelines where
    the write window is a full Git commit.

    NOT RECOMMENDED for interactive agent use due to commit latency.
    Each acquire() runs `git add <lock_sentinel>` to claim the write
    window; release() runs the actual commit.

    This is a sketch for future work. Full implementation requires ADR.
    """

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root
        self._file_serializer = FileSerializer(repo_root / ".locks")

    def acquire(self, key: str, timeout: float = 30.0) -> bool:
        # Use FileSerializer as the actual lock; Git commit happens in release()
        return self._file_serializer.acquire(key=key, timeout=timeout)

    def release(self, key: str) -> None:
        self._file_serializer.release(key=key)
        # Callers are responsible for running git commit after release()

    def write(self, content: str, path: Path) -> None:
        self._file_serializer.write(content, path)

    def append(self, content: str, path: Path) -> None:
        self._file_serializer.append(content, path)
```

---

## 8. Integration with Learning Protocol Targets

### 8.1 FINDINGS.md

```python
# cornerstone/runtime/learning_protocol.py

FINDINGS_PATH = Path("docs/findings/FINDINGS.md")
LOCK_DIR = Path(".locks")

_serializer = FileSerializer(lock_dir=LOCK_DIR)

def append_finding(entry_id: str, content: str) -> None:
    """
    Appends a new finding entry to FINDINGS.md.
    entry_id must be pre-allocated; callers MUST hold the lock before
    computing entry_id to prevent numbering conflicts.
    """
    with _serializer.lock("findings"):
        # Compute next ID inside the lock
        existing = FINDINGS_PATH.read_text(encoding="utf-8") if FINDINGS_PATH.exists() else ""
        last_id = _parse_last_finding_id(existing)  # returns int
        new_id = last_id + 1
        entry = f"\n## F-{new_id:03d}\n{content}\n"
        _serializer.append(entry, FINDINGS_PATH)
```

### 8.2 `learning_log.md`

```python
LEARNING_LOG_PATH = Path("docs/knowledge/learning_log.md")

def append_learning_log(entry: str) -> None:
    with _serializer.lock("learning_log"):
        _serializer.append(entry, LEARNING_LOG_PATH)
```

### 8.3 Keystone KDB `fs_adapter.py`

The existing `FSAdapter.save_page()` is already atomic (temp + replace). The missing piece is
cross-process coordination to prevent two agents from reading the same page ID as "next available"
and both trying to create `kb-0017.md`.

```python
# keystone/keystone/src/keystone/adapters/fs_adapter.py (updated interface)

from cornerstone.runtime.serialization import FileSerializer, WriteSerializer

class FSAdapter:
    def __init__(
        self,
        base_path: str | Path,
        serializer: WriteSerializer | None = None,
    ) -> None:
        self.base_path = Path(base_path)
        # Default: file-based serializer with lock dir in the KDB base path
        self._serializer = serializer or FileSerializer(
            lock_dir=self.base_path / ".locks"
        )

    def save_page(self, file_path: str | Path, page: WikiPage) -> None:
        """
        Saves a WikiPage. Acquires write lock before computing the full path
        so that concurrent callers serialize correctly.
        """
        with self._serializer.lock("kdb"):
            # Existing atomic write logic unchanged below this point
            full_path = ...  # (unchanged)
            temp_path = full_path.with_suffix(".tmp")
            ...
            temp_path.replace(full_path)
```

The `serializer` parameter is injectable to allow tests to pass a `NullSerializer` (no-op, for
single-threaded test environments) without touching the lock directory.

---

## 9. Lock Key Naming Convention

| Write target | Lock key |
|---|---|
| `docs/findings/FINDINGS.md` | `"findings"` |
| `docs/knowledge/learning_log.md` | `"learning_log"` |
| `wiki/kb-XXXX.md` (any KDB page) | `"kdb"` |
| Individual `wiki/kb-XXXX.md` (fine-grained) | `"kdb:<page-id>"` e.g. `"kdb:kb-0017"` |

The coarse `"kdb"` lock serializes all KDB writes. If KDB write throughput becomes a bottleneck
(expected at > 20 concurrent ingestions), switch to per-page locks `"kdb:<page-id>"`. A `NullSerializer`
for the entry-ID allocation step plus per-page locks requires a two-phase protocol; defer until
needed.

---

## 10. `NullSerializer` (for tests)

```python
class NullSerializer(WriteSerializer):
    """No-op serializer for use in single-threaded test environments."""

    def acquire(self, key: str, timeout: float = 30.0) -> bool:
        return True

    def release(self, key: str) -> None:
        pass

    def write(self, content: str, path: Path) -> None:
        temp_path = path.with_suffix(path.suffix + ".tmp")
        temp_path.write_text(content, encoding="utf-8")
        temp_path.replace(path)

    def append(self, content: str, path: Path) -> None:
        existing = path.read_text(encoding="utf-8") if path.exists() else ""
        self.write(existing + content, path)
```

---

## 11. Testing Requirements

All tests in `tests/test_serialization.py`.

- Unit tests:
  - `FileSerializer.acquire()` returns True on first call, blocks second concurrent call.
  - `FileSerializer.release()` unblocks the blocked caller.
  - `release()` called without prior `acquire()` logs a warning and does not raise.
  - `write()` is atomic: partial write (simulated by killing process mid-write) does not leave
    a corrupt file (temp file is visible; target is unchanged).
  - `append()` preserves existing content.

- Concurrency tests (run with `pytest-xdist` or `multiprocessing`):
  - Spawn 10 subprocesses, each calling `append_finding()` once. Verify that FINDINGS.md contains
    exactly 10 entries with unique sequential IDs.
  - Spawn 10 subprocesses, each calling `FSAdapter.save_page()` for the same `kb-0001.md`.
    Verify the file is not corrupted (valid YAML frontmatter + content).
  - Spawn 5 subprocesses writing to `learning_log.md`. Verify line count equals 5x the per-agent
    line count (no lines lost, no interleaving within a write call).

- Timeout test:
  - Hold the `"findings"` lock from a subprocess, then call `append_finding()` with `timeout=1.0`.
    Verify `TimeoutError` is raised within 1.5 seconds.

- Lock file cleanup test:
  - Lock file remains after successful write (correct — reusable).
  - Lock file does NOT hold a lock after the holding process exits (OS releases flock).

---

## 12. Roll-Out Plan

Phase 1 (v1): Wrap `append_finding()` and `append_learning_log()` with `FileSerializer`.
Phase 2 (v1): Update `FSAdapter.__init__` to accept `serializer` parameter; inject `FileSerializer`
  in `kdb-ingestor` skill invocations.
Phase 3 (post-v1): Evaluate per-page `kdb:<page-id>` locks if ingestion throughput requires it.
Phase 4 (future): If agent swarms move to distributed infra (separate machines, no shared FS),
  re-evaluate `GitSerializer` or introduce a dedicated write-coordinator process.

---

## 13. Open Questions (for ADR phase)

1. Should `.locks/` directory be added to `.gitignore`? (Yes — lock files are transient process
   state, not source artifacts.)
2. What is the correct timeout for FINDINGS.md writes? 30s is conservative; agents could be
   blocked unexpectedly. 5s may be too tight if the holding agent is doing heavy LLM work.
3. Should the serializer emit telemetry events for lock contention (wait time > threshold)?
4. Is NFS in scope for v1? If yes, test `portalocker` behavior with the NFSv3/v4 mounts used
   in the deployer's environment before shipping.

---

## 14. References

- `keystone/keystone/src/keystone/adapters/fs_adapter.py` — existing atomic write implementation
- `keystone/keystone/src/keystone/domain/search.py` — existing intra-process `threading.RLock`
- `docs/architecture/learning_protocol_kdb.mermaid` — learning protocol flow
- `portalocker` library: https://github.com/WoLpH/portalocker
- `fm-06-bm25-fallback.md` — KDB embedding adapter (parallel dependency for `FSAdapter` changes)
