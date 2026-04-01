"""Context Autopilot: Local knowledge graph and session memory (inspired by Ruflo).

Stores and retrieves project context to overcome context limits.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

MEMORY_FILE = Path(".cornerstone/memory.json")


def _load_memory() -> list[dict[str, Any]]:
    if not MEMORY_FILE.exists():
        MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        return []
    try:
        return json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def _save_memory(memory: list[dict[str, Any]]) -> None:
    MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    MEMORY_FILE.write_text(json.dumps(memory, indent=2), encoding="utf-8")


def remember(content: str, metadata: dict[str, Any] | None = None) -> None:
    """Store a memory item with timestamp and metadata."""
    memory = _load_memory()
    memory.append(
        {"timestamp": time.time(), "content": content, "metadata": metadata or {}}
    )
    _save_memory(memory)


def retrieve(query: str, limit: int = 5) -> list[str]:
    """Retrieve top N memory items based on keyword matching (simple for now)."""
    memory = _load_memory()
    query_words = query.lower().split()

    scored_items = []
    for item in memory:
        score = sum(1 for word in query_words if word in item["content"].lower())
        if score > 0:
            scored_items.append((score, item["content"]))

    scored_items.sort(key=lambda x: x[0], reverse=True)
    return [content for _, content in scored_items[:limit]]


def build_knowledge_graph() -> dict[str, list[str]]:
    """Analyze the project and build a relationship graph (e.g., ADR dependencies)."""
    # Placeholder for more complex knowledge graph building
    return {"status": "Knowledge graph building not yet implemented."}
