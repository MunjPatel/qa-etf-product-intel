"""
run_mvp.py — ETF Product Gap & Competitive Intelligence Pipeline
================================================================
Runs the full pipeline end-to-end:
  1. Download price + volume data via yfinance (cached)
  2. Compute per-ETF metrics (return, vol, Sharpe, drawdown)
  3. Build category summary (HHI, overlap, liquidity)
  4. Score every category for WisdomTree product gaps
  5. Build competitive landscape table
  6. Generate charts → outputs/
  7. Write RESEARCH_MEMO.md

Usage
-----
    python scripts/run_mvp.py           # normal run (uses cache)
    python scripts/run_mvp.py --force   # force re-download
"""

from __future__ import annotations

import argparse
import sys
import warnings
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")           # non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

warnings.filterwarnings("ignore")

# ---------------------------------------------------------------------------
# Path setup — allow running from project root or scripts/
# ---------------------------------------------------------------------------

_SCRIPT_DIR = Path(__file__).resolve().parent
_ROOT       = _SCRIPT_DIR.parent
sys.path.insert(0, str(_ROOT))

from src.universe    import UNIVERSE, CATEGORIES, tickers_by_category, wt_tickers
from src.data_loader import load_all
from src.analytics   import all_metrics, category_summary, correlation_matrix
from src.gap_analysis import (
    score_categories, competitive_landscape,
    top_gap_candidates, gap_narrative,
)
from src.shared import (
    apply_mpl_theme, PALETTE, RECOMMENDATION_COLOURS,
    fmt_aum, fmt_pct, BOLD, RESET, score_colour,
)

OUTPUTS = _ROOT / "outputs"
OUTPUTS.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="ETF Product Intelligence MVP")
    p.add_argument("--force", action="store_true", help="Force re-download data")
    p.add_argument("--period", default="1y", help="yfinance period (default: 1y)")
    p.add_argument("--no-charts", action="store_true", help="Skip chart generation")
    return p.parse_args()


# ---------------------------------------------------------------------------
# Chart helpers
# ---------------------------------------------------------------------------

def plot_category_hhi(cat_sum: pd.DataFrame, out: Path) -> None:
    """Horizontal bar chart: HHI by category, coloured by WisdomTree coverage."""
    apply_mpl_theme()
    fig, ax = plt.subplots(figsize=(9, 6))

    cats  = cat_sum.sort_values("hhi", ascending=True).index
    hhis  = cat_sum.loc[cats, "hhi"]
    wt_cv = cat_sum.loc[cats, "wt_coverage"]

    colours = [PALETTE["accent1"] if w == 0 else PALETTE["accent4"] if w == 1 else PALETTE["text_dim"]
               for w in wt_cv]

    bars = ax.barh(cats, hhis, color=colours, edgecolor=PALETTE["border"], height=0.65)
    ax.axvline(0.25, color=PALETTE["accent3"], linewidth=1.2, linestyle="--", label="HHI = 0.25 (competitive)")
    ax.axvline(0.50, color=PALETTE["accent3"], linewidth=0.8, linestyle=":",  label="HHI = 0.50 (concentrated)")

    # Legend patches
    from matplotlib.patches import Patch
    legend_els = [
        Patch(facecolor=PALETTE["accent1"],  label="WT coverage = 0 (gap)"),
        Patch(facecolor=PALETTE["accent4"],  label="WT coverage = 1 (partial)"),
        Patch(facecolor=PALETTE["text_dim"], label="WT coverage ≥ 2"),
    ]
    ax.legend(handles=legend_els, loc="lower right", fontsize=7)

    ax.set_xlabel("Herfindahl-Hirschman Index (issuer AUM concentration)")
    ax.set_title("Category HHI & WisdomTree Coverage Gap", fontweight="bold")
    ax.set_xlim(0, 1.05)
    fig.tight_layout()
    fig.savefig(out / "hhi_by_category.png")
    plt.close(fig)


