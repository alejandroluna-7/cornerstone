from cornerstone.runtime.detect import _detect_frameworks


def test_detect_frameworks_with_files(tmp_path):
    # Create py file with flask
    (tmp_path / "app.py").write_text("import flask", encoding="utf-8")
    # Create another py file with mcp
    (tmp_path / "server.py").write_text("import mcp.server", encoding="utf-8")

    fws = _detect_frameworks(tmp_path)
    assert "flask" in fws
    assert "mcp" in fws


def test_detect_frameworks_os_error(tmp_path):
    py_file = tmp_path / "locked.py"
    py_file.write_text("secret", encoding="utf-8")
    # Make unreadable
    py_file.chmod(0o000)

    try:
        # Should not raise exception
        assert _detect_frameworks(tmp_path) == []
    finally:
        py_file.chmod(0o644)
