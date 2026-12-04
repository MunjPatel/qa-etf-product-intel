"""
ETF Product Intelligence — Streamlit Dashboard
================================================
Provides an interactive view of:
  - Universe overview
  - Category HHI & WisdomTree gap heatmap
  - Per-ETF metrics table with filters
  - Gap score rankings with recommendation colours
  - Competitive landscape scatter (Sharpe vs ADV)
  - Correlation matrix by selected category

Run:
    streamlit run app/dashboard.py
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

warnings.filterwarnings("ignore")

# ── Path setup ──────────────────────────────────────────────────────────────
_APP_DIR = Path(__file__).resolve().parent
_ROOT    = _APP_DIR.parent
sys.path.insert(0, str(_ROOT))

from src.universe    import UNIVERSE, CATEGORIES, tickers_by_category, wt_tickers
from src.data_loader import load_all
from src.analytics   import all_metrics, category_summary, correlation_matrix
from src.gap_analysis import score_categories, competitive_landscape
from src.shared      import (
    apply_mpl_theme, plotly_theme, PALETTE, RECOMMENDATION_COLOURS,
    fmt_aum, fmt_pct,
)

OUTPUTS  = _ROOT / "outputs"
TEMPLATE = plotly_theme()

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title = "ETF Product Intelligence",
    page_icon  = "📊",
    layout     = "wide",
    initial_sidebar_state = "expanded",
)

# Dark CSS overlay
st.markdown(f"""
<style>
    .reportview-container {{ background: {PALETTE['bg']}; }}
    .main {{ background: {PALETTE['bg']}; }}
    h1, h2, h3 {{ color: {PALETTE['text']}; }}
    .metric-card {{
        background: {PALETTE['surface']};
        border: 1px solid {PALETTE['border']};
        border-radius: 8px;
        padding: 16px;
        text-align: center;
    }}
    .launch  {{ color: {PALETTE['accent1']}; font-weight: bold; }}
    .partner {{ color: {PALETTE['accent2']}; font-weight: bold; }}
    .pass    {{ color: {PALETTE['accent3']}; font-weight: bold; }}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

st.sidebar.title("⚙️ Controls")
period       = st.sidebar.selectbox("Data period", ["1y", "6mo", "2y"], index=0)
force_reload = st.sidebar.button("🔄 Force data reload")
selected_cats = st.sidebar.multiselect("Filter categories", CATEGORIES, default=CATEGORIES)
issuer_filter = st.sidebar.multiselect(
    "Filter issuers",
    sorted({v["issuer"] for v in UNIVERSE.values()}),
    default=[],
)

st.sidebar.markdown("---")
st.sidebar.markdown(
    "**Data source:** Yahoo Finance (yfinance)  \n"
    "**Universe:** 50 ETFs, 13 categories  \n"
    "**Scoring:** 5-factor composite  \n"
    "**Thresholds:** LAUNCH ≥65 | PARTNER 45–65 | PASS <45"
)

# ---------------------------------------------------------------------------
# Data loading (cached)
# ---------------------------------------------------------------------------

@st.cache_data(ttl=3600, show_spinner="Downloading ETF data…")
def get_data(period: str, force: bool):
    tickers = list(UNIVERSE.keys())
    data    = load_all(tickers, period=period, force=force)
    return data["prices"], data["dollar_volume"]


prices, dollar_vol = get_data(period, force_reload)
metrics   = all_metrics(prices)
cat_sum   = category_summary(prices, dollar_vol)
scores    = score_categories(cat_sum)
landscape = competitive_landscape(metrics, dollar_vol)

# Apply filters
mask_cat = landscape["category"].isin(selected_cats)
if issuer_filter:
    mask_cat &= landscape["issuer"].isin(issuer_filter)
landscape_f = landscape[mask_cat]

# ---------------------------------------------------------------------------
# Title
# ---------------------------------------------------------------------------

st.title("📊 ETF Product Gap & Competitive Intelligence")
st.caption("WisdomTree vs BlackRock iShares — Product Strategy Analysis")

# ---------------------------------------------------------------------------
# KPI row
# ---------------------------------------------------------------------------

n_launch  = int((scores["recommendation"] == "LAUNCH").sum())
n_partner = int((scores["recommendation"] == "PARTNER").sum())
n_pass    = int((scores["recommendation"] == "PASS").sum())
top_cat   = scores[scores["recommendation"] == "LAUNCH"].iloc[0]["category"]
top_score = scores[scores["recommendation"] == "LAUNCH"].iloc[0]["composite_score"]

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Universe",    f"{len(UNIVERSE)} ETFs",     f"{len(CATEGORIES)} categories")
k2.metric("LAUNCH Ops",  f"{n_launch}",               "product gaps")
k3.metric("PARTNER Ops", f"{n_partner}",              "collaborative")
k4.metric("Top Gap",     top_cat,                     f"score {top_score:.0f}/100")
k5.metric("WT Products", f"{len(wt_tickers())}",      "in universe")

