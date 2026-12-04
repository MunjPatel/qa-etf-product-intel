"""
Tests for src/analytics.py

Uses synthetic price/volume DataFrames so no network calls are needed.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.analytics import (
    daily_returns, total_return, annualised_return, annualised_vol,
    sharpe_ratio, max_drawdown, all_metrics, correlation_matrix,
    category_overlap_score, avg_daily_dollar_volume, TRADING_DAYS, RISK_FREE_ANN,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def flat_prices() -> pd.DataFrame:
    """Constant prices — zero return, zero vol."""
    dates = pd.date_range("2025-01-01", periods=252, freq="B")
    return pd.DataFrame({"A": np.full(252, 100.0), "B": np.full(252, 50.0)}, index=dates)


@pytest.fixture
def trending_prices() -> pd.DataFrame:
    """
    Deterministically trending prices:
      A: +20% over the period (steady grind up)
      B: -10% over the period (steady grind down)
    """
    dates = pd.date_range("2025-01-01", periods=252, freq="B")
    a = 100.0 * (1 + 0.20 / 252) ** np.arange(252)
    b = 100.0 * (1 - 0.10 / 252) ** np.arange(252)
    return pd.DataFrame({"A": a, "B": b}, index=dates)


@pytest.fixture
def noisy_prices() -> pd.DataFrame:
    """
    Realistic synthetic prices with known seed for reproducibility.
    Two ETFs with positive drift.
    """
    rng   = np.random.default_rng(42)
    dates = pd.date_range("2025-01-01", periods=252, freq="B")
    ret_a = rng.normal(0.0003, 0.012, 252)
    ret_b = 0.6 * ret_a + rng.normal(0.0002, 0.008, 252)   # correlated with A
    p_a   = 100.0 * np.cumprod(1 + ret_a)
    p_b   = 80.0  * np.cumprod(1 + ret_b)
    return pd.DataFrame({"A": p_a, "B": p_b}, index=dates)


@pytest.fixture
def dollar_vol(noisy_prices) -> pd.DataFrame:
    """Synthetic dollar volume (price × constant volume)."""
    rng = np.random.default_rng(99)
    vol = rng.integers(1_000_000, 5_000_000, (252, 2)).astype(float)
    dv  = noisy_prices.values * vol
    return pd.DataFrame(dv, columns=noisy_prices.columns, index=noisy_prices.index)


# ---------------------------------------------------------------------------
# daily_returns
# ---------------------------------------------------------------------------

class TestDailyReturns:

    def test_shape(self, noisy_prices):
        rets = daily_returns(noisy_prices)
        assert rets.shape == (251, 2)   # one less row

    def test_flat_zero(self, flat_prices):
        rets = daily_returns(flat_prices)
        assert np.allclose(rets.dropna().values, 0.0)

    def test_trending_positive_a_negative_b(self, trending_prices):
        rets = daily_returns(trending_prices)
        assert rets["A"].mean() > 0
        assert rets["B"].mean() < 0


# ---------------------------------------------------------------------------
# total_return
# ---------------------------------------------------------------------------

class TestTotalReturn:

    def test_flat_zero(self, flat_prices):
        tr = total_return(flat_prices)
        assert np.allclose(tr, 0.0)

    def test_trending_a_positive(self, trending_prices):
        tr = total_return(trending_prices)
        assert tr["A"] > 0
        assert tr["B"] < 0

    def test_approx_20_pct(self, trending_prices):
        tr = total_return(trending_prices)
        # A is designed to gain ~20%; allow ±3% tolerance for compounding over 252 steps
        assert abs(tr["A"] - 0.20) < 0.03


# ---------------------------------------------------------------------------
# annualised_vol
# ---------------------------------------------------------------------------

class TestAnnualisedVol:

    def test_flat_zero_vol(self, flat_prices):
        vol = annualised_vol(flat_prices)
        assert np.allclose(vol, 0.0)

    def test_vol_positive(self, noisy_prices):
        vol = annualised_vol(noisy_prices)
        assert (vol > 0).all()

    def test_vol_reasonable_range(self, noisy_prices):
        """Expected annualised vol between 1% and 100%."""
        vol = annualised_vol(noisy_prices)
        assert (vol > 0.01).all()
        assert (vol < 1.0).all()


# ---------------------------------------------------------------------------
# sharpe_ratio
# ---------------------------------------------------------------------------

class TestSharpeRatio:

    def test_shape(self, noisy_prices):
        sh = sharpe_ratio(noisy_prices)
        assert len(sh) == 2

    def test_sharpe_dtype_float(self, noisy_prices):
        sh = sharpe_ratio(noisy_prices)
        assert sh.dtype == float

    def test_flat_sharpe_is_nan_or_zero(self, flat_prices):
        """Zero vol → Sharpe is NaN (division by zero handled)."""
        sh = sharpe_ratio(flat_prices)
        # Either NaN or extreme value is acceptable
        assert pd.isna(sh).all() or np.isinf(sh).any() or np.allclose(sh.fillna(0), 0)


# ---------------------------------------------------------------------------
# max_drawdown
# ---------------------------------------------------------------------------

class TestMaxDrawdown:

    def test_flat_zero_drawdown(self, flat_prices):
        mdd = max_drawdown(flat_prices)
        assert np.allclose(mdd, 0.0)

    def test_always_non_positive(self, noisy_prices):
        mdd = max_drawdown(noisy_prices)
        assert (mdd <= 0).all()

    def test_drawdown_between_neg1_and_0(self, noisy_prices):
        mdd = max_drawdown(noisy_prices)
        assert (mdd >= -1.0).all()
        assert (mdd <= 0.0).all()


# ---------------------------------------------------------------------------
# all_metrics
# ---------------------------------------------------------------------------

class TestAllMetrics:

    def test_columns_present(self, noisy_prices):
        m = all_metrics(noisy_prices)
        expected = {"total_return", "ann_return", "ann_vol", "sharpe", "max_drawdown"}
        assert expected.issubset(set(m.columns))

    def test_index_matches_tickers(self, noisy_prices):
        m = all_metrics(noisy_prices)
        assert set(m.index) == set(noisy_prices.columns)

    def test_no_all_nan_rows(self, noisy_prices):
        m = all_metrics(noisy_prices)
        # Each ticker should have at least some non-NaN values
        for ticker in m.index:
            assert m.loc[ticker].notna().any()


# ---------------------------------------------------------------------------
# correlation_matrix
# ---------------------------------------------------------------------------

class TestCorrelationMatrix:

    def test_shape_square(self, noisy_prices):
        corr = correlation_matrix(noisy_prices)
        n = noisy_prices.shape[1]
        assert corr.shape == (n, n)

    def test_diagonal_ones(self, noisy_prices):
        corr = correlation_matrix(noisy_prices)
        assert np.allclose(np.diag(corr.values), 1.0)

    def test_symmetric(self, noisy_prices):
        corr = correlation_matrix(noisy_prices)
        assert np.allclose(corr.values, corr.values.T)

    def test_values_in_neg1_pos1(self, noisy_prices):
        corr = correlation_matrix(noisy_prices)
        assert (corr.values >= -1.0 - 1e-9).all()
        assert (corr.values <=  1.0 + 1e-9).all()

    def test_correlated_pair(self, noisy_prices):
        """B is constructed to correlate with A, expect r > 0.5."""
        corr = correlation_matrix(noisy_prices)
        assert corr.loc["A", "B"] > 0.5


# ---------------------------------------------------------------------------
# avg_daily_dollar_volume
# ---------------------------------------------------------------------------

class TestADV:

    def test_adv_positive(self, dollar_vol):
        adv = avg_daily_dollar_volume(dollar_vol)
        assert (adv > 0).all()

    def test_adv_in_millions(self, dollar_vol):
        adv = avg_daily_dollar_volume(dollar_vol)
        # With price ~100-200 and volume ~1M-5M, ADV should be ~$100M-$1B
        # After dividing by 1e6 → roughly 100-1000
        assert (adv > 1).all()
        assert (adv < 1_000_000).all()


# ---------------------------------------------------------------------------
# category_overlap_score
# ---------------------------------------------------------------------------

class TestCategoryOverlap:

    def test_nan_for_single_ticker(self, noisy_prices):
        """Single ticker in category → NaN overlap score."""
        import numpy as np
        # Create a prices frame with only one ticker and patch a mock category
        import unittest.mock as mock
        with mock.patch("src.analytics.tickers_by_category", return_value=["A"]):
            score = category_overlap_score(noisy_prices, "FakeCategory")
        assert np.isnan(score)

    def test_overlap_in_range(self, noisy_prices):
        import unittest.mock as mock
        with mock.patch("src.analytics.tickers_by_category", return_value=["A", "B"]):
            score = category_overlap_score(noisy_prices, "FakeCategory")
        assert -1.0 <= score <= 1.0