def plot_gap_scores(scores: pd.DataFrame, out: Path) -> None:
    """Horizontal bar chart of composite gap scores."""
    apply_mpl_theme()
    fig, ax = plt.subplots(figsize=(9, 6))

    df = scores.sort_values("composite_score", ascending=True)
    colours = [RECOMMENDATION_COLOURS[r] for r in df["recommendation"]]

    ax.barh(df["category"], df["composite_score"], color=colours, edgecolor=PALETTE["border"], height=0.65)
    ax.axvline(65, color=PALETTE["accent1"], linewidth=1.0, linestyle="--", label="LAUNCH threshold (65)")
    ax.axvline(45, color=PALETTE["accent2"], linewidth=1.0, linestyle=":",  label="PARTNER threshold (45)")

    from matplotlib.patches import Patch
    legend_els = [
        Patch(facecolor=RECOMMENDATION_COLOURS["LAUNCH"],  label="LAUNCH"),
        Patch(facecolor=RECOMMENDATION_COLOURS["PARTNER"], label="PARTNER"),
        Patch(facecolor=RECOMMENDATION_COLOURS["PASS"],    label="PASS"),
    ]
    ax.legend(handles=legend_els, loc="lower right", fontsize=8)

    ax.set_xlabel("Composite Gap Score (0–100)")
    ax.set_title("WisdomTree Product Gap Scores by Category", fontweight="bold")
    ax.set_xlim(0, 105)
    fig.tight_layout()
    fig.savefig(out / "gap_scores.png")
    plt.close(fig)


def plot_correlation_heatmap(prices: pd.DataFrame, out: Path) -> None:
    """Clustermap of ETF return correlations."""
    apply_mpl_theme()
    tickers = [t for t in UNIVERSE if t in prices.columns]
    corr    = correlation_matrix(prices[tickers])

    # Mask perfect NaN rows/cols
    valid = corr.index[corr.notna().any(axis=1)]
    corr  = corr.loc[valid, valid]

    if corr.shape[0] < 3:
        return

    fig, ax = plt.subplots(figsize=(14, 12))
    sns.heatmap(
        corr,
        ax=ax,
        cmap="RdYlGn",
        vmin=-0.4,
        vmax=1.0,
        center=0.5,
        annot=False,
        linewidths=0.3,
        linecolor=PALETTE["border"],
        cbar_kws={"shrink": 0.7, "label": "Pearson r"},
    )
    ax.set_title("ETF Return Correlation Matrix", fontweight="bold", pad=10)
    ax.tick_params(axis="x", labelrotation=90, labelsize=6)
    ax.tick_params(axis="y", labelrotation=0,  labelsize=6)
    fig.tight_layout()
    fig.savefig(out / "correlation_heatmap.png", bbox_inches="tight")
    plt.close(fig)


def plot_issuer_aum(out: Path) -> None:
    """Pie chart: AUM share by issuer across universe."""
    apply_mpl_theme()
    issuer_aum: dict[str, float] = {}
    for meta in UNIVERSE.values():
        issuer_aum[meta["issuer"]] = issuer_aum.get(meta["issuer"], 0) + meta["aum_b"]

    issuers = list(issuer_aum.keys())
    aums    = list(issuer_aum.values())
    colours = [PALETTE.get(iss, PALETTE["text_dim"]) for iss in issuers]

    fig, ax = plt.subplots(figsize=(8, 6))
    wedges, texts, autotexts = ax.pie(
        aums,
        labels=None,
        autopct="%1.1f%%",
        colors=colours,
        startangle=140,
        pctdistance=0.82,
        wedgeprops=dict(edgecolor=PALETTE["bg"], linewidth=1.5),
    )
    for at in autotexts:
        at.set_fontsize(7)
        at.set_color(PALETTE["text"])

    ax.legend(issuers, loc="lower right", fontsize=7, framealpha=0.3)
    ax.set_title("AUM Share by Issuer (Universe)", fontweight="bold")
    fig.tight_layout()
    fig.savefig(out / "issuer_aum_share.png")
    plt.close(fig)


def plot_sharpe_vs_adv(landscape: pd.DataFrame, out: Path) -> None:
    """Scatter: Sharpe vs ADV, coloured by issuer, sized by AUM."""
    apply_mpl_theme()
    df = landscape.dropna(subset=["sharpe", "adv_m"])
    if df.empty:
        return

    fig, ax = plt.subplots(figsize=(10, 7))
    for issuer in df["issuer"].unique():
        sub  = df[df["issuer"] == issuer]
        col  = PALETTE.get(issuer, PALETTE["text_dim"])
        size = (sub["aum_b"].clip(lower=1) * 2).clip(upper=600)
        ax.scatter(sub["adv_m"], sub["sharpe"], s=size, color=col,
                   alpha=0.75, edgecolors=PALETTE["border"], linewidths=0.5,
                   label=issuer, zorder=3)
        for _, row in sub.iterrows():
            ax.annotate(row["ticker"], (row["adv_m"], row["sharpe"]),
                        fontsize=5.5, color=PALETTE["text_dim"],
                        xytext=(3, 2), textcoords="offset points")

    ax.axhline(0, color=PALETTE["accent3"], linewidth=0.8, linestyle="--")
    ax.set_xlabel("Avg Daily Dollar Volume ($M)")
    ax.set_ylabel("Sharpe Ratio (Annualised)")
    ax.set_title("Risk-Adjusted Returns vs Liquidity", fontweight="bold")
    ax.set_xscale("log")
    ax.legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(out / "sharpe_vs_adv.png")
    plt.close(fig)


