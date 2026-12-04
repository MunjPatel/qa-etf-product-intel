"""
ETF Universe Definition
-----------------------
~50 ETFs across 13 categories relevant to BlackRock iShares / WisdomTree
product development and competitive intelligence.

Fields per ETF
--------------
name         : Full product name
category     : Internal category key
issuer       : Issuer / asset manager
aum_b        : AUM estimate in $ billions (as of late-2026 proxy)
wt_product   : True if WisdomTree manages this product
wt_adv_score : WisdomTree structural advantage score [0-100]
               based on dividend-weighting / fundamental-indexing fit
"""

from __future__ import annotations
from typing import Dict, Any

# ---------------------------------------------------------------------------
# Universe
# ---------------------------------------------------------------------------

UNIVERSE: Dict[str, Dict[str, Any]] = {
    # ── US Large-Cap Core ──────────────────────────────────────────────────
    "SPY":  {"name": "SPDR S&P 500 ETF Trust",             "category": "US_LC_Core",    "issuer": "State Street", "aum_b": 530,  "wt_product": False, "wt_adv_score": 10},
    "IVV":  {"name": "iShares Core S&P 500 ETF",           "category": "US_LC_Core",    "issuer": "BlackRock",    "aum_b": 490,  "wt_product": False, "wt_adv_score": 10},
    "VOO":  {"name": "Vanguard S&P 500 ETF",               "category": "US_LC_Core",    "issuer": "Vanguard",     "aum_b": 460,  "wt_product": False, "wt_adv_score": 10},
    "IWB":  {"name": "iShares Russell 1000 ETF",           "category": "US_LC_Core",    "issuer": "BlackRock",    "aum_b":  33,  "wt_product": False, "wt_adv_score": 10},
    "SCHB": {"name": "Schwab US Broad Market ETF",         "category": "US_LC_Core",    "issuer": "Schwab",       "aum_b":  27,  "wt_product": False, "wt_adv_score": 10},

    # ── US Small-Cap ──────────────────────────────────────────────────────
    "IWM":  {"name": "iShares Russell 2000 ETF",           "category": "US_SC",         "issuer": "BlackRock",    "aum_b":  65,  "wt_product": False, "wt_adv_score": 25},
    "VB":   {"name": "Vanguard Small-Cap ETF",             "category": "US_SC",         "issuer": "Vanguard",     "aum_b":  54,  "wt_product": False, "wt_adv_score": 25},
    "SCHA": {"name": "Schwab US Small-Cap ETF",            "category": "US_SC",         "issuer": "Schwab",       "aum_b":  15,  "wt_product": False, "wt_adv_score": 25},
    "IJR":  {"name": "iShares Core S&P Small-Cap ETF",     "category": "US_SC",         "issuer": "BlackRock",    "aum_b":  80,  "wt_product": False, "wt_adv_score": 25},

    # ── US Mid-Cap ────────────────────────────────────────────────────────
    "IJH":  {"name": "iShares Core S&P Mid-Cap ETF",       "category": "US_MC",         "issuer": "BlackRock",    "aum_b":  90,  "wt_product": False, "wt_adv_score": 20},
    "MDY":  {"name": "SPDR S&P MidCap 400 ETF",           "category": "US_MC",         "issuer": "State Street", "aum_b":  20,  "wt_product": False, "wt_adv_score": 20},
    "VO":   {"name": "Vanguard Mid-Cap ETF",               "category": "US_MC",         "issuer": "Vanguard",     "aum_b":  61,  "wt_product": False, "wt_adv_score": 20},

    # ── International Developed ───────────────────────────────────────────
    "EFA":  {"name": "iShares MSCI EAFE ETF",              "category": "Intl_Dev",      "issuer": "BlackRock",    "aum_b":  51,  "wt_product": False, "wt_adv_score": 70},
    "VEA":  {"name": "Vanguard FTSE Dev. Markets ETF",     "category": "Intl_Dev",      "issuer": "Vanguard",     "aum_b": 120,  "wt_product": False, "wt_adv_score": 70},
    "SCHF": {"name": "Schwab International Equity ETF",    "category": "Intl_Dev",      "issuer": "Schwab",       "aum_b":  38,  "wt_product": False, "wt_adv_score": 70},
    "IDEV": {"name": "iShares Core MSCI Intl Dev ETF",     "category": "Intl_Dev",      "issuer": "BlackRock",    "aum_b":  15,  "wt_product": False, "wt_adv_score": 70},

    # ── Emerging Markets ──────────────────────────────────────────────────
    "EEM":  {"name": "iShares MSCI Emerging Markets ETF",  "category": "EM",            "issuer": "BlackRock",    "aum_b":  20,  "wt_product": False, "wt_adv_score": 65},
    "VWO":  {"name": "Vanguard FTSE Emerging Markets ETF", "category": "EM",            "issuer": "Vanguard",     "aum_b":  73,  "wt_product": False, "wt_adv_score": 65},
    "IEMG": {"name": "iShares Core MSCI EM ETF",           "category": "EM",            "issuer": "BlackRock",    "aum_b":  70,  "wt_product": False, "wt_adv_score": 65},
    "SCHE": {"name": "Schwab Emerging Markets Equity ETF", "category": "EM",            "issuer": "Schwab",       "aum_b":  10,  "wt_product": False, "wt_adv_score": 65},

    # ── US Dividend / Income ──────────────────────────────────────────────
    "VIG":  {"name": "Vanguard Dividend Appreciation ETF", "category": "US_Div",        "issuer": "Vanguard",     "aum_b":  80,  "wt_product": False, "wt_adv_score": 90},
    "DVY":  {"name": "iShares Select Dividend ETF",        "category": "US_Div",        "issuer": "BlackRock",    "aum_b":  20,  "wt_product": False, "wt_adv_score": 90},
    "DGRW": {"name": "WisdomTree US Quality Div Growth",   "category": "US_Div",        "issuer": "WisdomTree",   "aum_b":  12,  "wt_product": True,  "wt_adv_score": 90},
    "DLN":  {"name": "WisdomTree US LargeCap Dividend",    "category": "US_Div",        "issuer": "WisdomTree",   "aum_b":   2,  "wt_product": True,  "wt_adv_score": 90},

    # ── International Dividend ────────────────────────────────────────────
    "IDV":  {"name": "iShares Intl Select Dividend ETF",   "category": "Intl_Div",      "issuer": "BlackRock",    "aum_b":   4,  "wt_product": False, "wt_adv_score": 95},
    "DEM":  {"name": "WisdomTree EM High Dividend Fund",   "category": "Intl_Div",      "issuer": "WisdomTree",   "aum_b": 1.5,  "wt_product": True,  "wt_adv_score": 95},
    "EPI":  {"name": "WisdomTree India Earnings Fund",     "category": "Intl_Div",      "issuer": "WisdomTree",   "aum_b":   2,  "wt_product": True,  "wt_adv_score": 95},
    "DGRS": {"name": "WisdomTree US SmCap Quality Div",    "category": "Intl_Div",      "issuer": "WisdomTree",   "aum_b": 0.4,  "wt_product": True,  "wt_adv_score": 95},

    # ── Fixed Income – Investment Grade ───────────────────────────────────
    "LQD":  {"name": "iShares iBoxx $ IG Corporate ETF",  "category": "Credit_IG",     "issuer": "BlackRock",    "aum_b":  36,  "wt_product": False, "wt_adv_score": 15},
    "AGG":  {"name": "iShares Core US Aggregate Bond ETF", "category": "Credit_IG",     "issuer": "BlackRock",    "aum_b": 108,  "wt_product": False, "wt_adv_score": 15},
    "BND":  {"name": "Vanguard Total Bond Market ETF",    "category": "Credit_IG",     "issuer": "Vanguard",     "aum_b": 108,  "wt_product": False, "wt_adv_score": 15},
    "VCIT": {"name": "Vanguard Intermed-Term Corp ETF",   "category": "Credit_IG",     "issuer": "Vanguard",     "aum_b":  42,  "wt_product": False, "wt_adv_score": 15},

    # ── Fixed Income – High Yield ─────────────────────────────────────────
    "HYG":  {"name": "iShares iBoxx $ HY Corporate ETF",  "category": "Credit_HY",     "issuer": "BlackRock",    "aum_b":  15,  "wt_product": False, "wt_adv_score": 30},
    "JNK":  {"name": "SPDR Bloomberg HY Bond ETF",        "category": "Credit_HY",     "issuer": "State Street", "aum_b":   7,  "wt_product": False, "wt_adv_score": 30},

    # ── Multi-Factor ──────────────────────────────────────────────────────
    "QUAL": {"name": "iShares MSCI USA Quality Factor ETF","category": "Factor",        "issuer": "BlackRock",    "aum_b":  36,  "wt_product": False, "wt_adv_score": 55},
    "MTUM": {"name": "iShares MSCI USA Momentum Factor",  "category": "Factor",        "issuer": "BlackRock",    "aum_b":  12,  "wt_product": False, "wt_adv_score": 40},
    "USMV": {"name": "iShares MSCI USA Min Vol Factor",   "category": "Factor",        "issuer": "BlackRock",    "aum_b":  24,  "wt_product": False, "wt_adv_score": 45},
    "VLUE": {"name": "iShares MSCI USA Value Factor ETF", "category": "Factor",        "issuer": "BlackRock",    "aum_b":   7,  "wt_product": False, "wt_adv_score": 50},

    # ── Thematic ──────────────────────────────────────────────────────────
    "ARKK": {"name": "ARK Innovation ETF",                "category": "Thematic",      "issuer": "ARK",          "aum_b":   7,  "wt_product": False, "wt_adv_score": 35},
    "BOTZ": {"name": "Global X Robotics & AI ETF",        "category": "Thematic",      "issuer": "Global X",     "aum_b": 2.5,  "wt_product": False, "wt_adv_score": 35},
    "ICLN": {"name": "iShares Global Clean Energy ETF",   "category": "Thematic",      "issuer": "BlackRock",    "aum_b":   3,  "wt_product": False, "wt_adv_score": 40},
    "DRIV": {"name": "Global X Autonomous & EV ETF",      "category": "Thematic",      "issuer": "Global X",     "aum_b":   1,  "wt_product": False, "wt_adv_score": 35},

    # ── APAC / EM Country Thematic ────────────────────────────────────────
    "MCHI": {"name": "iShares MSCI China ETF",            "category": "APAC_Thematic", "issuer": "BlackRock",    "aum_b":   7,  "wt_product": False, "wt_adv_score": 70},
    "KWEB": {"name": "KraneShares CSI China Internet ETF","category": "APAC_Thematic", "issuer": "KraneShares",  "aum_b":   4,  "wt_product": False, "wt_adv_score": 65},
    "INDA": {"name": "iShares MSCI India ETF",            "category": "APAC_Thematic", "issuer": "BlackRock",    "aum_b":   7,  "wt_product": False, "wt_adv_score": 75},
    "EPHE": {"name": "iShares MSCI Philippines ETF",      "category": "APAC_Thematic", "issuer": "BlackRock",    "aum_b": 0.2,  "wt_product": False, "wt_adv_score": 72},

    # ── Short Duration / Cash Management ──────────────────────────────────
    "NEAR": {"name": "iShares Short Maturity Bond ETF",   "category": "ShortDur",      "issuer": "BlackRock",    "aum_b":   4,  "wt_product": False, "wt_adv_score": 10},
    "VCSH": {"name": "Vanguard Short-Term Corp Bond ETF", "category": "ShortDur",      "issuer": "Vanguard",     "aum_b":  40,  "wt_product": False, "wt_adv_score": 10},

    # ── ESG ───────────────────────────────────────────────────────────────
    "ESGU": {"name": "iShares MSCI USA ESG Optimized ETF","category": "ESG",           "issuer": "BlackRock",    "aum_b":  11,  "wt_product": False, "wt_adv_score": 55},
    "ESGV": {"name": "Vanguard ESG US Stock ETF",         "category": "ESG",           "issuer": "Vanguard",     "aum_b":   8,  "wt_product": False, "wt_adv_score": 55},
    "CRBN": {"name": "iShares MSCI ACWI Low Carbon ETF",  "category": "ESG",           "issuer": "BlackRock",    "aum_b":   1,  "wt_product": False, "wt_adv_score": 55},
}

