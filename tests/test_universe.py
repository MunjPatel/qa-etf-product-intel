"""
Tests for src/universe.py

Validates that the ETF universe is correctly structured, that helper
functions return sensible values, and that category metadata is consistent.
"""

from __future__ import annotations

import pytest

from src.universe import (
    UNIVERSE, CATEGORIES, REQUIRED_FIELDS,
    tickers_by_category, wt_tickers, category_total_aum,
    issuer_share, herfindahl, wt_coverage,
)


# ---------------------------------------------------------------------------
# Universe structure
# ---------------------------------------------------------------------------

class TestUniverseStructure:

    def test_universe_not_empty(self):
        assert len(UNIVERSE) >= 40, "Universe should contain at least 40 ETFs"

    def test_all_required_fields_present(self):
        for ticker, meta in UNIVERSE.items():
            missing = REQUIRED_FIELDS - set(meta.keys())
            assert not missing, f"{ticker} is missing fields: {missing}"

    def test_aum_positive(self):
        for ticker, meta in UNIVERSE.items():
            assert meta["aum_b"] > 0, f"{ticker} has non-positive AUM"

    def test_wt_adv_score_range(self):
        for ticker, meta in UNIVERSE.items():
            score = meta["wt_adv_score"]
            assert 0 <= score <= 100, f"{ticker} wt_adv_score {score} out of [0,100]"

    def test_wt_product_is_bool(self):
        for ticker, meta in UNIVERSE.items():
            assert isinstance(meta["wt_product"], bool), \
                f"{ticker} wt_product is not bool: {type(meta['wt_product'])}"

    def test_categories_cover_equity_and_credit(self):
        cats = set(CATEGORIES)
        assert "US_LC_Core"  in cats, "Missing US Large-Cap Core"
        assert "Credit_IG"   in cats, "Missing Investment Grade Credit"
        assert "EM"          in cats, "Missing Emerging Markets"

    def test_no_duplicate_tickers(self):
        assert len(UNIVERSE) == len(set(UNIVERSE.keys()))

    def test_ticker_uppercase(self):
        for ticker in UNIVERSE:
            assert ticker == ticker.upper(), f"Ticker {ticker} is not uppercase"


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

class TestHelpers:

    def test_tickers_by_category_returns_subset(self):
        for cat in CATEGORIES:
            tickers = tickers_by_category(cat)
            assert len(tickers) > 0, f"Category {cat} has no tickers"
            for t in tickers:
                assert UNIVERSE[t]["category"] == cat

    def test_wt_tickers_all_wt(self):
        for t in wt_tickers():
            assert UNIVERSE[t]["wt_product"] is True

    def test_wt_tickers_non_empty(self):
        wt = wt_tickers()
        assert len(wt) >= 3, "Expected at least 3 WisdomTree products in universe"

    def test_category_total_aum_positive(self):
        for cat in CATEGORIES:
            assert category_total_aum(cat) > 0

    def test_issuer_share_sums_to_one(self):
        for cat in CATEGORIES:
            shares = issuer_share(cat)
            total  = sum(shares.values())
            assert abs(total - 1.0) < 1e-9, \
                f"Issuer shares for {cat} sum to {total}, not 1.0"

    def test_herfindahl_in_range(self):
        for cat in CATEGORIES:
            hhi = herfindahl(cat)
            assert 0 < hhi <= 1.0, f"HHI for {cat} = {hhi} out of (0,1]"

    def test_herfindahl_monopoly_is_one(self):
        """A category with one issuer should have HHI = 1."""
        # Find a category dominated by a single issuer
        for cat in CATEGORIES:
            sh = issuer_share(cat)
            if max(sh.values()) == 1.0:
                assert abs(herfindahl(cat) - 1.0) < 1e-9
                break

    def test_wt_coverage_non_negative(self):
        for cat in CATEGORIES:
            assert wt_coverage(cat) >= 0

    def test_wt_coverage_consistent_with_universe(self):
        for cat in CATEGORIES:
            manual = sum(1 for t in tickers_by_category(cat) if UNIVERSE[t]["wt_product"])
            assert wt_coverage(cat) == manual


# ---------------------------------------------------------------------------
# Specific expected values
# ---------------------------------------------------------------------------

class TestExpectedValues:

    def test_spy_is_state_street(self):
        assert UNIVERSE["SPY"]["issuer"] == "State Street"

    def test_dgrw_is_wt_product(self):
        assert UNIVERSE["DGRW"]["wt_product"] is True

    def test_ivv_is_blackrock(self):
        assert UNIVERSE["IVV"]["issuer"] == "BlackRock"

    def test_us_lc_core_has_large_aum(self):
        assert category_total_aum("US_LC_Core") > 1000  # > $1 trillion

    def test_wt_adv_score_intl_div_high(self):
        """International Dividend should have high WT advantage score."""
        from src.universe import tickers_by_category
        for t in tickers_by_category("Intl_Div"):
            assert UNIVERSE[t]["wt_adv_score"] >= 70, \
                f"{t} in Intl_Div has low wt_adv_score {UNIVERSE[t]['wt_adv_score']}"
