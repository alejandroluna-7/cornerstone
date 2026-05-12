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


# ---------------------------------------------------------------------------
# Additional coverage: uncovered CLI paths
# ---------------------------------------------------------------------------


def test_factory_new_agent_eval_only():
    """_factory_new_agent with eval_only=True sets mode='eval-only'."""
    args = argparse.Namespace(
        skill_name="test-skill",
        eval_only=True,
        evolve=None,
        skills_root=None,
        subtype="agent",
    )
    with patch("cornerstone.factory.agent_creator.run_agent_creator") as mock_creator:
        from cornerstone.cli import _factory_new_agent

        rc = _factory_new_agent(args)
    mock_creator.assert_called_once()
    assert "eval-only" in str(mock_creator.call_args)
    assert rc == 0


def test_factory_new_agent_evolve_mode():
    """_factory_new_agent with evolve path sets mode='evolve'."""
    args = argparse.Namespace(
        skill_name="test-skill",
        eval_only=False,
        evolve="/some/SKILL.md",
        skills_root=None,
        subtype="agent",
    )
    with patch("cornerstone.factory.agent_creator.run_agent_creator") as mock_creator:
        from cornerstone.cli import _factory_new_agent

        rc = _factory_new_agent(args)
    assert rc == 0
    assert "evolve" in str(mock_creator.call_args)


def test_factory_new_agent_exception(capsys):
    """_factory_new_agent exception returns 1."""
    args = argparse.Namespace(
        skill_name="test-skill",
        eval_only=False,
        evolve=None,
        skills_root=None,
        subtype="agent",
    )
    with patch(
        "cornerstone.factory.agent_creator.run_agent_creator",
        side_effect=RuntimeError("fail"),
    ):
        from cornerstone.cli import _factory_new_agent

        rc = _factory_new_agent(args)
    assert rc == 1
    assert "fail" in capsys.readouterr().err


def test_factory_new_unknown_starter(capsys):
    """_factory_new with unknown starter returns 1."""
    args = argparse.Namespace(
        subtype=None,
        list=False,
        starter="nonexistent",
        name="myproj",
        output_dir=".",
    )
    with patch(
        "cornerstone.factory.new.list_starters_data", return_value=[{"name": "base"}]
    ):
        from cornerstone.cli import _factory_new

        rc = _factory_new(args)
    assert rc == 1
    assert "unknown" in capsys.readouterr().err.lower()


def test_factory_new_scaffold_exception(capsys):
    """_factory_new scaffold exception returns 1."""
    args = argparse.Namespace(
        subtype=None,
        list=False,
        starter="base",
        name="myproj",
        output_dir=".",
    )
    with (
        patch(
            "cornerstone.factory.new.list_starters_data",
            return_value=[{"name": "base"}],
        ),
        patch(
            "cornerstone.factory.new.scaffold_project", side_effect=RuntimeError("oops")
        ),
    ):
        from cornerstone.cli import _factory_new

        rc = _factory_new(args)
    assert rc == 1
    assert "oops" in capsys.readouterr().err


def test_runtime_sync_with_local_path():
    """_runtime_sync with --local delegates to sync_local."""
    args = argparse.Namespace(quiet=False, capabilities=None, local="/some/path")
    with patch("cornerstone.runtime.sync.sync_local", return_value=0) as mock_local:
        from cornerstone.cli import _runtime_sync

        rc = _runtime_sync(args)
    mock_local.assert_called_once()
    assert rc == 0


def test_runtime_sync_with_capabilities():
    """_runtime_sync with --capabilities splits correctly."""
    args = argparse.Namespace(quiet=False, capabilities="core,bdd", local=None)
    with patch("cornerstone.runtime.sync.sync_agents", return_value=0) as mock_sa:
        from cornerstone.cli import _runtime_sync

        rc = _runtime_sync(args)
    mock_sa.assert_called_once_with(capabilities=["core", "bdd"], verbose=True)
    assert rc == 0


def test_runtime_adr_mgmt_list_empty(tmp_path, monkeypatch):
    """_runtime_adr_mgmt list with no ADRs prints message."""
    monkeypatch.chdir(tmp_path)
    args = argparse.Namespace(adr_command="list")
    with patch("cornerstone.runtime.adr_mgmt.list_adrs", return_value=[]):
        from cornerstone.cli import _runtime_adr_mgmt

        rc = _runtime_adr_mgmt(args)
    assert rc == 0


def test_runtime_adr_mgmt_list_with_entries(tmp_path, monkeypatch, capsys):
    """_runtime_adr_mgmt list with entries prints table."""
    monkeypatch.chdir(tmp_path)
    entry = {
        "number": "0001",
        "title": "Test",
        "status": "proposed",
        "date": "2026-01-01",
    }
    args = argparse.Namespace(adr_command="list")
    with patch("cornerstone.runtime.adr_mgmt.list_adrs", return_value=[entry]):
        from cornerstone.cli import _runtime_adr_mgmt

        rc = _runtime_adr_mgmt(args)
    assert rc == 0
    assert "ADR-0001" in capsys.readouterr().out


