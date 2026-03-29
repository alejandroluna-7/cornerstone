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