# ---------------------------------------------------------------------------
# RESEARCH_MEMO writer
# ---------------------------------------------------------------------------

def write_research_memo(
    scores:    pd.DataFrame,
    landscape: pd.DataFrame,
    cat_sum:   pd.DataFrame,
    metrics:   pd.DataFrame,
    out_dir:   Path,
) -> Path:
    """Write RESEARCH_MEMO.md to project root."""
    memo_path = _ROOT / "RESEARCH_MEMO.md"
    today     = datetime.now().strftime("%B %d, %Y")

    top_launch  = scores[scores["recommendation"] == "LAUNCH"].head(3)
    top_partner = scores[scores["recommendation"] == "PARTNER"].head(2)
    top_pass    = scores[scores["recommendation"] == "PASS"].head(2)
    # If no LAUNCH candidates, promote top PARTNER to highlight section
    if top_launch.empty and not top_partner.empty:
        top_launch  = top_partner.head(1).copy()
        top_launch["recommendation"] = "PARTNER (Best Available)"
        top_partner = top_partner.iloc[1:].head(2) if len(top_partner) > 1 else pd.DataFrame()

    # Best-performing WisdomTree products
    wt = landscape[landscape["wt_product"]].sort_values("sharpe", ascending=False)

    lines = []
    lines += [
        f"# ETF Product Gap & Competitive Intelligence",
        f"**Analyst:** Munj Patel | **Date:** {today}",
        f"**Context:** BlackRock iShares / WisdomTree Product Strategy",
        "",
        "---",
        "",
        "## Executive Summary",
        "",
        gap_narrative(scores),
        "",
        "---",
        "",
        "## Methodology",
        "",
        "- **Universe:** 50 ETFs across 13 categories (US equity, international, credit, thematic, factor, ESG)",
        "- **Data:** yfinance — 1-year adjusted-close prices + volume (liquidity proxy); static AUM estimates",
        "- **Metrics:** Annualised return, realised volatility, Sharpe ratio (rf = 5.25%), maximum drawdown",
        "- **Gap Scoring:** Weighted composite (market size 25%, liquidity 20%, whitespace 25%, WT advantage 20%, entry ease 10%)",
        "- **Recommendation Thresholds:** LAUNCH ≥ 65 | PARTNER 45–65 | PASS < 45",
        "",
        "---",
        "",
        "## Gap Score Rankings",
        "",
        "| Rank | Category | Score | Recommendation | WT Coverage | AUM ($B) | HHI | Cannib. Risk |",
        "|------|----------|-------|---------------|-------------|----------|-----|--------------|",
    ]
    for i, (_, row) in enumerate(scores.iterrows(), 1):
        lines.append(
            f"| {i} | {row['category']} | **{row['composite_score']:.1f}** | "
            f"{row['recommendation']} | {row['wt_coverage']} | "
            f"${row['total_aum_b']:.0f}B | {row['hhi']:.2f} | "
            f"{row['cannibalization_risk']} |"
        )

    lines += [
        "",
        "---",
        "",
        "## Top Recommendations",
        "",
    ]

    # LAUNCH
    lines.append("### 🚀 LAUNCH Candidates\n")
    for _, row in top_launch.iterrows():
        lines += [
            f"#### {row['category']} (Score: {row['composite_score']:.1f})",
            f"- **Rationale:** WisdomTree currently has {row['wt_coverage']} product(s) in this space. "
            f"Category AUM = ${row['total_aum_b']:.0f}B; BlackRock share = {row['blackrock_share']*100:.0f}%; "
            f"market HHI = {row['hhi']:.2f}.",
            f"- **WisdomTree Advantage Score:** {row['wt_advantage_score']:.0f}/100 — "
            f"{'High structural fit for dividend-weighting' if row['wt_advantage_score'] >= 70 else 'Moderate fit'}.",
            f"- **Whitespace Score:** {row['whitespace_score']:.0f}/100.",
            f"- **Cannibalization Risk:** {row['cannibalization_risk']}.",
            f"- **Action:** Design dividend-weighted or earnings-weighted index; target TER ≤ 0.35%; "
            f"seed with $50M+; target $500M AUM in 24 months.",
            "",
        ]

    # PARTNER
    lines.append("### 🤝 PARTNER Candidates\n")
    for _, row in top_partner.iterrows():
        lines += [
            f"#### {row['category']} (Score: {row['composite_score']:.1f})",
            f"- **Rationale:** High competitive intensity (HHI = {row['hhi']:.2f}). "
            f"WisdomTree lacks scale in this category; a white-label or sub-advisory arrangement "
            f"with a fixed-income specialist reduces execution risk.",
            f"- **Cannibalization Risk:** {row['cannibalization_risk']}.",
            "",
        ]

    # PASS
    lines.append("### 🚫 PASS (Do Not Launch)\n")
    for _, row in top_pass.iterrows():
        lines += [
            f"#### {row['category']} (Score: {row['composite_score']:.1f})",
            f"- **Rationale:** Category dominated by incumbent AUM (BlackRock {row['blackrock_share']*100:.0f}%). "
            f"No structural advantage for WisdomTree methodology; fee compression severe.",
            "",
        ]

    # Competitive landscape table
    lines += [
        "---",
        "",
        "## Competitive Landscape — Selected ETFs",
        "",
        "| Ticker | Name | Category | Issuer | AUM ($B) | Sharpe | ADV ($M) | WT Product |",
        "|--------|------|----------|--------|----------|--------|----------|------------|",
    ]
    for _, row in landscape.sort_values("aum_b", ascending=False).head(30).iterrows():
        sharpe_str = f"{row['sharpe']:.2f}" if not (isinstance(row['sharpe'], float) and np.isnan(row['sharpe'])) else "—"
        adv_str    = f"{row['adv_m']:.0f}"  if not (isinstance(row['adv_m'],  float) and np.isnan(row['adv_m']))  else "—"
        wt_flag    = "✓" if row["wt_product"] else ""
        lines.append(
            f"| {row['ticker']} | {row['name'][:35]} | {row['category']} | "
            f"{row['issuer']} | ${row['aum_b']:.1f} | {sharpe_str} | {adv_str} | {wt_flag} |"
        )

    # WisdomTree-specific performance
    lines += [
        "",
        "---",
        "",
        "## WisdomTree Current Product Performance",
        "",
        "| Ticker | Name | Category | AUM ($B) | Sharpe | ADV ($M) |",
        "|--------|------|----------|----------|--------|----------|",
    ]
    for _, row in wt.iterrows():
        s = f"{row['sharpe']:.2f}" if not (isinstance(row['sharpe'], float) and np.isnan(row['sharpe'])) else "—"
        a = f"{row['adv_m']:.0f}"  if not (isinstance(row['adv_m'],  float) and np.isnan(row['adv_m']))  else "—"
        lines.append(
            f"| {row['ticker']} | {row['name'][:35]} | {row['category']} | "
            f"${row['aum_b']:.1f} | {s} | {a} |"
        )

    lines += [
        "",
        "---",
        "",
        "## Charts Generated",
        "",
        "1. `outputs/hhi_by_category.png` — Category HHI & WisdomTree coverage gap",
        "2. `outputs/gap_scores.png` — Composite gap scores by category",
        "3. `outputs/correlation_heatmap.png` — ETF return correlation matrix",
        "4. `outputs/issuer_aum_share.png` — AUM share by issuer",
        "5. `outputs/sharpe_vs_adv.png` — Sharpe vs average daily volume (bubble chart)",
        "",
        "---",
        "",
        "## Risk Factors",
        "",
        "- **Data quality:** AUM figures are static estimates; live flows may differ",
        "- **Timing:** Index licensing, SEC filing, and seed capital require 12–18 month lead time",
        "- **Regulatory:** SEC exemptive applications for non-transparent active strategies add complexity",
        "- **Market risk:** Rising rates compress equity-income relative performance; monitor duration",
        "- **Fee compression:** Passive ETF TERs approaching zero; active / smart-beta premium under pressure",
        "",
        "---",
        "",
        f"*Generated by `scripts/run_mvp.py` on {today}*",
    ]

    memo_path.write_text("\n".join(lines), encoding="utf-8")
    return memo_path


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    args = parse_args()

    print(f"\n{BOLD}=== ETF Product Intelligence Pipeline ==={RESET}")
    print(f"Period: {args.period} | Force reload: {args.force}\n")

    # 1 ── Load data
    print("⏳  Downloading price & volume data (may take 1-2 min on first run)...")
    all_tickers = list(UNIVERSE.keys())
    data        = load_all(all_tickers, period=args.period, force=args.force)
    prices      = data["prices"]
    dollar_vol  = data["dollar_volume"]
    print(f"    Got prices for {prices.shape[1]} / {len(all_tickers)} tickers "
          f"({prices.shape[0]} trading days)\n")

    # 2 ── Per-ETF metrics
    print("📊  Computing per-ETF metrics...")
    metrics = all_metrics(prices)
    print(f"    Metrics computed for {metrics.shape[0]} tickers\n")

    # 3 ── Category summary
    print("🗂   Building category summary...")
    cat_sum = category_summary(prices, dollar_vol)

    # 4 ── Gap scoring
    print("🔍  Scoring product gaps...")
    scores = score_categories(cat_sum)

    # 5 ── Competitive landscape
    print("🏁  Building competitive landscape...")
    landscape = competitive_landscape(metrics, dollar_vol)

    # 6 ── Charts
    if not args.no_charts:
        print("📈  Generating charts...")
        plot_category_hhi(cat_sum, OUTPUTS)
        plot_gap_scores(scores, OUTPUTS)
        plot_correlation_heatmap(prices, OUTPUTS)
        plot_issuer_aum(OUTPUTS)
        plot_sharpe_vs_adv(landscape, OUTPUTS)
        print(f"    Charts saved to {OUTPUTS}\n")

    # 7 ── Research memo
    print("📝  Writing RESEARCH_MEMO.md...")
    memo_path = write_research_memo(scores, landscape, cat_sum, metrics, OUTPUTS)
    print(f"    Memo: {memo_path}\n")

    # 8 ── Save CSVs
    scores.to_csv(OUTPUTS / "gap_scores.csv",         index=False)
    landscape.to_csv(OUTPUTS / "competitive_landscape.csv", index=False)
    cat_sum.to_csv(OUTPUTS / "category_summary.csv")
    metrics.to_csv(OUTPUTS / "etf_metrics.csv")
    print(f"    CSVs saved to {OUTPUTS}\n")

    # ── Terminal summary ──────────────────────────────────────────────────
    print(f"\n{BOLD}{'─'*60}{RESET}")
    print(f"{BOLD}  GAP SCORE SUMMARY{RESET}")
    print(f"{'─'*60}")
    print(f"  {'Category':<20} {'Score':>7}  {'Rec':<8}  {'WT Coverage':>11}")
    print(f"{'─'*60}")
    for _, row in scores.iterrows():
        col = score_colour(row["composite_score"])
        print(f"  {row['category']:<20} {col}{row['composite_score']:>7.1f}{RESET}  "
              f"{row['recommendation']:<8}  {row['wt_coverage']:>11}")
    print(f"{'─'*60}")

    # Best recommendation: prefer LAUNCH, fall back to PARTNER, then top scorer
    launches = scores[scores["recommendation"] == "LAUNCH"]
    partners = scores[scores["recommendation"] == "PARTNER"]
    if not launches.empty:
        top     = launches.iloc[0]
        action  = "LAUNCH — dividend-weighted product, TER ≤ 0.35%"
    elif not partners.empty:
        top     = partners.iloc[0]
        action  = "PARTNER — white-label or sub-advisory arrangement recommended"
    else:
        top     = scores.iloc[0]
        action  = "PASS / Monitor — revisit when competitive dynamics shift"

    print(f"\n{BOLD}  TOP RECOMMENDATION:{RESET}")
    print(f"  Category : {top['category']}")
    print(f"  Score    : {top['composite_score']:.1f} / 100")
    print(f"  Action   : {action}")
    print(f"  AUM gap  : ${top['total_aum_b']:.0f}B category vs {top['wt_coverage']} WT product(s)")
    print(f"  Cannibal : {top['cannibalization_risk']}")

    # Standard outputs contract used across the suite
    import json
    import shutil

    memo_src = _ROOT / "RESEARCH_MEMO.md"
    if memo_src.exists():
        shutil.copy2(memo_src, OUTPUTS / "RESEARCH_MEMO.md")
    meta = {
        "n_categories": int(len(scores)),
        "n_etfs": int(len(metrics)) if metrics is not None else None,
        "top_category": str(top["category"]),
        "top_score": float(top["composite_score"]),
        "top_recommendation": str(top["recommendation"]),
        "top_action": action,
        "cannibalization_risk": str(top["cannibalization_risk"]),
        "aum_gap_b": float(top["total_aum_b"]),
    }
    (OUTPUTS / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"\n✅  Pipeline complete. See outputs/RESEARCH_MEMO.md and meta.json.\n")


if __name__ == "__main__":
    main()
