"""
visualizations.py – generate box plot + scatter plot for the technical report.
"""
import os
import warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")          # non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

warnings.filterwarnings("ignore")

# ── colour palette matching the website
PALETTE = {
    "bg":       "#0B1120",
    "panel":    "#111827",
    "accent":   "#00D4AA",
    "purple":   "#7C3AED",
    "red":      "#EF4444",
    "text":     "#E2E8F0",
    "gridline": "#1E2D45",
}


def _style_ax(ax, fig):
    fig.patch.set_facecolor(PALETTE["bg"])
    ax.set_facecolor(PALETTE["panel"])
    ax.tick_params(colors=PALETTE["text"])
    ax.xaxis.label.set_color(PALETTE["text"])
    ax.yaxis.label.set_color(PALETTE["text"])
    ax.title.set_color(PALETTE["accent"])
    for spine in ax.spines.values():
        spine.set_edgecolor(PALETTE["gridline"])
    ax.grid(color=PALETTE["gridline"], linewidth=0.7, linestyle="--", alpha=0.7)


def _safe_amounts(df):
    """Return a clean float Series of amounts from a dataframe."""
    if df is None or df.empty or "amount" not in df.columns:
        return pd.Series([], dtype=float)
    return (
        df["amount"]
        .astype(str)
        .str.replace(",", "", regex=False)
        .str.extract(r"([\d.]+)")[0]
        .dropna()
        .astype(float)
    )


def _anomaly_mask(df, amounts_series):
    """Boolean mask – True where row is anomaly."""
    if df is None or df.empty or "is_anomaly" not in df.columns:
        return pd.Series([False] * len(amounts_series), dtype=bool)
    mask = (
        df["is_anomaly"]
        .astype(str)
        .str.lower()
        .isin(["true", "1", "yes"])
    )
    return mask.reset_index(drop=True).iloc[: len(amounts_series)]


