"""Tests for example pipeline nodes.

We test USAGE: given specific inputs, the node produces the expected output.
We do NOT test internal state, mock internal calls, or assert on implementation details.
Every code path in nodes.py must be exercised here (100% coverage).
"""
import pandas as pd
import pytest

from {{cookiecutter.package_name}}.pipelines.example.nodes import add_row_id, filter_active

# ── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def mixed_df() -> pd.DataFrame:
    """DataFrame with active and inactive rows."""
    return pd.DataFrame({
        "name": ["alpha", "beta", "gamma", "delta", "epsilon"],
        "active": [True, False, True, False, True],
        "value": [1, 2, 3, 4, 5],
    })


@pytest.fixture
def empty_df() -> pd.DataFrame:
    return pd.DataFrame({"name": pd.Series([], dtype=str), "active": pd.Series([], dtype=bool)})


# ── filter_active ─────────────────────────────────────────────────────────────

class TestFilterActive:
    def test_keeps_only_active_rows(self, mixed_df: pd.DataFrame) -> None:
        result = filter_active(mixed_df, "active")
        assert len(result) == 3
        assert all(result["active"])

    def test_resets_index(self, mixed_df: pd.DataFrame) -> None:
        result = filter_active(mixed_df, "active")
        assert list(result.index) == [0, 1, 2]

    def test_preserves_other_columns(self, mixed_df: pd.DataFrame) -> None:
        result = filter_active(mixed_df, "active")
        assert "name" in result.columns
        assert "value" in result.columns

    def test_empty_input_returns_empty(self, empty_df: pd.DataFrame) -> None:
        result = filter_active(empty_df, "active")
        assert len(result) == 0
        assert "active" in result.columns

    def test_missing_column_raises_key_error(self, mixed_df: pd.DataFrame) -> None:
        with pytest.raises(KeyError, match="'nonexistent'"):
            filter_active(mixed_df, "nonexistent")

    def test_all_active_returns_full_dataframe(self) -> None:
        df = pd.DataFrame({"active": [True, True, True], "v": [1, 2, 3]})
        result = filter_active(df, "active")
        assert len(result) == 3

    def test_none_active_returns_empty(self) -> None:
        df = pd.DataFrame({"active": [False, False], "v": [1, 2]})
        result = filter_active(df, "active")
        assert len(result) == 0


# ── add_row_id ────────────────────────────────────────────────────────────────

class TestAddRowId:
    def test_adds_row_id_column(self) -> None:
        df = pd.DataFrame({"x": [10, 20, 30]})
        result = add_row_id(df, "item")
        assert "row_id" in result.columns

    def test_row_id_format_uses_prefix_and_index(self) -> None:
        df = pd.DataFrame({"x": [10, 20, 30]})
        result = add_row_id(df, "rec")
        assert list(result["row_id"]) == ["rec_0", "rec_1", "rec_2"]

    def test_does_not_mutate_input(self) -> None:
        df = pd.DataFrame({"x": [1, 2]})
        original_cols = list(df.columns)
        add_row_id(df, "r")
        assert list(df.columns) == original_cols

    def test_empty_input_returns_empty_with_row_id_column(self) -> None:
        df = pd.DataFrame({"x": pd.Series([], dtype=int)})
        result = add_row_id(df, "r")
        assert "row_id" in result.columns
        assert len(result) == 0

    def test_single_row(self) -> None:
        df = pd.DataFrame({"x": [42]})
        result = add_row_id(df, "single")
        assert result["row_id"].iloc[0] == "single_0"
