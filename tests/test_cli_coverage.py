"""Tests to increase coverage for CLI and Sync modules."""

from __future__ import annotations

import argparse
from pathlib import Path
from unittest.mock import patch

from cornerstone.cli import _build_parser, _dispatch
from cornerstone.runtime.sync import sync_agents, sync_local


def test_build_parser():
    parser = _build_parser()
    assert parser.prog == "cornerstone"


def test_dispatch_version():
    args = argparse.Namespace(command="version", mode=None)
    with patch("cornerstone.cli._print_version") as mock_print:
        rc = _dispatch(args)
        assert rc == 0
        assert mock_print.called


def test_sync_agents_mock(tmp_path):
    # Mock everything to just test the sync_agents orchestration
    with (
        patch(
            "cornerstone.runtime.sync._read_marker",
            return_value={"capabilities": ["common"]},
        ),
        patch("cornerstone.runtime.sync._clone_or_update", return_value=True),
        patch("cornerstone.runtime.sync._copy_skills", return_value=5),
        patch("cornerstone.runtime.sync._write_last_sync"),
    ):
        rc = sync_agents(project_root=tmp_path, verbose=False)
        assert rc == 0


def test_sync_local_mock(tmp_path):
    with (
        patch("cornerstone.runtime.sync._infer_integrations", return_value=[]),
        patch("cornerstone.runtime.sync._snapshot_skills", return_value={}),
        patch("cornerstone.runtime.sync._resolve_layers", return_value=[]),
        patch("cornerstone.runtime.sync._copy_layer", return_value=0),
        patch("cornerstone.runtime.sync._write_last_sync"),
    ):
        rc = sync_local(
            agents_repo_path=Path("/tmp/fake"),
            capabilities=["common"],
            project_root=tmp_path,
            verbose=False,
        )
        assert rc == 0
