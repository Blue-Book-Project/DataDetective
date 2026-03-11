"""
profiler.py — Dataset Profiling Service
Computes shape, dtypes, missing values, duplicates, and memory usage.
"""

import pandas as pd
import numpy as np


def profile_dataset(df: pd.DataFrame) -> dict:
    """
    Generate a comprehensive profile of the dataframe.

    Returns a dict with:
    - shape: (rows, cols)
    - columns: per-column metadata
    - missing_summary: total missing cells and percentage
    - duplicate_rows: count of duplicate rows
    - memory_usage_mb: total memory in MB
    """
    n_rows, n_cols = df.shape
    total_cells = n_rows * n_cols
    missing_counts = df.isnull().sum()
    missing_pct = (missing_counts / n_rows * 100).round(2)
    duplicate_count = int(df.duplicated().sum())

    columns = []
    for col in df.columns:
        col_info = {
            "name": col,
            "dtype": str(df[col].dtype),
            "missing_count": int(missing_counts[col]),
            "missing_pct": float(missing_pct[col]),
            "unique_count": int(df[col].nunique()),
            "unique_pct": round(df[col].nunique() / n_rows * 100, 2),
        }

        # Numeric stats
        if pd.api.types.is_numeric_dtype(df[col]):
            desc = df[col].describe()
            col_info.update({
                "mean": round(float(desc["mean"]), 4) if not np.isnan(desc["mean"]) else None,
                "std": round(float(desc["std"]), 4) if not np.isnan(desc["std"]) else None,
                "min": round(float(desc["min"]), 4),
                "max": round(float(desc["max"]), 4),
                "median": round(float(df[col].median()), 4),
                "q25": round(float(desc["25%"]), 4),
                "q75": round(float(desc["75%"]), 4),
            })
        # Categorical stats
        else:
            top_values = df[col].value_counts().head(5).to_dict()
            col_info["top_values"] = {str(k): int(v) for k, v in top_values.items()}

        columns.append(col_info)

    total_missing = int(missing_counts.sum())
    memory_mb = round(df.memory_usage(deep=True).sum() / 1024 / 1024, 4)

    return {
        "shape": {"rows": n_rows, "cols": n_cols},
        "columns": columns,
        "missing_summary": {
            "total_missing_cells": total_missing,
            "total_cells": total_cells,
            "missing_pct": round(total_missing / total_cells * 100, 2) if total_cells > 0 else 0.0,
        },
        "duplicate_rows": duplicate_count,
        "memory_usage_mb": memory_mb,
        "numeric_cols": [c["name"] for c in columns if "mean" in c],
        "categorical_cols": [c["name"] for c in columns if "top_values" in c],
    }
