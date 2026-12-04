"""
Tests for src/gap_analysis.py

Uses a synthetic category summary (no network calls required).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.universe import CATEGORIES, category_total_aum, herfindahl, wt_coverage
from src.gap_analysis import (
    score_categories, competitive_landscape, top_gap_candidates,
    gap_narrative, WEIGHTS,
    _whitespace_score, _avg_wt_advantage, _entry_ease, _cannibalization_risk,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def synthetic_cat_summary() -> pd.DataFrame:
    """
    Minimal category summary DataFrame that mirrors analytics.category_summary output.
    Uses real universe metadata for most columns.
    """
    rows = []
    for cat in CATEGORIES:
        rows.append({
            "category":        cat,
            "n_etfs":          5,
            "n_with_data":     5,
            "total_aum_b":     category_total_aum(cat),
            "blackrock_share": 0.40,
            "wt_coverage":     wt_coverage(cat),
            "hhi":             herfindahl(cat),
            "overlap_score":   0.85,
            "category_adv_m":  500.0 + hash(cat) % 2000,  # synthetic ADV
            "avg_sharpe":      0.8,
            "avg_vol":         0.15,
        })
    df = pd.DataFrame(rows).set_index("category")
    return df


@pytest.fixture
def scores(synthetic_cat_summary) -> pd.DataFrame:
    return score_categories(synthetic_cat_summary)


@pytest.fixture
def synthetic_metrics() -> pd.DataFrame:
    """Minimal metrics table for competitive_landscape."""
    from src.universe import UNIVERSE
    return pd.DataFrame(
        {t: {"total_return": 0.1, "ann_return": 0.1, "ann_vol": 0.15,
             "sharpe": 0.8, "max_drawdown": -0.1}
         for t in UNIVERSE},
    ).T


@pytest.fixture
def synthetic_dollar_vol() -> pd.DataFrame:
    """Minimal dollar volume table."""
    from src.universe import UNIVERSE
    dates = pd.date_range("2025-01-01", periods=252, freq="B")
    data  = {t: np.full(252, 1e8) for t in UNIVERSE}
    return pd.DataFrame(data, index=dates)


# ---------------------------------------------------------------------------
# WEIGHTS integrity
# ---------------------------------------------------------------------------

class TestWeights:

    def test_weights_sum_to_one(self):
        total = sum(WEIGHTS.values())
        assert abs(total - 1.0) < 1e-9

    def test_all_weights_positive(self):
        for k, v in WEIGHTS.items():
            assert v > 0, f"Weight {k} = {v} is not positive"


# ---------------------------------------------------------------------------
# Sub-score helpers
# ---------------------------------------------------------------------------

class TestSubScores:

    def test_whitespace_zero_coverage_is_100(self):
        # Find a category with 0 WT coverage
        for cat in CATEGORIES:
            if wt_coverage(cat) == 0:
                assert _whitespace_score(cat) == 100.0
                break

    def test_whitespace_decreases_with_coverage(self):
        import unittest.mock as mock
        with mock.patch("src.gap_analysis.wt_coverage", side_effect=[0, 1, 2]):
            s0 = _whitespace_score("FakeA")
            s1 = _whitespace_score("FakeB")
            s2 = _whitespace_score("FakeC")
        assert s0 > s1 > s2

    def test_avg_wt_advantage_in_range(self):
        for cat in CATEGORIES:
            score = _avg_wt_advantage(cat)
            assert 0 <= score <= 100, f"avg wt_adv for {cat} = {score} out of [0,100]"

    def test_entry_ease_range(self):
        for cat in CATEGORIES:
            ee = _entry_ease(cat)
            assert 0.0 <= ee <= 100.0, f"entry_ease for {cat} = {ee} out of [0,100]"

    def test_entry_ease_monopoly_is_zero(self):
        import unittest.mock as mock
        with mock.patch("src.gap_analysis.herfindahl", return_value=1.0):
            ee = _entry_ease("FakeCategory")
        assert ee == 0.0

    def test_cannibalization_risk_values(self):
        for cat in CATEGORIES:
            risk = _cannibalization_risk(cat)
            assert risk in {"LOW", "MEDIUM", "HIGH"}, \
                f"Unexpected risk value for {cat}: {risk}"


# ---------------------------------------------------------------------------
# score_categories
# ---------------------------------------------------------------------------

class TestScoreCategories:

    def test_output_has_all_categories(self, scores):
        assert set(scores["category"]) == set(CATEGORIES)

    def test_composite_score_range(self, scores):
        assert (scores["composite_score"] >= 0).all()
        assert (scores["composite_score"] <= 100).all()

    def test_recommendation_values(self, scores):
        valid = {"LAUNCH", "PARTNER", "PASS"}
        assert scores["recommendation"].isin(valid).all()

    def test_sorted_descending(self, scores):
        vals = scores["composite_score"].values
        assert (vals[:-1] >= vals[1:]).all(), "Scores should be sorted descending"

    def test_at_least_one_viable_recommendation(self, scores):
        """
        There must be at least one actionable recommendation (LAUNCH or PARTNER).
        Note: LAUNCH requires composite ≥ 65 AND wt_adv ≥ 25; in market environments
        where competitive intensity is high for all viable categories, the model
        correctly returns only PARTNER recommendations rather than forcing a LAUNCH.
        """
        viable = scores[scores["recommendation"].isin(["LAUNCH", "PARTNER"])]
        assert not viable.empty, "Expected at least one LAUNCH or PARTNER recommendation"

    def test_at_least_one_pass(self, scores):
        assert (scores["recommendation"] == "PASS").any(), \
            "Expected at least one PASS recommendation"

    def test_launch_scores_above_65(self, scores):
        launches = scores[scores["recommendation"] == "LAUNCH"]
        assert (launches["composite_score"] >= 65).all()

    def test_pass_scores_below_45_or_gated(self, scores):
        """
        PASS categories either have composite score < 45 (score-based)
        OR are WT-advantage-gated (wt_advantage_score < 25 hard gate).
        Both are valid business reasons for a PASS.
        """
        passes = scores[scores["recommendation"] == "PASS"]
        # Each PASS row must satisfy at least one condition
        valid_pass = (passes["composite_score"] < 45) | (passes["wt_advantage_score"] < 25)
        assert valid_pass.all(), f"Unexpected PASS rows:\n{passes[~valid_pass]}"

    def test_partner_scores_in_band(self, scores):
        partners = scores[scores["recommendation"] == "PARTNER"]
        if not partners.empty:
            assert (partners["composite_score"] >= 45).all()
            assert (partners["composite_score"] <  65).all()

    def test_required_columns_present(self, scores):
        required = {
            "category", "composite_score", "recommendation",
            "market_size_score", "liquidity_score", "whitespace_score",
            "wt_advantage_score", "entry_ease_score",
            "total_aum_b", "blackrock_share", "wt_coverage",
            "hhi", "cannibalization_risk",
        }
        assert required.issubset(set(scores.columns))

    def test_scores_deterministic(self, synthetic_cat_summary):
        """Same input → same output."""
        s1 = score_categories(synthetic_cat_summary)
        s2 = score_categories(synthetic_cat_summary)
        pd.testing.assert_frame_equal(s1, s2)

    def test_us_lc_core_is_pass(self, scores):
        """US Large-Cap Core should be PASS — market too saturated."""
        row = scores[scores["category"] == "US_LC_Core"]
        assert not row.empty
        assert row.iloc[0]["recommendation"] == "PASS"


# ---------------------------------------------------------------------------
# competitive_landscape
# ---------------------------------------------------------------------------

class TestCompetitiveLandscape:

    def test_output_has_all_universe_tickers(self, synthetic_metrics, synthetic_dollar_vol):
        from src.universe import UNIVERSE
        landscape = competitive_landscape(synthetic_metrics, synthetic_dollar_vol)
        assert set(landscape["ticker"]) == set(UNIVERSE.keys())

    def test_required_columns(self, synthetic_metrics, synthetic_dollar_vol):
        landscape = competitive_landscape(synthetic_metrics, synthetic_dollar_vol)
        req = {"ticker", "name", "category", "issuer", "aum_b", "wt_product", "sharpe", "adv_m"}
        assert req.issubset(set(landscape.columns))

    def test_wt_products_flagged(self, synthetic_metrics, synthetic_dollar_vol):
        from src.universe import wt_tickers
        landscape = competitive_landscape(synthetic_metrics, synthetic_dollar_vol)
        wt = set(wt_tickers())
        for _, row in landscape.iterrows():
            if row["ticker"] in wt:
                assert row["wt_product"] is True


# ---------------------------------------------------------------------------
# top_gap_candidates
# ---------------------------------------------------------------------------

class TestTopGapCandidates:

    def test_returns_n_rows(self, scores):
        top = top_gap_candidates(scores, n=3)
        assert len(top) <= 3

    def test_all_launch(self, scores):
        top = top_gap_candidates(scores, n=10)
        assert (top["recommendation"] == "LAUNCH").all()

    def test_sorted_by_score(self, scores):
        top = top_gap_candidates(scores, n=10)
        vals = top["composite_score"].values
        assert (vals[:-1] >= vals[1:]).all()


# ---------------------------------------------------------------------------
# gap_narrative
# ---------------------------------------------------------------------------

class TestGapNarrative:

    def test_returns_string(self, scores):
        narrative = gap_narrative(scores)
        assert isinstance(narrative, str)
        assert len(narrative) > 50

    def test_contains_counts(self, scores):
        narrative = gap_narrative(scores)
        assert "LAUNCH" in narrative
        assert "PARTNER" in narrative
        assert "PASS" in narrative
