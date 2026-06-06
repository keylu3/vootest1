import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import date, timedelta

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Market Dashboard",
    page_icon="📈",
    layout="wide",
)

st.title("📈 Market Combination Chart")
st.markdown("Price · Volume · Volatility (VIX) — in one view")

# ── Sidebar controls ──────────────────────────────────────────────────────────
st.sidebar.header("⚙️ Settings")

# Date range
default_end   = date.today()
default_start = default_end - timedelta(days=365)

start_date = st.sidebar.date_input("Start date", value=default_start)
end_date   = st.sidebar.date_input("End date",   value=default_end)

if start_date >= end_date:
    st.sidebar.error("Start date must be before end date.")
    st.stop()

# Symbol management
DEFAULTS = ["VOO", "VIX"]          # always-on
OPTIONAL_PRESETS = ["QQQ", "VGT", "SPY", "ARKK", "IWM", "GLD"]

st.sidebar.markdown("---")
st.sidebar.subheader("📌 Additional Symbols")

# Multi-select from presets
extra_presets = st.sidebar.multiselect(
    "Add preset symbols",
    options=OPTIONAL_PRESETS,
    default=[],
)

# Free-form custom ticker
custom_raw = st.sidebar.text_input(
    "Or type a custom symbol (comma-separated)",
    placeholder="e.g. MSFT, TSLA",
)
custom_tickers = [t.strip().upper() for t in custom_raw.split(",") if t.strip()]

# Final symbol list — VOO always first, VIX last
price_symbols = list(dict.fromkeys(["VOO"] + extra_presets + custom_tickers))
all_symbols   = price_symbols + ["^VIX"]          # ^VIX = yfinance ticker for VIX

# Chart style
st.sidebar.markdown("---")
chart_type = st.sidebar.radio("Price chart type", ["Line", "Candlestick (VOO only)"])
show_volume = st.sidebar.checkbox("Show Volume bars", value=True)

# ── Data fetching ─────────────────────────────────────────────────────────────
@st.cache_data(ttl=300)
def fetch(symbols: list[str], start: date, end: date) -> dict[str, pd.DataFrame]:
    result = {}
    for sym in symbols:
        try:
            df = yf.download(sym, start=start, end=end, progress=False, auto_adjust=True)
            if not df.empty:
                result[sym] = df
        except Exception:
            pass
    return result

with st.spinner("Fetching market data …"):
    data = fetch(all_symbols, start_date, end_date)

missing = [s for s in all_symbols if s not in data]
if missing:
    st.warning(f"Could not load data for: {', '.join(missing)}")

# ── Build chart ───────────────────────────────────────────────────────────────
# Subplot layout: price (top, large) | volume (middle) | VIX (bottom)
row_heights = [0.55, 0.20, 0.25] if show_volume else [0.70, 0.30]
rows        = 3 if show_volume else 2
subplot_titles = (
    ["Price", "Volume", "VIX (Volatility Index)"]
    if show_volume
    else ["Price", "VIX (Volatility Index)"]
)

fig = make_subplots(
    rows=rows, cols=1,
    shared_xaxes=True,
    row_heights=row_heights,
    vertical_spacing=0.04,
    subplot_titles=subplot_titles,
)

COLORS = [
    "#2196F3", "#FF9800", "#4CAF50", "#E91E63",
    "#9C27B0", "#00BCD4", "#FF5722", "#8BC34A",
]

vix_row    = rows          # VIX always last row
vol_row    = 2 if show_volume else None
price_row  = 1

# — Price traces —
for i, sym in enumerate(price_symbols):
    df = data.get(sym)
    if df is None:
        continue

    color = COLORS[i % len(COLORS)]

    if chart_type == "Candlestick (VOO only)" and sym == "VOO":
        fig.add_trace(
            go.Candlestick(
                x=df.index,
                open=df["Open"].squeeze(),
                high=df["High"].squeeze(),
                low=df["Low"].squeeze(),
                close=df["Close"].squeeze(),
                name=sym,
                increasing_line_color="#26A69A",
                decreasing_line_color="#EF5350",
            ),
            row=price_row, col=1,
        )
    else:
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df["Close"].squeeze(),
                name=sym,
                mode="lines",
                line=dict(color=color, width=2),
            ),
            row=price_row, col=1,
        )

# — Volume trace (VOO) —
if show_volume:
    voo_df = data.get("VOO")
    if voo_df is not None:
        close  = voo_df["Close"].squeeze()
        volume = voo_df["Volume"].squeeze()
        colors_vol = [
            "#26A69A" if close.iloc[i] >= close.iloc[i - 1] else "#EF5350"
            for i in range(len(close))
        ]
        fig.add_trace(
            go.Bar(
                x=voo_df.index,
                y=volume,
                name="VOO Volume",
                marker_color=colors_vol,
                opacity=0.7,
            ),
            row=vol_row, col=1,
        )

# — VIX trace —
vix_df = data.get("^VIX")
if vix_df is not None:
    vix_close = vix_df["Close"].squeeze()
    fig.add_trace(
        go.Scatter(
            x=vix_df.index,
            y=vix_close,
            name="VIX",
            mode="lines",
            line=dict(color="#FF6B6B", width=2),
            fill="tozeroy",
            fillcolor="rgba(255,107,107,0.15)",
        ),
        row=vix_row, col=1,
    )
    # Fear threshold lines
    for level, label, clr in [(20, "Elevated (20)", "#FFA726"), (30, "High Fear (30)", "#EF5350")]:
        fig.add_hline(
            y=level, line_dash="dash", line_color=clr, line_width=1,
            annotation_text=label, annotation_position="right",
            row=vix_row, col=1,
        )

# ── Layout polish ─────────────────────────────────────────────────────────────
fig.update_layout(
    height=750,
    template="plotly_dark",
    paper_bgcolor="#0E1117",
    plot_bgcolor="#0E1117",
    font=dict(color="#E0E0E0", size=12),
    legend=dict(
        orientation="h",
        yanchor="bottom", y=1.01,
        xanchor="left",   x=0,
        bgcolor="rgba(0,0,0,0.4)",
    ),
    hovermode="x unified",
    margin=dict(l=60, r=40, t=60, b=40),
    xaxis_rangeslider_visible=False,
)

fig.update_yaxes(gridcolor="#1E2A3A", zeroline=False)
fig.update_xaxes(gridcolor="#1E2A3A")

st.plotly_chart(fig, use_container_width=True)

# ── Summary stats table ───────────────────────────────────────────────────────
st.markdown("---")
st.subheader("📊 Summary Statistics")

rows_stats = []
for sym in price_symbols:
    df = data.get(sym)
    if df is None:
        continue
    close = df["Close"].squeeze().dropna()
    if len(close) < 2:
        continue
    ret = (close.iloc[-1] - close.iloc[0]) / close.iloc[0] * 100
    rows_stats.append({
        "Symbol":       sym,
        "Latest Close": f"${close.iloc[-1]:.2f}",
        "Period High":  f"${close.max():.2f}",
        "Period Low":   f"${close.min():.2f}",
        "Period Return":f"{ret:+.1f}%",
    })

if rows_stats:
    stats_df = pd.DataFrame(rows_stats).set_index("Symbol")
    st.dataframe(stats_df, use_container_width=True)