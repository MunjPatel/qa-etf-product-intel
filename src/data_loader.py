"""
Data Loader
-----------
Fetches price history and volume from yfinance with local pickle cache.
Also attempts to retrieve AUM (totalAssets) from yfinance Ticker.info.

Usage
-----
    from src.data_loader import load_prices, load_aum, load_all

Cache location: data/cache/
"""

from __future__ import annotations

import os
import pickle
import time
import warnings
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import yfinance as yf

warnings.filterwarnings("ignore")

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

_HERE       = Path(__file__).resolve().parent.parent   # project root
CACHE_DIR   = _HERE / "data" / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _cache_path(key: str) -> Path:
    return CACHE_DIR / f"{key}.pkl"


def _load_cache(key: str):
    p = _cache_path(key)
    if p.exists():
        with open(p, "rb") as f:
            return pickle.load(f)
    return None


def _save_cache(key: str, obj) -> None:
    with open(_cache_path(key), "wb") as f:
        pickle.dump(obj, f)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def load_prices(
    tickers: list[str],
    period:  str  = "1y",
    force:   bool = False,
) -> pd.DataFrame:
    """
    Download adjusted-close prices for *tickers*.

    Returns
    -------
    pd.DataFrame : columns = tickers, index = Date (DatetimeIndex)
    """
    cache_key = f"prices_{period}_{'_'.join(sorted(tickers))}"
    if not force:
        cached = _load_cache(cache_key)
        if cached is not None:
            return cached

    frames: dict[str, pd.Series] = {}
    for ticker in tickers:
        try:
            df = yf.Ticker(ticker).history(period=period, auto_adjust=True)
            if df.empty:
                continue
            frames[ticker] = df["Close"].rename(ticker)
            time.sleep(0.05)   # be polite to the API
        except Exception:
            pass

    if not frames:
        return pd.DataFrame()

    prices = pd.concat(frames, axis=1)
    prices.index = pd.to_datetime(prices.index).tz_localize(None)
    prices = prices.sort_index().dropna(how="all")
    _save_cache(cache_key, prices)
    return prices


def load_volume(
    tickers: list[str],
    period:  str  = "1y",
    force:   bool = False,
) -> pd.DataFrame:
    """
    Download raw share volume for *tickers*.

    Returns
    -------
    pd.DataFrame : columns = tickers, index = Date
    """
    cache_key = f"volume_{period}_{'_'.join(sorted(tickers))}"
    if not force:
        cached = _load_cache(cache_key)
        if cached is not None:
            return cached

    frames: dict[str, pd.Series] = {}
    for ticker in tickers:
        try:
            df = yf.Ticker(ticker).history(period=period, auto_adjust=True)
            if df.empty or "Volume" not in df.columns:
                continue
            frames[ticker] = df["Volume"].rename(ticker)
            time.sleep(0.05)
        except Exception:
            pass

    if not frames:
        return pd.DataFrame()

    vol = pd.concat(frames, axis=1)
    vol.index = pd.to_datetime(vol.index).tz_localize(None)
    vol = vol.sort_index().dropna(how="all")
    _save_cache(cache_key, vol)
    return vol


def load_aum(
    tickers: list[str],
    force:   bool = False,
) -> dict[str, Optional[float]]:
    """
    Attempt to retrieve AUM (totalAssets $B) from yfinance Ticker.info.

    Returns
    -------
    dict : {ticker: aum_b or None}
    """
    cache_key = f"aum_{'_'.join(sorted(tickers))}"
    if not force:
        cached = _load_cache(cache_key)
        if cached is not None:
            return cached

    result: dict[str, Optional[float]] = {}
    for ticker in tickers:
        try:
            info  = yf.Ticker(ticker).info
            total = info.get("totalAssets", None)
            result[ticker] = round(total / 1e9, 3) if total else None
            time.sleep(0.1)
        except Exception:
            result[ticker] = None

    _save_cache(cache_key, result)
    return result


def dollar_volume(prices: pd.DataFrame, volume: pd.DataFrame) -> pd.DataFrame:
    """
    Compute daily dollar volume = Close × Volume.

    Both DataFrames must share the same index and column names.

    Returns
    -------
    pd.DataFrame : same shape, values in dollars
    """
    common_tickers = prices.columns.intersection(volume.columns)
    common_index   = prices.index.intersection(volume.index)
    p = prices.loc[common_index, common_tickers]
    v = volume.loc[common_index, common_tickers]
    return p * v


def load_all(
    tickers: list[str],
    period:  str  = "1y",
    force:   bool = False,
) -> dict[str, pd.DataFrame]:
    """
    Convenience loader: returns prices, volume, and dollar_volume.

    Returns
    -------
    dict with keys: 'prices', 'volume', 'dollar_volume'
    """
    prices = load_prices(tickers, period=period, force=force)
    volume = load_volume(tickers, period=period, force=force)
    dv     = dollar_volume(prices, volume)
    return {"prices": prices, "volume": volume, "dollar_volume": dv}
