#!/usr/bin/env python3
"""
check_hexagonal_structure.py — static layer invariant checker.

Usage:
    python tools/check_hexagonal_structure.py <src_root>

Example:
    python tools/check_hexagonal_structure.py services/graph-service/src/graph_service

Exit codes:
    0 — all invariants satisfied
    1 — one or more violations found
"""
import sys
from pathlib import Path


# Forbidden import patterns per layer
_RULES: list[tuple[str, list[str]]] = [
    # (layer_subpath, [forbidden_import_fragments])
    ("domain",             ["fastmcp", "fastapi", "sqlalchemy", "from adapters"]),
    ("ports",              ["from adapters", "import adapters"]),
    ("adapters/inbound",   ["from adapters.outbound", "import adapters.outbound",
                            "adapters.outbound"]),
]


def _check_layer(root: Path, layer: str, forbidden: list[str]) -> list[str]:
    layer_path = root / layer
    if not layer_path.exists():
        return []
    violations = []
    for py_file in layer_path.rglob("*.py"):
        text = py_file.read_text()
        for pattern in forbidden:
            if pattern in text:
                violations.append(
                    f"  {py_file.relative_to(root)}: forbidden import/usage: {pattern!r}"
                )
    return violations


def main() -> int:
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <src_root>", file=sys.stderr)
        return 2

    root = Path(sys.argv[1])
    if not root.exists():
        print(f"ERROR: {root} does not exist", file=sys.stderr)
        return 2

    all_violations: list[str] = []
    for layer, forbidden in _RULES:
        all_violations.extend(_check_layer(root, layer, forbidden))

    if all_violations:
        print(f"HEXAGONAL STRUCTURE VIOLATIONS in {root}:")
        for v in all_violations:
            print(v)
        return 1

    print(f"OK — hexagonal structure invariants satisfied in {root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
