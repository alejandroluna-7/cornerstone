import argparse
from unittest.mock import patch
import pytest
import sys
from cornerstone.cli import (
    _dispatch,
    _print_version,
    _factory_starters,
    _factory_new_agent,
    _factory_new,
    _runtime_status,
    _runtime_init,
    _runtime_sync,
    _runtime_adr_gate,
    _runtime_check_commit,
    _runtime_emit_event,
    _runtime_adr_mgmt,
    _run_factory,
    _run_runtime,
    main,
)


def args(**kwargs):
    return argparse.Namespace(**kwargs)


def test_cli_print_version(capsys):
    _print_version()
    assert "cornerstone" in capsys.readouterr().out


@patch(
    "cornerstone.factory.new.list_starters_data",
    return_value=[{"name": "test", "description": "desc"}],
)
def test_factory_starters(mock_list):
    assert _factory_starters() == 0


@patch("cornerstone.factory.agent_creator.run_agent_creator")
def test_factory_new_agent(mock_run):
    assert (
        _factory_new_agent(
            args(skill_name="test", eval_only=False, evolve=None, skills_root=None)
        )
        == 0
    )
    assert (
        _factory_new_agent(
            args(skill_name=None, eval_only=False, evolve=None, skills_root=None)
        )
        == 1
    )


@patch("cornerstone.factory.new.scaffold_project")
@patch("cornerstone.runtime.sync.sync_agents")
@patch("cornerstone.factory.new.list_starters_data", return_value=[{"name": "base"}])
def test_factory_new(mock_list, mock_sync, mock_scaffold):
    mock_scaffold.return_value = {"path": "/tmp", "files_created": 1}
    # patch input to avoid hanging
    with patch("builtins.input", return_value="test_proj"):
        assert (
            _factory_new(
                args(
                    subtype=None,
                    list=False,
                    starter="base",
                    name="test",
                    output_dir=".",
                )
            )
            == 0
        )
        assert (
            _factory_new(
                args(
                    subtype=None,
                    list=False,
                    starter="unknown",
                    name="test",
                    output_dir=".",
                )
            )
            == 1
        )


@patch("cornerstone.runtime.status.check_status", return_value=0)
def test_runtime_status(mock_status):
    assert _runtime_status(args(json=False)) == 0


@patch("cornerstone.runtime.init_cmd.init_project", return_value=0)
def test_runtime_init(mock_init):
    assert _runtime_init() == 0


@patch("cornerstone.runtime.sync.sync_agents", return_value=0)
def test_runtime_sync(mock_sync):
    assert _runtime_sync(args(quiet=False, capabilities=None, local=None)) == 0


@patch(
    "cornerstone.runtime.adr_mgmt.list_adrs",
    return_value=[{"number": 1, "title": "test", "status": "Proposed", "date": "2023"}],
)
def test_runtime_adr_mgmt_list(mock_list):
    assert _runtime_adr_mgmt(args(adr_command="list")) == 0


@patch("cornerstone.runtime.adr_mgmt.init_adr", return_value=0)
def test_runtime_adr_mgmt_init(mock_init):
    assert _runtime_adr_mgmt(args(adr_command="init")) == 0


@patch("cornerstone.runtime.adr_mgmt.new_adr", return_value=0)
def test_runtime_adr_mgmt_new(mock_new):
    assert _runtime_adr_mgmt(args(adr_command="new", title="test")) == 0


@patch("cornerstone.runtime.adr_mgmt._refresh_index")
def test_runtime_adr_mgmt_refresh(mock_refresh):
    assert _runtime_adr_mgmt(args(adr_command="refresh")) == 0


@patch("cornerstone.runtime.adr_mgmt.supersede_adr", return_value=0)
def test_runtime_adr_mgmt_supersede(mock_supersede):
    assert _runtime_adr_mgmt(args(adr_command="supersede", old_id=1, new_id=2)) == 0


def test_dispatch_factory():
    with patch("cornerstone.cli._run_factory", return_value=0):
        assert _dispatch(args(command="new", mode=None)) == 0
        assert _dispatch(args(command="starters", mode=None)) == 0


def test_dispatch_runtime():
    with patch("cornerstone.cli._run_runtime", return_value=0):
        with patch(
            "cornerstone.context.detect_context", return_value=(2, None)
        ):  # RUNTIME mode
            assert _dispatch(args(command="status", mode=None)) == 0


def test_run_factory_version():
    with patch("cornerstone.cli._print_version"):
        assert _run_factory("version", args()) == 0


def test_run_runtime_version():
    with patch("cornerstone.cli._print_version"):
        assert _run_runtime("version", args()) == 0


def test_run_factory_mcp():
    with patch("cornerstone.factory.mcp.serve_mcp"):
        assert _run_factory("mcp", args()) == 0


def test_run_runtime_mcp():
    with patch("cornerstone.runtime.mcp.serve_mcp"):
        assert _run_runtime("mcp", args()) == 0


def test_run_runtime_doctor():
    with patch("cornerstone.runtime.doctor.run_doctor", return_value=0):
        assert _run_runtime("doctor", args(fix=False)) == 0


def test_run_runtime_update():
    with patch("cornerstone.runtime.update.run_update", return_value=0):
        assert _run_runtime("update", args(dry_run=False)) == 0


@patch("cornerstone.runtime.adr.main")
def test_runtime_adr_gate(mock_main):
    # Mock sys.argv to avoid ValueError: 'adr-gate' is not in list
    with patch.object(sys, "argv", ["cornerstone", "adr-gate"]):
        assert _runtime_adr_gate() == 0


@patch("cornerstone.runtime.commit.main")
def test_runtime_check_commit(mock_main):
    with patch.object(sys, "argv", ["cornerstone", "check-commit"]):
        assert _runtime_check_commit() == 0


@patch("cornerstone.runtime.emit.main")
def test_runtime_emit_event(mock_main):
    with patch.object(sys, "argv", ["cornerstone", "emit-event"]):
        assert _runtime_emit_event() == 0


@patch("cornerstone.cli._dispatch", return_value=0)
@patch("cornerstone.cli._build_parser")
def test_main(mock_parser, mock_dispatch):
    mock_parser.return_value.parse_args.return_value = args(
        command="status", version=False
    )
    with pytest.raises(SystemExit) as e:
        main()
    assert e.value.code == 0