st.markdown("---")

# ---------------------------------------------------------------------------
# Tab layout
# ---------------------------------------------------------------------------

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🏆 Gap Rankings", "🌐 Competitive Landscape",
    "📉 Category Analysis", "🔗 Correlations", "📋 ETF Metrics",
])

# ── Tab 1: Gap Rankings ───────────────────────────────────────────────────

with tab1:
    st.subheader("WisdomTree Product Gap Scores")

    fig = go.Figure()
    for rec, col in RECOMMENDATION_COLOURS.items():
        sub = scores[scores["recommendation"] == rec].sort_values("composite_score")
        fig.add_trace(go.Bar(
            x=sub["composite_score"],
            y=sub["category"],
            orientation="h",
            name=rec,
            marker_color=col,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Score: %{x:.1f}<br>"
                "AUM: $%{customdata[0]:.0f}B<br>"
                "WT Coverage: %{customdata[1]}<br>"
                "HHI: %{customdata[2]:.2f}<extra></extra>"
            ),
            customdata=sub[["total_aum_b", "wt_coverage", "hhi"]].values,
        ))

    fig.add_vline(x=65, line_dash="dash", line_color=PALETTE["accent1"],
                  annotation_text="LAUNCH (65)", annotation_position="top right")
    fig.add_vline(x=45, line_dash="dot",  line_color=PALETTE["accent2"],
                  annotation_text="PARTNER (45)", annotation_position="top right")
    fig.update_layout(
        template=TEMPLATE,
        barmode="overlay",
        xaxis_title="Composite Gap Score",
        yaxis_title="",
        legend_title="Recommendation",
        height=480,
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Score Breakdown Table")
    display_cols = [
        "category", "composite_score", "recommendation", "market_size_score",
        "liquidity_score", "whitespace_score", "wt_advantage_score",
        "entry_ease_score", "total_aum_b", "blackrock_share",
        "wt_coverage", "cannibalization_risk",
    ]
    score_display = scores[display_cols].copy()
    score_display["blackrock_share"] = score_display["blackrock_share"].map("{:.1%}".format)

    def colour_rec(val):
        c = {"LAUNCH": "#00C4FF", "PARTNER": "#7B61FF", "PASS": "#FF4A6E"}.get(val, "white")
        return f"color: {c}; font-weight: bold"

    styled = (
        score_display.style
        .applymap(colour_rec, subset=["recommendation"])
        .background_gradient(subset=["composite_score"], cmap="RdYlGn", vmin=0, vmax=100)
        .format({"composite_score": "{:.1f}", "total_aum_b": "${:.0f}B"})
    )
    st.dataframe(styled, use_container_width=True, hide_index=True)


# ── Tab 2: Competitive Landscape ─────────────────────────────────────────

with tab2:
    st.subheader("Sharpe Ratio vs Avg Daily Volume — Bubble Chart")
    df_plot = landscape_f.dropna(subset=["sharpe", "adv_m"])

    if not df_plot.empty:
        fig2 = px.scatter(
            df_plot,
            x="adv_m",
            y="sharpe",
            size=df_plot["aum_b"].clip(lower=0.5),
            color="issuer",
            hover_name="ticker",
            hover_data={"name": True, "category": True, "aum_b": ":.1f",
                        "sharpe": ":.2f", "adv_m": ":.0f"},
            text="ticker",
            log_x=True,
            template=TEMPLATE,
            title="Risk-Adjusted Returns vs Liquidity (bubble = AUM)",
            labels={"adv_m": "Avg Daily Volume ($M)", "sharpe": "Sharpe Ratio"},
            color_discrete_map={iss: PALETTE.get(iss, "#aaa") for iss in df_plot["issuer"].unique()},
        )
        fig2.update_traces(textfont_size=7, textposition="top center")
        fig2.add_hline(y=0, line_dash="dash", line_color=PALETTE["accent3"])
        fig2.update_layout(height=550)
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("No data available for selected filters.")

    st.subheader("Competitive Landscape Table")
    lscape_disp = landscape_f[[
        "ticker", "name", "category", "issuer",
        "aum_b", "sharpe", "adv_m", "wt_product",
    ]].copy()
    lscape_disp["aum_b"] = lscape_disp["aum_b"].map("${:.1f}B".format)
    st.dataframe(lscape_disp, use_container_width=True, hide_index=True, height=400)


# ── Tab 3: Category Analysis ─────────────────────────────────────────────

with tab3:
    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("Issuer AUM Share by Category")
        from src.universe import issuer_share
        cat_sel = st.selectbox("Select category", CATEGORIES)
        sh      = issuer_share(cat_sel)
        if sh:
            fig3 = go.Figure(go.Pie(
                labels=list(sh.keys()),
                values=list(sh.values()),
                hole=0.42,
                marker_colors=[PALETTE.get(k, "#aaa") for k in sh.keys()],
            ))
            fig3.update_layout(
                template=TEMPLATE,
                title=f"{cat_sel} — Issuer AUM Share",
                height=350,
            )
            st.plotly_chart(fig3, use_container_width=True)

    with col_b:
        st.subheader("Category HHI (Concentration)")
        hhi_df = cat_sum[["hhi", "wt_coverage"]].reset_index().sort_values("hhi")
        fig4 = px.bar(
            hhi_df, x="hhi", y="category", orientation="h",
            color="wt_coverage",
            color_continuous_scale=["#00C4FF", "#FFB340", "#FF4A6E"],
            template=TEMPLATE,
            title="Herfindahl-Hirschman Index (issuer concentration)",
            labels={"hhi": "HHI", "wt_coverage": "WT Products"},
        )
        fig4.update_layout(height=400)
        st.plotly_chart(fig4, use_container_width=True)

    st.subheader("Category Summary Table")
    cat_disp = cat_sum[[
        "n_etfs", "total_aum_b", "blackrock_share",
        "wt_coverage", "hhi", "overlap_score",
        "category_adv_m", "avg_sharpe", "avg_vol",
    ]].copy()
    cat_disp["total_aum_b"]    = cat_disp["total_aum_b"].map("${:.0f}B".format)
    cat_disp["blackrock_share"]= cat_disp["blackrock_share"].map("{:.1%}".format)
    cat_disp["category_adv_m"] = cat_disp["category_adv_m"].map("${:.0f}M".format)
    st.dataframe(cat_disp, use_container_width=True, height=400)


# ── Tab 4: Correlations ──────────────────────────────────────────────────

with tab4:
    st.subheader("Return Correlation Matrix")
    corr_cat = st.selectbox("Category (or All)", ["All"] + CATEGORIES, key="corr_cat")

    if corr_cat == "All":
        corr_tickers = [t for t in UNIVERSE if t in prices.columns]
    else:
        corr_tickers = [t for t in tickers_by_category(corr_cat) if t in prices.columns]

    if len(corr_tickers) >= 2:
        corr = correlation_matrix(prices[corr_tickers])
        fig5 = go.Figure(go.Heatmap(
            z=corr.values,
            x=corr.columns.tolist(),
            y=corr.index.tolist(),
            colorscale="RdYlGn",
            zmin=-0.4, zmax=1.0,
            text=corr.round(2).values,
            texttemplate="%{text}",
            textfont_size=8,
            colorbar=dict(title="r"),
        ))
        fig5.update_layout(
            template=TEMPLATE,
            title=f"Correlation: {corr_cat}",
            height=max(400, len(corr_tickers) * 22 + 100),
            xaxis=dict(tickfont_size=9),
            yaxis=dict(tickfont_size=9),
        )
        st.plotly_chart(fig5, use_container_width=True)
    else:
        st.info("Not enough tickers with data to compute correlations.")


# ── Tab 5: ETF Metrics ───────────────────────────────────────────────────

with tab5:
    st.subheader("Per-ETF Performance Metrics")
    met_disp = metrics.copy()
    for col in ["total_return", "ann_return", "ann_vol", "max_drawdown"]:
        if col in met_disp.columns:
            met_disp[col] = met_disp[col].map("{:.1%}".format)
    if "sharpe" in met_disp.columns:
        met_disp["sharpe"] = met_disp["sharpe"].map(lambda x: f"{x:.2f}" if not (isinstance(x, float) and np.isnan(x)) else "—")

    # Add meta
    met_disp["issuer"]   = met_disp.index.map(lambda t: UNIVERSE.get(t, {}).get("issuer",   ""))
    met_disp["category"] = met_disp.index.map(lambda t: UNIVERSE.get(t, {}).get("category", ""))
    met_disp["wt"]       = met_disp.index.map(lambda t: "✓" if UNIVERSE.get(t, {}).get("wt_product") else "")

    # Filter
    if selected_cats:
        met_disp = met_disp[met_disp["category"].isin(selected_cats)]
    if issuer_filter:
        met_disp = met_disp[met_disp["issuer"].isin(issuer_filter)]

    st.dataframe(met_disp, use_container_width=True, height=500)

    if OUTPUTS.exists():
        st.markdown("### Download Outputs")
        dl1, dl2 = st.columns(2)
        gs_path  = OUTPUTS / "gap_scores.csv"
        cl_path  = OUTPUTS / "competitive_landscape.csv"
        if gs_path.exists():
            dl1.download_button("⬇️ Gap Scores CSV",     gs_path.read_bytes(),  "gap_scores.csv",  "text/csv")
        if cl_path.exists():
            dl2.download_button("⬇️ Landscape CSV",      cl_path.read_bytes(),  "landscape.csv",   "text/csv")
