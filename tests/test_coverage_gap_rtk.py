from unittest.mock import patch
from cornerstone.runtime.rtk import _init_project


@patch("pathlib.Path.write_text")
def test_init_project_os_error(mock_write, tmp_path):
    mock_write.side_effect = OSError("denied")
    # We need to make sure the root exists and we pass it correctly
    res = _init_project(dry_run=False, root=tmp_path)
    assert res == 1
