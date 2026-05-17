from unittest.mock import patch
from cornerstone.runtime.adr import _record_bypass, _check_warn_mode


@patch("pathlib.Path.open")
def test_record_bypass_os_error(mock_open):
    mock_open.side_effect = OSError("denied")
    # Should not raise
    _record_bypass("reason", ["file.py"], "msg")


def test_check_warn_mode_import_error():
    with patch.dict("sys.modules", {"cornerstone.runtime.adopt": None}):
        # This will cause ImportError when trying to import from it
        assert _check_warn_mode(["file.py"]) is False
