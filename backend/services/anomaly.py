"""
anomaly.py — Anomaly Detection Service
Detects outliers, skewed distributions, zero-variance columns,
constant columns, and potential ID columns.
"""

import pandas as pd
import numpy as np
from scipy import stats


def detect_anomalies(df: pd.DataFrame) -> list[dict]:
    """
    Scan the dataframe for suspicious patterns and anomalies.

    Returns a list of anomaly dicts, each with:
    - type: anomaly category
    - column: affected column (or None for dataset-level)
    - severity: 'high' | 'medium' | 'low'
    - message: human-readable description
    - details: extra data (optional)
    """
    anomalies = []
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    # ── 1. IQR-Based Outliers ───────────────────────────────────────────────
    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) < 4:
            continue
        q1, q3 = series.quantile(0.25), series.quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outlier_count = int(((series < lower) | (series > upper)).sum())
        outlier_pct = round(outlier_count / len(series) * 100, 2)
        if outlier_pct > 1:
            severity = "high" if outlier_pct > 10 else "medium" if outlier_pct > 5 else "low"
            anomalies.append({
                "type": "outliers",
                "column": col,
                "severity": severity,
                "message": f"'{col}' has {outlier_count} outliers ({outlier_pct}% of non-null values) based on IQR method.",
                "details": {"outlier_count": outlier_count, "outlier_pct": outlier_pct, "lower_fence": round(lower, 4), "upper_fence": round(upper, 4)},
            })

    # ── 2. Highly Skewed Distributions ─────────────────────────────────────
    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) < 8:
            continue
        skewness = float(series.skew())
        if abs(skewness) > 1:
            severity = "high" if abs(skewness) > 3 else "medium"
            direction = "right (positive)" if skewness > 0 else "left (negative)"
            anomalies.append({
                "type": "skewed_distribution",
                "column": col,
                "severity": severity,
                "message": f"'{col}' is strongly skewed {direction} (skewness={skewness:.2f}). Consider log-transform or Box-Cox.",
                "details": {"skewness": round(skewness, 4)},
            })

    # ── 3. Zero-Variance / Constant Columns ────────────────────────────────
    for col in numeric_cols:
        if df[col].dropna().std() == 0:
            anomalies.append({
                "type": "zero_variance",
                "column": col,
                "severity": "high",
                "message": f"'{col}' is a constant column — it carries no information and should be dropped.",
                "details": {},
            })

    # ── 4. High Missing Value Columns ───────────────────────────────────────
    for col in df.columns:
        missing_pct = df[col].isnull().mean() * 100
        if missing_pct > 30:
            severity = "high" if missing_pct > 60 else "medium"
            anomalies.append({
                "type": "high_missing",
                "column": col,
                "severity": severity,
                "message": f"'{col}' is missing {missing_pct:.1f}% of its values.",
                "details": {"missing_pct": round(missing_pct, 2)},
            })

    # ── 5. Potential ID Columns ─────────────────────────────────────────────
    for col in df.columns:
        unique_ratio = df[col].nunique() / len(df)
        col_lower = col.lower()
        if unique_ratio > 0.95 and ("id" in col_lower or "key" in col_lower or "uuid" in col_lower or unique_ratio == 1.0):
            anomalies.append({
                "type": "potential_id_column",
                "column": col,
                "severity": "low",
                "message": f"'{col}' has {unique_ratio*100:.1f}% unique values — likely an ID/index column that should be excluded from analysis.",
                "details": {"unique_ratio": round(unique_ratio, 4)},
            })

    # ── 6. High Correlation Pairs ───────────────────────────────────────────
    if len(numeric_cols) >= 2:
        corr_matrix = df[numeric_cols].corr().abs()
        upper_triangle = corr_matrix.where(
            np.triu(np.ones(corr_matrix.shape), k=1).astype(bool)
        )
        high_corr_pairs = [
            (col, row, round(float(upper_triangle.loc[row, col]), 4))
            for col in upper_triangle.columns
            for row in upper_triangle.index
            if pd.notna(upper_triangle.loc[row, col]) and upper_triangle.loc[row, col] > 0.85
        ]
        for col_a, col_b, corr_val in high_corr_pairs:
            anomalies.append({
                "type": "high_correlation",
                "column": f"{col_a} ↔ {col_b}",
                "severity": "medium",
                "message": f"'{col_a}' and '{col_b}' are highly correlated (r={corr_val}). One may be redundant.",
                "details": {"correlation": corr_val},
            })

    # ── 7. Duplicate Rows ───────────────────────────────────────────────────
    dup_count = int(df.duplicated().sum())
    if dup_count > 0:
        dup_pct = round(dup_count / len(df) * 100, 2)
        anomalies.append({
            "type": "duplicate_rows",
            "column": None,
            "severity": "high" if dup_pct > 5 else "medium",
            "message": f"Dataset contains {dup_count} duplicate rows ({dup_pct}% of total).",
            "details": {"duplicate_count": dup_count, "duplicate_pct": dup_pct},
        })

    return anomalies
