from __future__ import annotations


def main() -> None:
    # Temporary shim: delegates to tools.cornerstone until Phase 3-5 migration completes.
    # Will be replaced with full dual-mode routing in Phase 3.
    import importlib.util
    from pathlib import Path

    tools_path = Path(__file__).resolve().parent.parent / "tools" / "cornerstone.py"
    spec = importlib.util.spec_from_file_location("tools.cornerstone", tools_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.main()


if __name__ == "__main__":
    main()
