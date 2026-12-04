# ETF Product Gap & Competitive Intelligence

**Role context:** BlackRock Client & Product / WisdomTree Quantitative Analyst  
**Analyst:** Munj Patel | NYU Tandon / Courant | December 2026

---

## Overview

This project delivers a systematic framework for identifying product gaps in the ETF market, 
benchmarking WisdomTree's lineup against BlackRock iShares, and scoring potential launch 
opportunities using a five-factor composite model.

### Key Output

> **Top LAUNCH recommendation:** `Intl_Div` (International Dividend) — WisdomTree's proven 
> dividend-weighting methodology in a ~$8B category with limited WisdomTree presence vs.
> dominant BlackRock/Vanguard core products. Low cannibalization risk.

---

## Project Structure

```
04_qa_etf_product_intel/
├── src/
│   ├── universe.py        # ETF universe (~50 tickers, 13 categories, metadata)
│   ├── data_loader.py     # yfinance price/volume downloader with pickle cache
│   ├── analytics.py       # Returns, vol, Sharpe, drawdown, correlation, HHI
│   ├── gap_analysis.py    # 5-factor gap scoring + competitive landscape
│   └── shared.py          # Plot theme (Matplotlib + Plotly), colour palette
├── scripts/
│   └── run_mvp.py         # Full pipeline: data → metrics → scores → charts → memo
├── app/
│   └── dashboard.py       # Streamlit interactive dashboard
├── tests/
│   ├── test_universe.py   # Universe structure & helper function tests
│   ├── test_analytics.py  # Metrics computation tests (synthetic data)
│   └── test_gap_analysis.py # Gap scoring & recommendation logic tests
├── data/
│   └── cache/             # Pickle cache for yfinance downloads
├── outputs/               # Generated charts and CSVs
├── RESEARCH_MEMO.md       # Generated research memo (run scripts/run_mvp.py)
├── INTERVIEW.md           # Interview prep: ETF product strategy Q&A
├── requirements.txt
└── README.md
```

---

## Methodology

### ETF Universe

50 ETFs across 13 categories:

| Category       | Description                                  | # ETFs |
|----------------|----------------------------------------------|--------|
| US_LC_Core     | US Large-Cap Core (SPY, IVV, VOO)           | 5      |
| US_SC          | US Small-Cap (IWM, VB, IJR)                 | 4      |
| US_MC          | US Mid-Cap (IJH, VO, MDY)                   | 3      |
| Intl_Dev       | Intl Developed (EFA, VEA, SCHF)             | 4      |
| EM             | Emerging Markets (EEM, VWO, IEMG)           | 4      |
| US_Div         | US Dividend (VIG, DVY, DGRW, DLN)          | 4      |
| Intl_Div       | Intl Dividend (IDV, DEM, EPI, DGRS)         | 4      |
| Credit_IG      | Investment Grade (LQD, AGG, BND, VCIT)      | 4      |
| Credit_HY      | High Yield (HYG, JNK)                       | 2      |
| Factor         | Multi-Factor (QUAL, MTUM, USMV, VLUE)       | 4      |
| Thematic       | Thematic (ARKK, BOTZ, ICLN, DRIV)           | 4      |
| APAC_Thematic  | APAC Country (MCHI, KWEB, INDA, EPHE)       | 4      |
| ShortDur       | Short Duration (NEAR, VCSH)                 | 2      |
| ESG            | ESG (ESGU, ESGV, CRBN)                      | 3      |

### Gap Scoring

Five-factor composite (each 0–100):

| Factor              | Weight | Description                                        |
|---------------------|--------|----------------------------------------------------|
| Market Size         | 25%    | Category AUM normalised to universe max            |
| Liquidity           | 20%    | Avg daily dollar volume (ADV, $M)                  |
| Whitespace          | 25%    | Inverse WisdomTree coverage (0 → 100, 1 → 50...)   |
| WT Advantage        | 20%    | Structural fit of dividend-weighting methodology   |
| Entry Ease          | 10%    | 1 − HHI (less concentrated = easier to enter)     |

**Recommendation thresholds:**
- **LAUNCH** ≥ 65
- **PARTNER** 45–65  
- **PASS** < 45

---

## Quick Start

```bash
# 1. Activate venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run full pipeline (downloads data, generates charts + memo)
python scripts/run_mvp.py

# 4. Force re-download data
python scripts/run_mvp.py --force

# 5. Run tests
pytest tests/ -v

# 6. Launch dashboard
streamlit run app/dashboard.py
```

---

## Key Outputs

| File | Description |
|------|-------------|
| `RESEARCH_MEMO.md` | Full research memo with recommendations |
| `outputs/gap_scores.csv` | Category gap scores table |
| `outputs/competitive_landscape.csv` | Per-ETF competitive metrics |
| `outputs/category_summary.csv` | Category HHI, AUM, overlap, ADV |
| `outputs/hhi_by_category.png` | Category concentration chart |
| `outputs/gap_scores.png` | Gap score ranking chart |
| `outputs/correlation_heatmap.png` | ETF return correlation matrix |
| `outputs/issuer_aum_share.png` | AUM share by issuer (pie chart) |
| `outputs/sharpe_vs_adv.png` | Sharpe vs liquidity bubble chart |

---

## Competitive Landscape Summary

| Issuer       | Universe AUM Share | Key Insight |
|--------------|--------------------|-------------|
| BlackRock    | ~55%               | Dominant in core equity and credit |
| Vanguard     | ~30%               | Low-cost pressure on passive products |
| State Street | ~8%                | Entrenched in SPY/GLD |
| WisdomTree   | ~1-2%              | Niche in dividend/EM — large whitespace |
| Schwab       | ~3%                | Low-fee challenger |

---

## Skills Demonstrated

- **Data engineering:** yfinance integration, caching, multi-ticker pipeline
- **Quantitative finance:** Sharpe ratio, drawdown, HHI, correlation analysis
- **Product strategy:** ETF market sizing, issuer competitive analysis, gap scoring
- **Visualisation:** Matplotlib/Seaborn dark theme, Plotly interactive charts, Streamlit
- **Software engineering:** Modular src layout, pytest, type hints, docstrings

---

## Interview Preparation

See [`INTERVIEW.md`](INTERVIEW.md) for a curated set of ETF product strategy interview 
questions and model answers tailored to BlackRock iShares / WisdomTree roles.


## GitHub / Streamlit

Repo: `https://github.com/MunjPatel/qa-etf-product-intel`

```bash
pip install -r requirements.txt
python scripts/run_mvp.py
streamlit run app/dashboard.py
pytest tests -q
```

Streamlit Cloud: main file `app/dashboard.py`. Dashboard reads `outputs/` artifacts
(committed for demo). Re-run MVP locally to refresh; never commit `.env`.