def test_runtime_adr_mgmt_unknown_command(tmp_path, monkeypatch):
    """_runtime_adr_mgmt unknown command returns 1."""
    monkeypatch.chdir(tmp_path)
    args = argparse.Namespace(adr_command="unknown")
    from cornerstone.cli import _runtime_adr_mgmt

    rc = _runtime_adr_mgmt(args)
    assert rc == 1


def test_dispatch_detect_context_exception():
    """_dispatch falls back to RUNTIME if detect_context raises."""
    args = argparse.Namespace(command="status", mode=None, version=False)
    with (
        patch("cornerstone.context.detect_context", side_effect=RuntimeError("fail")),
        patch("cornerstone.cli._run_runtime", return_value=0) as mock_rt,
    ):
        from cornerstone.cli import _dispatch

        rc = _dispatch(args)
    mock_rt.assert_called_once()
    assert rc == 0


def test_run_factory_unknown_command(capsys):
    """_run_factory unknown command returns 1."""
    args = argparse.Namespace(version=False)
    from cornerstone.cli import _run_factory

    rc = _run_factory("gobbledygook", args)
    assert rc == 1
    assert "Unknown" in capsys.readouterr().err


def test_run_runtime_flow():
    """_run_runtime_extended dispatches 'flow' correctly."""
    args = argparse.Namespace(flow_command="init")
    with patch("cornerstone.runtime.flow.flow_init"):
        from cornerstone.cli import _run_runtime_extended

        rc = _run_runtime_extended("flow", args)
    assert rc == 0


def test_run_runtime_unknown(capsys):
    """_run_runtime unknown command returns 1."""
    args = argparse.Namespace(version=False)
    from cornerstone.cli import _run_runtime

    rc = _run_runtime("gobbledygook", args)
    assert rc == 1
    assert "Unknown" in capsys.readouterr().err


def test_factory_new_prompts_for_name(capsys):
    """_factory_new with no name prompts input."""
    args = argparse.Namespace(
        subtype=None, list=False, starter="base", name=None, output_dir="."
    )
    with (
        patch(
            "cornerstone.factory.new.list_starters_data",
            return_value=[{"name": "base"}],
        ),
        patch("builtins.input", return_value="prompted-proj"),
        patch(
            "cornerstone.factory.new.scaffold_project",
            return_value={
                "path": "/tmp/prompted-proj",
                "files_created": 5,
                "status": "ok",
            },
        ),
        patch("cornerstone.runtime.sync.sync_agents"),
    ):
        from cornerstone.cli import _factory_new

        rc = _factory_new(args)
    assert rc == 0


def test_run_runtime_adr_gate():
    """_run_runtime_gates handles 'adr-gate' command."""
    import sys

    orig_argv = sys.argv
    sys.argv = ["cornerstone", "adr-gate", "--changed-files", "tests/t.py"]
    try:
        with patch("cornerstone.runtime.adr.main"):
            from cornerstone.cli import _run_runtime_gates
            import argparse

            result = _run_runtime_gates("adr-gate", argparse.Namespace())
    finally:
        sys.argv = orig_argv
    assert result == 0


def test_run_runtime_check_commit():
    """_run_runtime_gates handles 'check-commit' command."""
    import sys

    orig_argv = sys.argv
    sys.argv = ["cornerstone", "check-commit", "--message", "feat: x"]
    try:
        with patch("cornerstone.runtime.commit.main"):
            from cornerstone.cli import _run_runtime_gates
            import argparse

            result = _run_runtime_gates("check-commit", argparse.Namespace())
    finally:
        sys.argv = orig_argv
    assert result == 0


def test_run_runtime_emit_event():
    """_run_runtime_extended handles 'emit-event' command."""
    import sys

    orig_argv = sys.argv
    sys.argv = ["cornerstone", "emit-event"]
    try:
        with patch("cornerstone.runtime.emit.main"):
            from cornerstone.cli import _run_runtime_extended
            import argparse

            result = _run_runtime_extended("emit-event", argparse.Namespace())
    finally:
        sys.argv = orig_argv
    assert result == 0


def test_run_runtime_gates_none():
    """_run_runtime_gates returns None for unknown commands."""
    from cornerstone.cli import _run_runtime_gates
    import argparse

    result = _run_runtime_gates("unknown", argparse.Namespace())
    assert result is None


def test_main_version_flag(monkeypatch):
    """main() --version flag prints and exits 0."""
    import sys
    import pytest

    monkeypatch.setattr(sys, "argv", ["cornerstone", "--version"])
    with patch("cornerstone.cli._print_version") as mock_print:
        with pytest.raises(SystemExit) as exc_info:
            from cornerstone.cli import main

            main()
    assert exc_info.value.code == 0
    mock_print.assert_called()