# ---------------------------------------------------------------------------
# Derived helpers
# ---------------------------------------------------------------------------

CATEGORIES = sorted({v["category"] for v in UNIVERSE.values()})
ISSUERS    = sorted({v["issuer"]   for v in UNIVERSE.values()})

REQUIRED_FIELDS = {"name", "category", "issuer", "aum_b", "wt_product", "wt_adv_score"}


def tickers_by_category(category: str) -> list[str]:
    """Return tickers belonging to *category*."""
    return [t for t, m in UNIVERSE.items() if m["category"] == category]


def wt_tickers() -> list[str]:
    """Return all WisdomTree tickers in the universe."""
    return [t for t, m in UNIVERSE.items() if m["wt_product"]]


def category_total_aum(category: str) -> float:
    """Sum of static AUM estimates ($ B) for all ETFs in *category*."""
    return sum(m["aum_b"] for m in UNIVERSE.values() if m["category"] == category)


def issuer_share(category: str) -> dict[str, float]:
    """Fraction of category AUM attributed to each issuer."""
    tickers = tickers_by_category(category)
    total   = sum(UNIVERSE[t]["aum_b"] for t in tickers)
    if total == 0:
        return {}
    return {
        issuer: sum(UNIVERSE[t]["aum_b"] for t in tickers if UNIVERSE[t]["issuer"] == issuer) / total
        for issuer in {UNIVERSE[t]["issuer"] for t in tickers}
    }


def herfindahl(category: str) -> float:
    """Herfindahl-Hirschman Index for issuer concentration in *category*."""
    shares = issuer_share(category)
    return sum(s ** 2 for s in shares.values())


def wt_coverage(category: str) -> int:
    """Number of WisdomTree products in *category*."""
    return sum(1 for t in tickers_by_category(category) if UNIVERSE[t]["wt_product"])
