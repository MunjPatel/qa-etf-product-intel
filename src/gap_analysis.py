"""
Gap Analysis & Scoring Engine
------------------------------
Scores each ETF category as a potential WisdomTree product launch opportunity.

Scoring Framework (each sub-score 0–100)
-----------------------------------------
1. market_size_score   (0.25) — Category total AUM normalised to universe max
2. liquidity_score     (0.20) — Avg daily dollar volume normalised to universe max
3. whitespace_score    (0.25) — Inverse of WisdomTree coverage (0 → 100, 1 → 50, 2+ → 0)
4. wt_advantage_score  (0.20) — Pre-defined structural advantage of WisdomTree methodology
5. entry_difficulty    (0.10) — Inverse penalty: HHI < 0.33 is easier to enter

Composite = Σ (weight_i × sub_score_i)

Recommendation Thresholds
--------------------------
>= 65 → LAUNCH
45–65 → PARTNER
<  45 → PASS

Cannibalization Risk
--------------------
Flags categories where WisdomTree already has significant AUM presence and a new
product would pull flows from their own books.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.universe import (
    UNIVERSE, CATEGORIES,
    category_total_aum, herfindahl, wt_coverage, tickers_by_category,
)

# ---------------------------------------------------------------------------
# Weights
# ---------------------------------------------------------------------------

WEIGHTS = {
    "market_size":   0.25,
    "liquidity":     0.20,
    "whitespace":    0.25,
    "wt_advantage":  0.20,
    "entry_ease":    0.10,
}

# ---------------------------------------------------------------------------
# Sub-score helpers
# ---------------------------------------------------------------------------

def _whitespace_score(cat: str) -> float:
    n = wt_coverage(cat)
    if n == 0:
        return 100.0
    elif n == 1:
        return 50.0
    else:
        return max(0.0, 50.0 - (n - 1) * 25.0)


def _avg_wt_advantage(cat: str) -> float:
    """Mean wt_adv_score across all ETFs in *cat*."""
    tickers = tickers_by_category(cat)
    if not tickers:
        return 0.0
    return float(np.mean([UNIVERSE[t]["wt_adv_score"] for t in tickers]))


def _entry_ease(cat: str) -> float:
    """
    Entry ease = 100 × (1 - HHI).
    HHI near 1.0 (monopoly) → hard to enter; near 0 → fragmented market.
    """
    hhi = herfindahl(cat)
    return max(0.0, min(100.0, 100.0 * (1 - hhi)))


def _cannibalization_risk(cat: str) -> str:
    """
    HIGH  : WisdomTree already holds >30 % of category AUM
    MEDIUM: 10-30 %
    LOW   : <10 %
    """
    tickers  = tickers_by_category(cat)
    total    = sum(UNIVERSE[t]["aum_b"] for t in tickers)
    wt_aum   = sum(UNIVERSE[t]["aum_b"] for t in tickers if UNIVERSE[t]["wt_product"])
    if total == 0:
        return "LOW"
    share = wt_aum / total
    if share >= 0.30:
        return "HIGH"
    elif share >= 0.10:
        return "MEDIUM"
    return "LOW"


# ---------------------------------------------------------------------------
# Main scoring
# ---------------------------------------------------------------------------

def score_categories(
    cat_summary: pd.DataFrame,
) -> pd.DataFrame:
    """
    Score every category and return a ranked DataFrame.

    Parameters
    ----------
    cat_summary : output of analytics.category_summary()

    Returns
    -------
    pd.DataFrame with columns:
        category, market_size_score, liquidity_score, whitespace_score,
        wt_advantage_score, entry_ease_score, composite_score, recommendation,
        cannibalization_risk, total_aum_b, blackrock_share, wt_coverage, hhi
    """
    max_aum = max(category_total_aum(c) for c in CATEGORIES)
    max_adv = cat_summary["category_adv_m"].replace(0, np.nan).max()
    if pd.isna(max_adv) or max_adv == 0:
        max_adv = 1.0

    rows = []
    for cat in CATEGORIES:
        aum_b   = category_total_aum(cat)
        ms      = min(100.0, 100.0 * aum_b / max_aum)

        adv_m   = cat_summary.loc[cat, "category_adv_m"] if cat in cat_summary.index else 0.0
        liq     = min(100.0, 100.0 * adv_m / max_adv) if max_adv else 0.0

        ws      = _whitespace_score(cat)
        wta     = _avg_wt_advantage(cat)
        ee      = _entry_ease(cat)

        composite = (
            WEIGHTS["market_size"]  * ms  +
            WEIGHTS["liquidity"]    * liq +
            WEIGHTS["whitespace"]   * ws  +
            WEIGHTS["wt_advantage"] * wta +
            WEIGHTS["entry_ease"]   * ee
        )

        # Hard gate: if WisdomTree has no structural advantage, cap at PASS
        # regardless of market size or whitespace — no edge means no sustainable moat
        if wta < 25:
            rec = "PASS"
        elif composite >= 65:
            rec = "LAUNCH"
        elif composite >= 45:
            rec = "PARTNER"
        else:
            rec = "PASS"

        rows.append({
            "category":            cat,
            "market_size_score":   round(ms,  1),
            "liquidity_score":     round(liq, 1),
            "whitespace_score":    round(ws,  1),
            "wt_advantage_score":  round(wta, 1),
            "entry_ease_score":    round(ee,  1),
            "composite_score":     round(composite, 1),
            "recommendation":      rec,
            "cannibalization_risk": _cannibalization_risk(cat),
            "total_aum_b":         round(aum_b, 1),
            "blackrock_share":     round(cat_summary.loc[cat, "blackrock_share"] if cat in cat_summary.index else 0, 3),
            "wt_coverage":         wt_coverage(cat),
            "hhi":                 round(herfindahl(cat), 3),
            "overlap_score":       round(cat_summary.loc[cat, "overlap_score"] if cat in cat_summary.index else np.nan, 3),
        })

    df = pd.DataFrame(rows).sort_values("composite_score", ascending=False).reset_index(drop=True)
    return df


# ---------------------------------------------------------------------------
# Competitive landscape table
# ---------------------------------------------------------------------------

def competitive_landscape(
    metrics: pd.DataFrame,
    dollar_volume: pd.DataFrame,
) -> pd.DataFrame:
    """
    One row per ETF with issuer, category, AUM, Sharpe, ADV.
    Sorted by composite_score proxy (AUM × Sharpe).
    """
    from src.analytics import avg_daily_dollar_volume

    adv = avg_daily_dollar_volume(dollar_volume)

    rows = []
    for ticker, meta in UNIVERSE.items():
        sharpe_val = metrics.loc[ticker, "sharpe"] if ticker in metrics.index else np.nan
        adv_val    = adv.get(ticker, np.nan)
        rows.append({
            "ticker":       ticker,
            "name":         meta["name"],
            "category":     meta["category"],
            "issuer":       meta["issuer"],
            "aum_b":        meta["aum_b"],
            "wt_product":   meta["wt_product"],
            "sharpe":       round(sharpe_val, 2) if not np.isnan(sharpe_val) else np.nan,
            "adv_m":        round(adv_val, 1)    if not np.isnan(adv_val)    else np.nan,
            "wt_adv_score": meta["wt_adv_score"],
        })

    df = pd.DataFrame(rows)
    df["score_proxy"] = df["aum_b"] * df["sharpe"].fillna(0).clip(lower=0)
    return df.sort_values(["category", "score_proxy"], ascending=[True, False]).drop(columns="score_proxy")


# ---------------------------------------------------------------------------
# Top gap candidates (for memo narrative)
# ---------------------------------------------------------------------------

def top_gap_candidates(scores: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    """Return top *n* LAUNCH candidates sorted by composite score."""
    return scores[scores["recommendation"] == "LAUNCH"].head(n)


def gap_narrative(scores: pd.DataFrame) -> str:
    """
    Generate a concise narrative paragraph for the top gap candidate.
    """
    launches = scores[scores["recommendation"] == "LAUNCH"]
    partners = scores[scores["recommendation"] == "PARTNER"]
    passes   = scores[scores["recommendation"] == "PASS"]

    top = launches.iloc[0] if not launches.empty else None
    lines = []
    lines.append("## Gap Analysis — Key Finding\n")

    if top is not None:
        lines.append(
            f"The highest-priority product gap is **{top['category']}** "
            f"(composite score {top['composite_score']:.1f}/100). "
            f"WisdomTree has {top['wt_coverage']} product(s) in this space "
            f"against a category AUM of ${top['total_aum_b']:.1f}B. "
            f"BlackRock holds {top['blackrock_share']*100:.0f}% category AUM share; "
            f"market HHI = {top['hhi']:.2f} (entry {'difficult' if top['hhi'] > 0.4 else 'feasible'}). "
            f"Cannibalization risk: **{top['cannibalization_risk']}**.\n"
        )

    lines.append(f"- **LAUNCH** opportunities: {len(launches)} categories")
    lines.append(f"- **PARTNER** opportunities: {len(partners)} categories")
    lines.append(f"- **PASS** (avoid): {len(passes)} categories\n")
    return "\n".join(lines)
