from cornerstone.runtime.update import _read_marker, _apply_updates


def test_read_marker_json_error(tmp_path):
    marker = tmp_path / ".cornerstone"
    marker.write_text("invalid-json", encoding="utf-8")
    assert _read_marker(tmp_path) == {}


def test_apply_updates_full_flow(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    target = tmp_path / "target"
    target.mkdir()

    # New file
    (source / "new.txt").write_text("new content", encoding="utf-8")
    # Updated infra file
    infra_dir = source / "tools"
    infra_dir.mkdir()
    (infra_dir / "tool.py").write_text("new tool", encoding="utf-8")

    target_infra = target / "tools"
    target_infra.mkdir()
    (target_infra / "tool.py").write_text("old tool", encoding="utf-8")

    # Non-infra file that changed (should NOT be updated)
    (source / "main.py").write_text("new main", encoding="utf-8")
    (target / "main.py").write_text("old main", encoding="utf-8")

    _apply_updates(source, target, dry_run=False)

    assert (target / "new.txt").exists()
    assert (target / "tools" / "tool.py").read_text(encoding="utf-8") == "new tool"
    assert (target / "main.py").read_text(encoding="utf-8") == "old main"
