"""
charts.py — Chart Generation Service
Generates matplotlib/seaborn charts and encodes them as base64 PNG strings
so they can be embedded directly in the API JSON response and HTML report.
"""

import io
import base64
import warnings

import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import seaborn as sns

# Use non-interactive backend — no display needed
matplotlib.use("Agg")
warnings.filterwarnings("ignore")

# ── Shared Style ─────────────────────────────────────────────────────────────
PALETTE = "viridis"
BG_COLOR = "#0f1117"
TEXT_COLOR = "#e2e8f0"
GRID_COLOR = "#1e2533"

def _apply_dark_style():
    plt.rcParams.update({
        "figure.facecolor": BG_COLOR,
        "axes.facecolor": "#161b27",
        "axes.edgecolor": GRID_COLOR,
        "axes.labelcolor": TEXT_COLOR,
        "xtick.color": TEXT_COLOR,
        "ytick.color": TEXT_COLOR,
        "text.color": TEXT_COLOR,
        "grid.color": GRID_COLOR,
        "grid.linestyle": "--",
        "grid.alpha": 0.5,
        "font.family": "DejaVu Sans",
    })


def _fig_to_base64(fig) -> str:
    """Convert a matplotlib figure to a base64-encoded PNG string."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=120, facecolor=BG_COLOR)
    buf.seek(0)
    encoded = base64.b64encode(buf.read()).decode("utf-8")
    plt.close(fig)
    return encoded


def generate_charts(df: pd.DataFrame, max_cols: int = 10) -> dict[str, str]:
    """
    Generate a set of EDA charts for the dataframe.

    Args:
        df: Input dataframe.
        max_cols: Maximum number of numeric columns to chart individually.

    Returns:
        Dict mapping chart names to base64-encoded PNG strings.
    """
    _apply_dark_style()
    charts = {}
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()[:max_cols]
    categorical_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()

    # ── 1. Histograms ─────────────────────────────────────────────────────
    if numeric_cols:
        n = len(numeric_cols)
        ncols = min(3, n)
        nrows = (n + ncols - 1) // ncols
        fig, axes = plt.subplots(nrows, ncols, figsize=(6 * ncols, 4 * nrows))
        axes = np.array(axes).flatten() if n > 1 else [axes]

        for i, col in enumerate(numeric_cols):
            ax = axes[i]
            data = df[col].dropna()
            ax.hist(data, bins=30, color="#6366f1", edgecolor="#818cf8", alpha=0.85)
            ax.set_title(col, fontsize=11, fontweight="bold", color=TEXT_COLOR)
            ax.set_xlabel("Value", fontsize=9)
            ax.set_ylabel("Frequency", fontsize=9)
            ax.grid(True)

        # Hide unused axes
        for j in range(i + 1, len(axes)):
            axes[j].set_visible(False)

        fig.suptitle("Feature Distributions", fontsize=15, fontweight="bold", color=TEXT_COLOR, y=1.02)
        fig.tight_layout()
        charts["histograms"] = _fig_to_base64(fig)

    # ── 2. Correlation Heatmap ────────────────────────────────────────────
    if len(numeric_cols) >= 2:
        corr = df[numeric_cols].corr()
        fig, ax = plt.subplots(figsize=(max(8, len(numeric_cols)), max(6, len(numeric_cols) - 1)))
        mask = np.triu(np.ones_like(corr, dtype=bool))
        sns.heatmap(
            corr, mask=mask, ax=ax, annot=True, fmt=".2f",
            cmap="coolwarm", linewidths=0.5, linecolor=GRID_COLOR,
            annot_kws={"size": 9}, vmin=-1, vmax=1,
            cbar_kws={"shrink": 0.8},
        )
        ax.set_title("Correlation Heatmap", fontsize=14, fontweight="bold", color=TEXT_COLOR, pad=15)
        fig.tight_layout()
        charts["correlation_heatmap"] = _fig_to_base64(fig)

    # ── 3. Box Plots ──────────────────────────────────────────────────────
    if numeric_cols:
        n = len(numeric_cols)
        ncols = min(3, n)
        nrows = (n + ncols - 1) // ncols
        fig, axes = plt.subplots(nrows, ncols, figsize=(6 * ncols, 4 * nrows))
        axes = np.array(axes).flatten() if n > 1 else [axes]
        colors = sns.color_palette("viridis", n)

        for i, col in enumerate(numeric_cols):
            ax = axes[i]
            data = df[col].dropna()
            bp = ax.boxplot(data, patch_artist=True, notch=False,
                            medianprops=dict(color="#f59e0b", linewidth=2))
            bp["boxes"][0].set_facecolor(colors[i % len(colors)])
            bp["boxes"][0].set_alpha(0.7)
            ax.set_title(col, fontsize=11, fontweight="bold", color=TEXT_COLOR)
            ax.set_ylabel("Value", fontsize=9)
            ax.grid(True, axis="y")

        for j in range(i + 1, len(axes)):
            axes[j].set_visible(False)

        fig.suptitle("Feature Box Plots (Outlier View)", fontsize=15, fontweight="bold", color=TEXT_COLOR, y=1.02)
        fig.tight_layout()
        charts["box_plots"] = _fig_to_base64(fig)

    # ── 4. Missing Values Bar Chart ───────────────────────────────────────
    missing = df.isnull().mean() * 100
    missing = missing[missing > 0].sort_values(ascending=False)
    if not missing.empty:
        fig, ax = plt.subplots(figsize=(max(8, len(missing) * 0.7), 5))
        bars = ax.bar(missing.index, missing.values, color="#ef4444", alpha=0.85, edgecolor="#fca5a5")
        ax.set_xlabel("Column", fontsize=10)
        ax.set_ylabel("Missing %", fontsize=10)
        ax.set_title("Missing Values per Column", fontsize=14, fontweight="bold", color=TEXT_COLOR)
        ax.set_ylim(0, 100)
        ax.grid(True, axis="y")
        plt.xticks(rotation=45, ha="right")
        # Add value labels on bars
        for bar, val in zip(bars, missing.values):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1,
                    f"{val:.1f}%", ha="center", va="bottom", fontsize=8, color=TEXT_COLOR)
        fig.tight_layout()
        charts["missing_values"] = _fig_to_base64(fig)

    # ── 5. Top Categorical Value Counts ──────────────────────────────────
    cat_cols_to_plot = [c for c in categorical_cols if df[c].nunique() <= 20][:4]
    for col in cat_cols_to_plot:
        counts = df[col].value_counts().head(10)
        fig, ax = plt.subplots(figsize=(8, 4))
        colors_cat = sns.color_palette("viridis", len(counts))
        ax.barh(counts.index.astype(str)[::-1], counts.values[::-1],
                color=colors_cat[::-1], edgecolor=GRID_COLOR, alpha=0.85)
        ax.set_title(f"Value Counts — {col}", fontsize=13, fontweight="bold", color=TEXT_COLOR)
        ax.set_xlabel("Count", fontsize=9)
        ax.grid(True, axis="x")
        fig.tight_layout()
        charts[f"cat_{col}"] = _fig_to_base64(fig)

    return charts
