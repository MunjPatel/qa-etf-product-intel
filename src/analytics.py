"""
Analytics Engine
----------------
Computes portfolio/ETF metrics:
  - Total & annualised returns
  - Rolling / realised volatility
  - Sharpe ratio (risk-free = 5.25% proxy)
  - Maximum drawdown
  - Pairwise correlation matrices
  - Category-level HHI concentration
  - Liquidity proxy (avg daily dollar volume, $M)
  - Category overlap score (avg intra-category correlation)
"""

from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd

from src.universe import UNIVERSE, tickers_by_category, CATEGORIES

TRADING_DAYS  = 252
RISK_FREE_ANN = 0.0525   # 5.25% annualised (proxy for 2026 short rates)

# ---------------------------------------------------------------------------
# Return metrics
# ---------------------------------------------------------------------------

def daily_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Log-differenced daily returns."""
    return prices.pct_change().dropna(how="all")


def total_return(prices: pd.DataFrame) -> pd.Series:
    """Cumulative total return over the full price history."""
    p = prices.dropna(how="all")
    first = p.apply(lambda s: s.dropna().iloc[0]  if not s.dropna().empty else np.nan)
    last  = p.apply(lambda s: s.dropna().iloc[-1] if not s.dropna().empty else np.nan)
    return (last / first - 1).rename("total_return")


def annualised_return(prices: pd.DataFrame) -> pd.Series:
    """CAGR over the price history window."""
    p     = prices.dropna(how="all")
    days  = p.apply(lambda s: s.dropna().shape[0])
    tr    = total_return(prices)
    years = days / TRADING_DAYS
    return ((1 + tr) ** (1 / years.where(years > 0)) - 1).rename("ann_return")


def annualised_vol(prices: pd.DataFrame) -> pd.Series:
    """Annualised realised volatility from daily returns."""
    rets = daily_returns(prices)
    return (rets.std() * np.sqrt(TRADING_DAYS)).rename("ann_vol")


def sharpe_ratio(prices: pd.DataFrame, rf: float = RISK_FREE_ANN) -> pd.Series:
    """Annualised Sharpe ratio (using CAGR and realised vol)."""
    mu  = annualised_return(prices)
    sig = annualised_vol(prices)
    return ((mu - rf) / sig.where(sig > 0)).rename("sharpe")


def max_drawdown(prices: pd.DataFrame) -> pd.Series:
    """Maximum drawdown (negative fraction) over the history."""
    def _mdd(s: pd.Series) -> float:
        s     = s.dropna()
        if s.empty:
            return np.nan
        peak  = s.expanding().max()
        dd    = (s - peak) / peak
        return dd.min()
    return prices.apply(_mdd).rename("max_drawdown")


def all_metrics(prices: pd.DataFrame) -> pd.DataFrame:
    """
    Compile full metric table per ticker.

    Returns
    -------
    pd.DataFrame : index = ticker, columns = [total_return, ann_return,
                   ann_vol, sharpe, max_drawdown]
    """
    metrics = pd.concat(
        [
            total_return(prices),
            annualised_return(prices),
            annualised_vol(prices),
            sharpe_ratio(prices),
            max_drawdown(prices),
        ],
        axis=1,
    )
    return metrics


# ---------------------------------------------------------------------------
# Correlation & overlap
# ---------------------------------------------------------------------------

def correlation_matrix(prices: pd.DataFrame) -> pd.DataFrame:
    """Pearson correlation of daily returns."""
    return daily_returns(prices).corr()


def category_overlap_score(
    prices: pd.DataFrame,
    category: str,
) -> float:
    """
    Mean pairwise correlation within *category* — higher → more crowded.
    Returns NaN if fewer than 2 category members have price data.
    """
    tickers = [t for t in tickers_by_category(category) if t in prices.columns]
    if len(tickers) < 2:
        return np.nan
    corr = correlation_matrix(prices[tickers])
    n    = len(tickers)
    # upper triangle, excluding diagonal
    upper = corr.values[np.triu_indices(n, k=1)]
    return float(np.nanmean(upper))


# ---------------------------------------------------------------------------
# Liquidity
# ---------------------------------------------------------------------------

def avg_daily_dollar_volume(dollar_volume: pd.DataFrame) -> pd.Series:
    """
    Mean daily dollar volume in $M over the full window.
    """
    return (dollar_volume.mean() / 1e6).rename("adv_m")


def category_liquidity(
    dollar_volume: pd.DataFrame,
    category: str,
) -> float:
    """
    Category-level average daily dollar volume ($M), summed across members.
    """
    tickers = [t for t in tickers_by_category(category) if t in dollar_volume.columns]
    if not tickers:
        return 0.0
    adv = avg_daily_dollar_volume(dollar_volume[tickers])
    return float(adv.sum())


# ---------------------------------------------------------------------------
# Full category summary
# ---------------------------------------------------------------------------

def category_summary(
    prices:        pd.DataFrame,
    dollar_volume: pd.DataFrame,
) -> pd.DataFrame:
    """
    One row per category with:
      category, n_etfs, total_aum_b, blackrock_share, wt_coverage,
      hhi, overlap_score, category_adv_m, avg_sharpe, avg_vol
    """
    from src.universe import (
        tickers_by_category, category_total_aum, issuer_share,
        herfindahl, wt_coverage,
    )

    rows = []
    metrics = all_metrics(prices)
    for cat in CATEGORIES:
        tickers = tickers_by_category(cat)
        present = [t for t in tickers if t in prices.columns]
        br_sh   = issuer_share(cat).get("BlackRock", 0.0)
        row = {
            "category":       cat,
            "n_etfs":         len(tickers),
            "n_with_data":    len(present),
            "total_aum_b":    category_total_aum(cat),
            "blackrock_share": br_sh,
            "wt_coverage":    wt_coverage(cat),
            "hhi":            herfindahl(cat),
            "overlap_score":  category_overlap_score(prices, cat),
            "category_adv_m": category_liquidity(dollar_volume, cat),
            "avg_sharpe":     metrics.loc[present, "sharpe"].mean() if present else np.nan,
            "avg_vol":        metrics.loc[present, "ann_vol"].mean() if present else np.nan,
        }
        rows.append(row)
    return pd.DataFrame(rows).set_index("category")
