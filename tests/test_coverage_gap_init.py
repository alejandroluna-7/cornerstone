from unittest.mock import patch, MagicMock


def test_read_version_fallback():
    # To test _read_version, we need to reload the module or call the function if it was accessible
    # But it's already called at import time. We can patch the dependencies and call it again if we can find it.

    from cornerstone import _read_version

    with (
        patch("tomllib.load", side_effect=Exception("toml error")),
        patch("importlib.metadata.version", side_effect=Exception("metadata error")),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", MagicMock()),
    ):
        version = _read_version()
        assert version == "0.0.0"


def test_read_version_metadata_fallback():
    from cornerstone import _read_version

    with (
        patch("tomllib.load", side_effect=Exception("toml error")),
        patch("importlib.metadata.version", return_value="1.2.3"),
    ):
        version = _read_version()
        assert version == "1.2.3"
