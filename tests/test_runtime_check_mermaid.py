"""Tests for cornerstone.runtime.check_mermaid (ADR-0084)."""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import MagicMock, patch

from cornerstone.runtime.check_mermaid import (
    _check_file,
    _find_mermaid_files,
    _validate_with_mmdc,
    main,
)


# ---------------------------------------------------------------------------
# _check_file
# ---------------------------------------------------------------------------


def test_check_file_clean(tmp_path):
    f = tmp_path / "clean.mermaid"
    f.write_text("graph LR\n  A --> B\n")
    assert _check_file(str(f)) == []


def test_check_file_backtick(tmp_path):
    f = tmp_path / "bad.mermaid"
    f.write_text("graph LR\n  A[`node`] --> B\n")
    errors = _check_file(str(f))
    assert len(errors) == 1
    assert "Backtick" in errors[0]


def test_check_file_literal_newline(tmp_path):
    f = tmp_path / "bad_nl.mermaid"
    f.write_text("graph LR\n  A[Label\\nSub] --> B\n")
    errors = _check_file(str(f))
    assert len(errors) == 1
    assert "<br/>" in errors[0]


def test_check_file_both_errors(tmp_path):
    f = tmp_path / "both.mermaid"
    f.write_text("graph LR\n  A[`x\\ny`] --> B\n")
    errors = _check_file(str(f))
    assert len(errors) == 2


# ---------------------------------------------------------------------------
# _find_mermaid_files
# ---------------------------------------------------------------------------


def test_find_mermaid_files_none(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert _find_mermaid_files() == []


def test_find_mermaid_files_found(tmp_path, monkeypatch):
    (tmp_path / "a.mermaid").write_text("graph LR\n  X --> Y\n")
    (tmp_path / "b.txt").write_text("not mermaid")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "c.mermaid").write_text("graph TD\n  P --> Q\n")
    monkeypatch.chdir(tmp_path)
    found = _find_mermaid_files()
    assert len(found) == 2
    assert any("a.mermaid" in p for p in found)
    assert any("c.mermaid" in p for p in found)


# ---------------------------------------------------------------------------
# _validate_with_mmdc
# ---------------------------------------------------------------------------


def test_validate_mmdc_not_available(tmp_path):
    f = tmp_path / "arch.mermaid"
    f.write_text("graph LR\n  A --> B\n")
    with patch("subprocess.run", side_effect=FileNotFoundError("npx not found")):
        errors = _validate_with_mmdc(str(f))
    assert errors == []


def test_validate_mmdc_success(tmp_path):
    f = tmp_path / "arch.mermaid"
    f.write_text("graph LR\n  A --> B\n")
    mock_result = MagicMock()
    mock_result.returncode = 0
    with patch("subprocess.run", return_value=mock_result):
        errors = _validate_with_mmdc(str(f))
    assert errors == []


def test_validate_mmdc_failure(tmp_path):
    f = tmp_path / "bad.mermaid"
    f.write_text("not valid")
    mock_result = MagicMock()
    mock_result.returncode = 1
    mock_result.stderr = "Parse error"
    with patch("subprocess.run", return_value=mock_result):
        errors = _validate_with_mmdc(str(f))
    assert len(errors) == 1
    assert "Parse error" in errors[0]


def test_validate_mmdc_cleans_up_svg(tmp_path):
    f = tmp_path / "arch.mermaid"
    f.write_text("graph LR\n  A --> B\n")
    svg = str(f) + ".tmp.svg"
    mock_result = MagicMock()
    mock_result.returncode = 0

    def fake_run(*args, **kwargs):
        Path(svg).write_text("<svg/>")
        return mock_result

    with patch("subprocess.run", side_effect=fake_run):
        _validate_with_mmdc(str(f))

    assert not os.path.exists(svg)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def test_main_no_files_auto_discover(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main() == 0


def test_main_explicit_valid(tmp_path):
    f = tmp_path / "ok.mermaid"
    f.write_text("graph LR\n  A --> B\n")
    assert main(files=[str(f)]) == 0


def test_main_explicit_invalid(tmp_path):
    f = tmp_path / "bad.mermaid"
    f.write_text("graph LR\n  A[`x`] --> B\n")
    assert main(files=[str(f)]) == 1


def test_main_full_validation_delegates(tmp_path):
    f = tmp_path / "ok.mermaid"
    f.write_text("graph LR\n  A --> B\n")
    mock_result = MagicMock()
    mock_result.returncode = 0
    with patch("subprocess.run", return_value=mock_result):
        assert main(files=[str(f)], full=True) == 0


def test_main_auto_discover_finds_files(tmp_path, monkeypatch):
    (tmp_path / "a.mermaid").write_text("graph LR\n  A --> B\n")
    monkeypatch.chdir(tmp_path)
    assert main() == 0
