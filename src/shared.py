"""
Shared utilities — plot theme, colour palette, formatting helpers.
Used by both scripts/run_mvp.py and app/dashboard.py.
"""

from __future__ import annotations
import matplotlib.pyplot as plt
import matplotlib as mpl
import plotly.graph_objects as go
import plotly.io as pio

# ---------------------------------------------------------------------------
# Colour palette
# ---------------------------------------------------------------------------

PALETTE = {
    "bg":          "#0F1117",
    "surface":     "#1A1D27",
    "border":      "#2E3144",
    "accent1":     "#00C4FF",   # electric blue  — LAUNCH
    "accent2":     "#7B61FF",   # purple         — PARTNER
    "accent3":     "#FF4A6E",   # crimson         — PASS
    "accent4":     "#FFB340",   # amber           — neutral / highlight
    "text":        "#E8ECF4",
    "text_dim":    "#7E84A3",
    "grid":        "#252838",
    # Issuers
    "BlackRock":   "#00C4FF",
    "Vanguard":    "#7B61FF",
    "State Street":"#FFB340",
    "Schwab":      "#00E5A0",
    "WisdomTree":  "#FF4A6E",
    "ARK":         "#FF8C42",
    "Global X":    "#A8DADC",
    "KraneShares": "#F4B8B8",
}

RECOMMENDATION_COLOURS = {
    "LAUNCH":  PALETTE["accent1"],
    "PARTNER": PALETTE["accent2"],
    "PASS":    PALETTE["accent3"],
}

# ---------------------------------------------------------------------------
# Matplotlib theme
# ---------------------------------------------------------------------------

def apply_mpl_theme() -> None:
    """Apply dark professional Matplotlib rc params globally."""
    mpl.rcParams.update({
        "figure.facecolor":    PALETTE["bg"],
        "axes.facecolor":      PALETTE["surface"],
        "axes.edgecolor":      PALETTE["border"],
        "axes.labelcolor":     PALETTE["text"],
        "axes.titlecolor":     PALETTE["text"],
        "axes.grid":           True,
        "grid.color":          PALETTE["grid"],
        "grid.linewidth":      0.5,
        "xtick.color":         PALETTE["text_dim"],
        "ytick.color":         PALETTE["text_dim"],
        "text.color":          PALETTE["text"],
        "figure.titlesize":    14,
        "axes.titlesize":      11,
        "axes.labelsize":      9,
        "xtick.labelsize":     8,
        "ytick.labelsize":     8,
        "legend.facecolor":    PALETTE["surface"],
        "legend.edgecolor":    PALETTE["border"],
        "legend.labelcolor":   PALETTE["text"],
        "legend.fontsize":     8,
        "lines.linewidth":     1.6,
        "patch.edgecolor":     PALETTE["border"],
        "font.family":         "DejaVu Sans",
        "savefig.facecolor":   PALETTE["bg"],
        "savefig.dpi":         150,
    })

# ---------------------------------------------------------------------------
# Plotly template
# ---------------------------------------------------------------------------

PLOTLY_TEMPLATE = go.layout.Template(
    layout=go.Layout(
        paper_bgcolor = PALETTE["bg"],
        plot_bgcolor  = PALETTE["surface"],
        font          = dict(color=PALETTE["text"], family="Arial"),
        title_font    = dict(size=16, color=PALETTE["text"]),
        colorway      = [
            PALETTE["accent1"], PALETTE["accent4"], PALETTE["accent2"],
            PALETTE["accent3"], "#00E5A0", "#A8DADC", "#F4B8B8"], 
        xaxis = dict(
            gridcolor     = PALETTE["grid"],
            linecolor     = PALETTE["border"],
            tickfont      = dict(color=PALETTE["text_dim"]),
            showgrid      = True,
        ),
        yaxis = dict(
            gridcolor     = PALETTE["grid"],
            linecolor     = PALETTE["border"],
            tickfont      = dict(color=PALETTE["text_dim"]),
            showgrid      = True,
        ),
        legend = dict(
            bgcolor       = PALETTE["surface"],
            bordercolor   = PALETTE["border"],
            font          = dict(color=PALETTE["text"]),
        ),
        margin = dict(l=50, r=30, t=60, b=50),
    )
)

pio.templates["etf_dark"] = PLOTLY_TEMPLATE

def plotly_theme() -> str:
    """Return the registered Plotly template name."""
    return "etf_dark"

# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def fmt_aum(aum_b: float) -> str:
    """Format AUM in billions: e.g. '$530.0B' or '$1.5B'."""
    return f"${aum_b:.1f}B"

def fmt_pct(x: float, decimals: int = 1) -> str:
    """Format as percentage string."""
    return f"{x * 100:.{decimals}f}%"

def score_colour(score: float) -> str:
    """ANSI colour for terminal score display."""
    if score >= 65:
        return "\033[36m"   # cyan
    elif score >= 45:
        return "\033[35m"   # magenta
    else:
        return "\033[31m"   # red

RESET = "\033[0m"
BOLD  = "\033[1m"
