"""Example nodes — pure transformation functions. No I/O. No side effects.

Replace with your domain logic.
Every function here must have a corresponding unit test in tests/unit/pipelines/example/test_nodes.py.
"""
import pandas as pd


def filter_active(data: pd.DataFrame, active_column: str) -> pd.DataFrame:
    """Filters rows where active_column is truthy.

    Args:
        data: Input DataFrame. Must contain the column named by active_column.
        active_column: Name of the boolean/truthy column to filter on.

    Returns:
        DataFrame containing only rows where active_column is truthy.

    Raises:
        KeyError: If active_column is not present in data.
    """
    if active_column not in data.columns:
        raise KeyError(f"Column '{active_column}' not found in data. Available: {list(data.columns)}")
    return data[data[active_column].astype(bool)].reset_index(drop=True)


def add_row_id(data: pd.DataFrame, id_prefix: str) -> pd.DataFrame:
    """Adds a stable string row ID column to the DataFrame.

    Args:
        data: Input DataFrame.
        id_prefix: Prefix for generated IDs (e.g. 'sql_obj').

    Returns:
        DataFrame with an additional 'row_id' column: '<id_prefix>_0', '<id_prefix>_1', ...
    """
    result = data.copy()
    result["row_id"] = [f"{id_prefix}_{i}" for i in range(len(data))]
    return result
