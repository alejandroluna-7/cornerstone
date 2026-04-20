"""Tests for cornerstone.runtime.adr_mgmt."""

from __future__ import annotations

from cornerstone.runtime.adr_mgmt import init_adr, list_adrs, new_adr, supersede_adr


def test_adr_workflow(tmp_path):
    # 1. Init
    rc = init_adr(tmp_path)
    assert rc == 0
    assert (tmp_path / "docs/adr/index.md").exists()

    # 2. New
    rc = new_adr(tmp_path, "Test ADR")
    assert rc == 0
    adrs = list_adrs(tmp_path)
    assert len(adrs) == 1
    assert adrs[0]["title"] == "Test adr"

    # 3. Supersede
    rc = new_adr(tmp_path, "Replacement")
    assert rc == 0
    rc = supersede_adr(tmp_path, 1, 2)
    assert rc == 0

    adrs = list_adrs(tmp_path)
    # Check status
    for a in adrs:
        if a["number"] == "0001":
            assert "superseded" in a["status"]


# ---------------------------------------------------------------------------
# init_adr — already initialized
# ---------------------------------------------------------------------------


def test_init_adr_already_initialized(tmp_path, capsys):
    from cornerstone.runtime.adr_mgmt import init_adr

    init_adr(tmp_path)
    rc = init_adr(tmp_path)  # second call
    assert rc == 0
    assert "already initialized" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# new_adr — _update_index when index already has content
# ---------------------------------------------------------------------------


def test_new_adr_update_index_idempotent(tmp_path):
    from cornerstone.runtime.adr_mgmt import init_adr, new_adr, list_adrs

    init_adr(tmp_path)
    new_adr(tmp_path, "First Decision")
    new_adr(tmp_path, "First Decision")  # duplicate title — still unique number
    adrs = list_adrs(tmp_path)
    assert len(adrs) == 2


# ---------------------------------------------------------------------------
# supersede_adr — error paths
# ---------------------------------------------------------------------------


def test_supersede_adr_old_not_found(tmp_path, capsys):
    from cornerstone.runtime.adr_mgmt import init_adr, new_adr, supersede_adr

    init_adr(tmp_path)
    new_adr(tmp_path, "New One")
    rc = supersede_adr(tmp_path, 999, 1)
    assert rc == 1
    assert "not found" in capsys.readouterr().err


def test_supersede_adr_new_not_found(tmp_path, capsys):
    from cornerstone.runtime.adr_mgmt import init_adr, new_adr, supersede_adr

    init_adr(tmp_path)
    new_adr(tmp_path, "Old One")
    rc = supersede_adr(tmp_path, 1, 999)
    assert rc == 1
    assert "not found" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# supersede_adr — new ADR has no ## Links section
# ---------------------------------------------------------------------------


def test_supersede_adr_appends_links_when_missing(tmp_path):
    from cornerstone.runtime.adr_mgmt import init_adr, new_adr, supersede_adr

    init_adr(tmp_path)
    new_adr(tmp_path, "First")
    new_adr(tmp_path, "Second")
    # Remove ## Links from ADR-0002
    adr2 = tmp_path / "docs/adr/ADR-0002-second.md"
    content = adr2.read_text()
    adr2.write_text(content.replace("## Links", "").replace("- [Link", ""))
    rc = supersede_adr(tmp_path, 1, 2)
    assert rc == 0
    assert "Supersedes" in adr2.read_text()


# ---------------------------------------------------------------------------
# _refresh_index + _update_mkdocs_nav
# ---------------------------------------------------------------------------


def test_refresh_index_regenerates(tmp_path):
    from cornerstone.runtime.adr_mgmt import init_adr, new_adr, _refresh_index

    init_adr(tmp_path)
    new_adr(tmp_path, "Decision A")
    new_adr(tmp_path, "Decision B")
    _refresh_index(tmp_path)
    idx = (tmp_path / "docs/adr/index.md").read_text()
    assert "ADR-0001" in idx
    assert "ADR-0002" in idx


def test_refresh_index_updates_mkdocs_yml(tmp_path):
    from cornerstone.runtime.adr_mgmt import init_adr, new_adr, _refresh_index

    mkdocs = tmp_path / "mkdocs.yml"
    mkdocs.write_text(
        "nav:\n  - Home: index.md\n  - Architecture Decision Records:\n    - Placeholder: adr/index.md\n"
    )
    init_adr(tmp_path)
    new_adr(tmp_path, "Some Decision")
    _refresh_index(tmp_path)
    updated = mkdocs.read_text()
    assert "ADR-0001" in updated


def test_refresh_index_mkdocs_no_adr_section(tmp_path):
    from cornerstone.runtime.adr_mgmt import init_adr, new_adr, _refresh_index

    mkdocs = tmp_path / "mkdocs.yml"
    mkdocs.write_text("nav:\n  - Home: index.md\n")
    init_adr(tmp_path)
    new_adr(tmp_path, "Some Decision")
    _refresh_index(tmp_path)  # should not raise even if section not found


def test_update_mkdocs_nav_exception_handled(tmp_path, capsys):
    from cornerstone.runtime.adr_mgmt import _update_mkdocs_nav

    mkdocs = tmp_path / "mkdocs.yml"
    mkdocs.write_text("invalid: [yaml: content\n")
    # Pass a list of ADR dicts; should handle without crashing
    _update_mkdocs_nav(
        tmp_path,
        [
            {
                "number": "0001",
                "title": "T",
                "status": "proposed",
                "date": "2026-01-01",
                "filename": "ADR-0001-t.md",
            }
        ],
    )


# ---------------------------------------------------------------------------
# list_adrs — handles malformed ADR files
# ---------------------------------------------------------------------------


def test_list_adrs_handles_unreadable_file(tmp_path):
    from cornerstone.runtime.adr_mgmt import init_adr, list_adrs

    init_adr(tmp_path)
    adr_dir = tmp_path / "docs/adr"
    bad = adr_dir / "ADR-0001-bad-file.md"
    bad.write_text("no status or date here")
    adrs = list_adrs(tmp_path)
    assert len(adrs) == 1
    assert adrs[0]["status"] == "unknown"
