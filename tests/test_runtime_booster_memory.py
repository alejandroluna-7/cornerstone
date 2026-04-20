"""Tests for cornerstone/runtime/booster.py and cornerstone/runtime/memory.py."""

from __future__ import annotations

import json
import time
from unittest.mock import patch, MagicMock

import pytest

from cornerstone.runtime.booster import (
    apply_format,
    fix_lint,
    local_transform,
    run_booster_task,
)
from cornerstone.runtime.memory import remember, retrieve, _load_memory


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def isolated_memory(tmp_path, monkeypatch):
    """Redirect MEMORY_FILE to tmp_path so tests don't pollute .cornerstone/."""
    import cornerstone.runtime.memory as mem_module

    fake_path = tmp_path / ".cornerstone" / "memory.json"
    monkeypatch.setattr(mem_module, "MEMORY_FILE", fake_path)
    yield fake_path


# ---------------------------------------------------------------------------
# booster.py
# ---------------------------------------------------------------------------


class TestLocalTransform:
    def test_to_upper(self):
        assert local_transform("hello world", "to-upper") == "HELLO WORLD"

    def test_to_lower(self):
        assert local_transform("HELLO WORLD", "to-lower") == "hello world"

    def test_unknown_action_returns_content_unchanged(self):
        content = "some code"
        assert local_transform(content, "unknown-action") == content


class TestApplyFormat:
    def test_ruff_success(self, tmp_path):
        f = tmp_path / "test.py"
        f.write_text("x=1\n")
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            assert apply_format(f) is True
            mock_run.assert_called_once()
            assert "ruff" in mock_run.call_args[0][0]

    def test_ruff_fails_falls_back_to_black(self, tmp_path):
        f = tmp_path / "test.py"
        f.write_text("x=1\n")
        import subprocess

        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = [
                subprocess.CalledProcessError(1, "ruff"),
                MagicMock(returncode=0),
            ]
            assert apply_format(f) is True
            assert mock_run.call_count == 2

    def test_both_fail_returns_false(self, tmp_path):
        f = tmp_path / "test.py"
        f.write_text("x=1\n")
        with patch("subprocess.run", side_effect=FileNotFoundError):
            assert apply_format(f) is False


class TestFixLint:
    def test_ruff_fix_success(self, tmp_path):
        f = tmp_path / "test.py"
        f.write_text("import os\n")
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            assert fix_lint(f) is True

    def test_ruff_fix_failure_returns_false(self, tmp_path):
        f = tmp_path / "test.py"
        f.write_text("x=1\n")
        with patch("subprocess.run", side_effect=FileNotFoundError):
            assert fix_lint(f) is False


class TestRunBoosterTask:
    def test_format_task_delegates_to_apply_format(self, tmp_path):
        f = tmp_path / "test.py"
        f.write_text("x=1\n")
        with patch(
            "cornerstone.runtime.booster.apply_format", return_value=True
        ) as mock:
            result = run_booster_task("format this file", f)
            mock.assert_called_once_with(f)
            assert "formatted" in result.lower()

    def test_lint_task_delegates_to_fix_lint(self, tmp_path):
        f = tmp_path / "test.py"
        f.write_text("import os\n")
        with patch("cornerstone.runtime.booster.fix_lint", return_value=True) as mock:
            result = run_booster_task("fix lint errors", f)
            mock.assert_called_once_with(f)
            assert "lint" in result.lower()

    def test_complex_task_returns_delegation_message(self, tmp_path):
        f = tmp_path / "test.py"
        f.write_text("x=1\n")
        result = run_booster_task("refactor auth module", f)
        assert "LLM" in result or "complex" in result.lower()


# ---------------------------------------------------------------------------
# memory.py
# ---------------------------------------------------------------------------


class TestRememberAndRetrieve:
    def test_remember_creates_file(self, isolated_memory):
        remember("Claude wrote the SPARC skill")
        assert isolated_memory.exists()

    def test_remember_stores_content(self, isolated_memory):
        remember("Claude wrote the SPARC skill")
        data = json.loads(isolated_memory.read_text())
        assert len(data) == 1
        assert data[0]["content"] == "Claude wrote the SPARC skill"

    def test_remember_stores_timestamp(self, isolated_memory):
        before = time.time()
        remember("test entry")
        after = time.time()
        data = json.loads(isolated_memory.read_text())
        assert before <= data[0]["timestamp"] <= after

    def test_remember_stores_metadata(self, isolated_memory):
        remember("pattern found", metadata={"namespace": "patterns", "agent": "claude"})
        data = json.loads(isolated_memory.read_text())
        assert data[0]["metadata"]["namespace"] == "patterns"
        assert data[0]["metadata"]["agent"] == "claude"

    def test_multiple_entries_accumulate(self, isolated_memory):
        remember("entry one")
        remember("entry two")
        data = json.loads(isolated_memory.read_text())
        assert len(data) == 2

    def test_retrieve_returns_matching_entries(self, isolated_memory):
        remember("SPARC methodology for complex features")
        remember("ruff formatting booster")
        remember("ADR writing protocol")
        results = retrieve("SPARC features")
        assert len(results) >= 1
        assert any("SPARC" in r for r in results)

    def test_retrieve_respects_limit(self, isolated_memory):
        for i in range(10):
            remember(f"pattern {i} sparc memory")
        results = retrieve("sparc memory", limit=3)
        assert len(results) <= 3

    def test_retrieve_returns_empty_when_no_match(self, isolated_memory):
        remember("completely unrelated content about databases")
        results = retrieve("SPARC methodology")
        assert results == []

    def test_retrieve_on_empty_memory_returns_empty(self, isolated_memory):
        results = retrieve("anything")
        assert results == []

    def test_load_memory_handles_corrupt_file(self, isolated_memory):
        isolated_memory.parent.mkdir(parents=True, exist_ok=True)
        isolated_memory.write_text("not valid json{{{")
        result = _load_memory()
        assert result == []

    def test_build_knowledge_graph_returns_placeholder(self):
        from cornerstone.runtime.memory import build_knowledge_graph

        result = build_knowledge_graph()
        assert "status" in result
        assert "not yet implemented" in result["status"]
