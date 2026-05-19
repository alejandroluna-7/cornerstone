def _read_version() -> str:
    try:
        from importlib.metadata import version

        return version("cornerstone-agentic-ci")
    except Exception:  # pylint: disable=broad-exception-caught
        pass
    try:
        import tomllib
        from pathlib import Path

        pyproject = Path(__file__).parent.parent / "pyproject.toml"
        if pyproject.exists():
            with open(pyproject, "rb") as f:
                return tomllib.load(f)["project"]["version"]
    except Exception:  # pylint: disable=broad-exception-caught
        pass
    return "0.0.0"


__version__ = _read_version()