# ─────────────────────────────────────────────────────────────────
def generate_plots(db_df: pd.DataFrame, session_df: pd.DataFrame, out_dir: str):
    os.makedirs(out_dir, exist_ok=True)

    # ── Combine data: prefer session, fall back to database
    combined_df = pd.concat([db_df, session_df], ignore_index=True) if not session_df.empty else db_df
    amounts     = _safe_amounts(combined_df)

    if amounts.empty:
        # create placeholder images
        _placeholder(out_dir, "boxplot.png", "No data yet – upload invoices first")
        _placeholder(out_dir, "scatter.png", "No data yet – upload invoices first")
        return

    anomaly_mask = _anomaly_mask(combined_df, amounts)

    # ── Identify statistical outliers via IQR for annotation
    q1, q3 = amounts.quantile(0.25), amounts.quantile(0.75)
    iqr = q3 - q1
    lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr

    # ════════════════════════════════════════════════════════
    #  BOX PLOT
    # ════════════════════════════════════════════════════════
    fig, ax = plt.subplots(figsize=(9, 5))
    _style_ax(ax, fig)

    bp = ax.boxplot(
        amounts,
        vert=True,
        patch_artist=True,
        notch=False,
        widths=0.4,
        medianprops=dict(color=PALETTE["accent"], linewidth=2.5),
        whiskerprops=dict(color=PALETTE["text"], linewidth=1.2),
        capprops=dict(color=PALETTE["text"], linewidth=1.5),
        flierprops=dict(marker="D", markerfacecolor=PALETTE["red"],
                        markeredgecolor=PALETTE["red"], markersize=7, alpha=0.85),
        boxprops=dict(facecolor="#1E2D45", edgecolor=PALETTE["purple"], linewidth=2),
    )

    # Jitter strip
    jitter = np.random.uniform(-0.12, 0.12, size=len(amounts))
    normal_mask = ~anomaly_mask.values[:len(amounts)]
    ax.scatter(
        1 + jitter[normal_mask], amounts.values[normal_mask],
        color=PALETTE["accent"], alpha=0.55, s=28, zorder=3, label="Normal"
    )
    ax.scatter(
        1 + jitter[~normal_mask], amounts.values[~normal_mask],
        color=PALETTE["red"], alpha=0.85, s=48, zorder=4,
        marker="^", label="Anomaly (model)"
    )

    ax.set_xticks([1])
    ax.set_xticklabels(["Invoice Amounts"])
    ax.set_ylabel("Amount (₹)", fontsize=11)
    ax.set_title("Distribution of Invoice Amounts — Box Plot", fontsize=14, pad=14)
    ax.legend(facecolor=PALETTE["panel"], edgecolor=PALETTE["gridline"],
              labelcolor=PALETTE["text"], fontsize=9)

    # Stat annotation
    stats_text = (f"n = {len(amounts)}   "
                  f"Median = ₹{amounts.median():,.2f}   "
                  f"IQR = ₹{iqr:,.2f}")
    fig.text(0.5, 0.01, stats_text, ha="center", fontsize=9,
             color=PALETTE["text"], alpha=0.7)

    plt.tight_layout(rect=[0, 0.04, 1, 1])
    fig.savefig(os.path.join(out_dir, "boxplot.png"), dpi=130,
                bbox_inches="tight", facecolor=PALETTE["bg"])
    plt.close(fig)

    # ════════════════════════════════════════════════════════
    #  SCATTER PLOT
    # ════════════════════════════════════════════════════════
    fig, ax = plt.subplots(figsize=(10, 5))
    _style_ax(ax, fig)

    x = np.arange(len(amounts))

    normal_idx  = x[normal_mask]
    anomaly_idx = x[~normal_mask]

    ax.scatter(normal_idx,  amounts.values[normal_mask],
               color=PALETTE["accent"], alpha=0.7, s=45,
               zorder=3, label="Normal invoice")
    ax.scatter(anomaly_idx, amounts.values[~normal_mask],
               color=PALETTE["red"], alpha=0.9, s=70,
               marker="^", zorder=4, label="Anomaly (model flag)")

    # IQR fence lines
    ax.axhline(upper, color=PALETTE["purple"], linestyle="--",
               linewidth=1.3, alpha=0.8, label=f"IQR Upper Fence (₹{upper:,.0f})")
    ax.axhline(lower, color="#F59E0B",  linestyle="--",
               linewidth=1.3, alpha=0.8, label=f"IQR Lower Fence (₹{lower:,.0f})")
    ax.axhline(amounts.mean(), color=PALETTE["text"], linestyle=":",
               linewidth=1.1, alpha=0.6, label=f"Mean (₹{amounts.mean():,.0f})")

    # Annotate extreme points
    for idx in anomaly_idx[:5]:            # label up to 5 anomalies
        ax.annotate(
            f"₹{amounts.iloc[idx]:,.0f}",
            xy=(idx, amounts.iloc[idx]),
            xytext=(5, 5), textcoords="offset points",
            fontsize=7.5, color=PALETTE["red"], alpha=0.9,
        )

    ax.set_xlabel("Invoice Index", fontsize=11)
    ax.set_ylabel("Amount (₹)", fontsize=11)
    ax.set_title("Invoice Amounts — Outlier Scatter Plot", fontsize=14, pad=14)
    ax.legend(facecolor=PALETTE["panel"], edgecolor=PALETTE["gridline"],
              labelcolor=PALETTE["text"], fontsize=8.5, loc="upper left")

    plt.tight_layout()
    fig.savefig(os.path.join(out_dir, "scatter.png"), dpi=130,
                bbox_inches="tight", facecolor=PALETTE["bg"])
    plt.close(fig)


def _placeholder(out_dir, name, msg):
    fig, ax = plt.subplots(figsize=(8, 4))
    fig.patch.set_facecolor(PALETTE["bg"])
    ax.set_facecolor(PALETTE["bg"])
    ax.text(0.5, 0.5, msg, ha="center", va="center",
            fontsize=13, color=PALETTE["text"], transform=ax.transAxes)
    ax.axis("off")
    fig.savefig(os.path.join(out_dir, name), dpi=100,
                bbox_inches="tight", facecolor=PALETTE["bg"])
    plt.close(fig)
