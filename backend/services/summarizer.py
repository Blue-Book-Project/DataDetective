"""
summarizer.py — Natural Language Summary Generator
Builds a human-readable summary of the EDA findings from profile + anomalies data.
"""


def generate_summary(profile: dict, anomalies: list[dict]) -> str:
    """
    Convert profiling and anomaly data into a readable natural-language summary.

    Args:
        profile: Output from profiler.profile_dataset()
        anomalies: Output from anomaly.detect_anomalies()

    Returns:
        A multi-paragraph string summarising the dataset.
    """
    rows = profile["shape"]["rows"]
    cols = profile["shape"]["cols"]
    missing_pct = profile["missing_summary"]["missing_pct"]
    duplicates = profile["duplicate_rows"]
    memory = profile["memory_usage_mb"]
    numeric_cols = profile["numeric_cols"]
    categorical_cols = profile["categorical_cols"]

    lines = []

    # ── Overview ─────────────────────────────────────────────────────────────
    lines.append(
        f"📊 **Dataset Overview**: This dataset contains **{rows:,} rows** and **{cols} columns** "
        f"({len(numeric_cols)} numeric, {len(categorical_cols)} categorical), "
        f"occupying {memory} MB in memory."
    )

    # ── Data Quality ─────────────────────────────────────────────────────────
    quality_parts = []
    if missing_pct == 0:
        quality_parts.append("no missing values")
    elif missing_pct < 5:
        quality_parts.append(f"a low missing-value rate of **{missing_pct}%**")
    elif missing_pct < 20:
        quality_parts.append(f"a moderate missing-value rate of **{missing_pct}%** — imputation is recommended")
    else:
        quality_parts.append(f"a **high missing-value rate of {missing_pct}%** — careful imputation or column removal is needed")

    if duplicates == 0:
        quality_parts.append("no duplicate rows")
    else:
        dup_pct = round(duplicates / rows * 100, 1)
        quality_parts.append(f"**{duplicates:,} duplicate rows** ({dup_pct}% of data)")

    lines.append(f"🔍 **Data Quality**: The dataset has {' and '.join(quality_parts)}.")

    # ── Anomalies ────────────────────────────────────────────────────────────
    high = [a for a in anomalies if a["severity"] == "high"]
    medium = [a for a in anomalies if a["severity"] == "medium"]
    low = [a for a in anomalies if a["severity"] == "low"]

    if not anomalies:
        lines.append("✅ **Anomaly Detection**: No significant anomalies were detected. The dataset appears clean.")
    else:
        lines.append(
            f"⚠️ **Anomaly Detection**: Found **{len(anomalies)} issue(s)** — "
            f"{len(high)} high, {len(medium)} medium, {len(low)} low severity."
        )
        # Highlight top high-severity ones
        for a in high[:3]:
            lines.append(f"  - 🔴 {a['message']}")
        for a in medium[:2]:
            lines.append(f"  - 🟡 {a['message']}")

    # ── Outlier Summary ───────────────────────────────────────────────────────
    outlier_cols = [a for a in anomalies if a["type"] == "outliers"]
    if outlier_cols:
        names = ", ".join(f"**{a['column']}**" for a in outlier_cols[:4])
        lines.append(
            f"📌 **Outliers**: Detected in {len(outlier_cols)} column(s): {names}. "
            "Consider capping, winsorizing, or using robust scalers."
        )

    # ── Correlation Summary ──────────────────────────────────────────────────
    corr_pairs = [a for a in anomalies if a["type"] == "high_correlation"]
    if corr_pairs:
        lines.append(
            f"🔗 **High Correlation**: {len(corr_pairs)} feature pair(s) show strong correlation (r > 0.85). "
            "Check for multicollinearity before modeling."
        )

    # ── Skewness ─────────────────────────────────────────────────────────────
    skewed = [a for a in anomalies if a["type"] == "skewed_distribution"]
    if skewed:
        names = ", ".join(f"**{a['column']}**" for a in skewed[:3])
        lines.append(
            f"📐 **Skewed Features**: {len(skewed)} column(s) are highly skewed — {names}. "
            "Log or power transforms may improve model performance."
        )

    # ── Recommendation ───────────────────────────────────────────────────────
    if missing_pct > 0 or duplicates > 0 or high:
        lines.append(
            "💡 **Recommendation**: Before modeling, address missing values, remove duplicates, "
            "and investigate high-severity anomalies flagged above."
        )
    else:
        lines.append(
            "💡 **Recommendation**: Dataset appears ready for feature engineering and model training."
        )

    return "\n\n".join(lines)
