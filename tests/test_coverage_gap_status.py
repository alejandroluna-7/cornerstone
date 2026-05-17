from unittest.mock import patch
from cornerstone.runtime.status import _check_rtk, _rtk_detail


def test_check_rtk_version_mismatch(tmp_path):
    with (
        patch("cornerstone.runtime.rtk._read_rtk_marker") as mock_marker,
        patch("cornerstone.runtime.rtk._probe_installed_version", return_value="1.0.0"),
        patch("shutil.which", return_value="/bin/rtk"),
        patch("pathlib.Path.exists", return_value=True),
    ):
        mock_marker.return_value = {"enabled": True, "pinned_version": "2.0.0"}
        assert _check_rtk(str(tmp_path)) is False


def test_rtk_detail_binary_not_found(tmp_path):
    with (
        patch("cornerstone.runtime.rtk._read_rtk_marker") as mock_marker,
        patch("shutil.which", return_value=None),
        patch("pathlib.Path.exists", return_value=False),
    ):
        mock_marker.return_value = {"enabled": True}
        assert _rtk_detail(str(tmp_path)) == "binary not found"


def test_rtk_detail_success(tmp_path):
    with (
        patch("cornerstone.runtime.rtk._read_rtk_marker") as mock_marker,
        patch("cornerstone.runtime.rtk._probe_installed_version", return_value="1.2.3"),
        patch("shutil.which", return_value="/bin/rtk"),
    ):
        mock_marker.return_value = {"enabled": True, "scope": "global"}
        assert "v1.2.3, global scope" in _rtk_detail(str(tmp_path))
