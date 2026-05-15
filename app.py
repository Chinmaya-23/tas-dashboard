"""
S1RFF TAS Flow Intelligence Dashboard
Institutional-grade positioning & flow analysis
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import database as db
import analytics as an

# ── Page config ──────────────────────────────────────────────────
st.set_page_config(
    page_title="TAS Flow Intelligence | S1RFF",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Palette ──────────────────────────────────────────────────────
C = dict(
    bg      = "#0A0E1A",
    panel   = "#111827",
    panel2  = "#161f30",
    border  = "#1E2D3D",
    accent  = "#00C8FF",
    green   = "#00FF88",
    red     = "#FF4560",
    orange  = "#FF9F43",
    yellow  = "#FECA57",
    purple  = "#A78BFA",
    muted   = "#64748B",
    text    = "#E2E8F0",
)

# ── Global CSS ───────────────────────────────────────────────────
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;600;700&display=swap');

html, body, [class*="css"] {{
    font-family: 'JetBrains Mono', 'Fira Mono', monospace !important;
    background: {C['bg']} !important;
    color: {C['text']} !important;
}}
.stApp {{ background: {C['bg']} !important; }}
.main .block-container {{ padding: 1.4rem 2rem 2rem; max-width: 100% !important; }}

/* Sidebar */
section[data-testid="stSidebar"] {{
    background: {C['panel']} !important;
    border-right: 1px solid {C['border']};
}}
section[data-testid="stSidebar"] .stMarkdown {{ font-size: 11px; }}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {{
    background: {C['panel2']};
    border-radius: 8px;
    padding: 4px;
    gap: 4px;
    border: 1px solid {C['border']};
}}
.stTabs [data-baseweb="tab"] {{
    background: transparent;
    color: {C['muted']};
    border-radius: 6px;
    padding: 8px 18px;
    font-family: monospace;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: .5px;
}}
.stTabs [aria-selected="true"] {{
    background: {C['accent']} !important;
    color: {C['bg']} !important;
    font-weight: 700 !important;
}}

/* Buttons */
.stButton > button {{
    background: {C['accent']};
    color: {C['bg']};
    border: none;
    border-radius: 6px;
    font-family: monospace;
    font-weight: 700;
    font-size: 12px;
    padding: 9px 20px;
    letter-spacing: .5px;
    width: 100%;
}}
.stButton > button:hover {{ opacity: .82; }}

/* File uploader */
.stFileUploader {{
    border: 1px dashed {C['border']};
    border-radius: 8px;
    background: {C['panel2']};
}}

/* Select / multiselect */
.stSelectbox label, .stMultiSelect label,
.stDateInput label, .stNumberInput label {{
    color: {C['muted']} !important;
    font-size: 10px !important;
    letter-spacing: 1px !important;
    text-transform: uppercase;
}}

/* Dataframe */
div[data-testid="stDataFrame"] > div {{
    border-radius: 8px;
    border: 1px solid {C['border']};
}}

hr {{ border-color: {C['border']} !important; }}
</style>
""", unsafe_allow_html=True)


# ── Helpers ──────────────────────────────────────────────────────

def kpi(label, value, color=None, sub=None):
    c = color or C["accent"]
    sub_html = f'<div style="font-size:10px;color:{C["muted"]};margin-top:3px">{sub}</div>' if sub else ""
    return f"""
<div style="background:{C['panel']};border:1px solid {C['border']};border-radius:8px;
     padding:14px 12px;text-align:center;min-height:80px;display:flex;flex-direction:column;
     justify-content:center;">
  <div style="font-size:10px;color:{C['muted']};letter-spacing:1.2px;
       text-transform:uppercase;margin-bottom:6px">{label}</div>
  <div style="font-size:22px;font-weight:700;color:{c};font-family:monospace;
       line-height:1.1">{value}</div>
  {sub_html}
</div>"""


def section_label(text):
    st.markdown(
        f'<div style="color:{C["accent"]};font-size:11px;font-weight:700;'
        f'letter-spacing:1.2px;text-transform:uppercase;margin:14px 0 8px">{text}</div>',
        unsafe_allow_html=True,
    )


def chart_layout(fig, height=320, legend=True):
    fig.update_layout(
        paper_bgcolor=C["bg"],
        plot_bgcolor=C["panel"],
        font=dict(color=C["text"], family="monospace", size=11),
        margin=dict(l=52, r=16, t=12, b=40),
        height=height,
        showlegend=legend,
        legend=dict(bgcolor="rgba(0,0,0,0)", x=0.01, y=0.99, font=dict(size=10)),
        xaxis=dict(showgrid=False, zeroline=False, color=C["muted"]),
        yaxis=dict(showgrid=True, gridcolor=C["border"], zeroline=False, color=C["muted"]),
    )
    return fig


# ── Charts ───────────────────────────────────────────────────────

def chart_volume_bars(df: pd.DataFrame):
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df["month_name"], y=df["buy_volume"],
        name="Buy", marker_color=C["green"], opacity=.85,
    ))
    fig.add_trace(go.Bar(
        x=df["month_name"], y=df["sell_volume"],
        name="Sell", marker_color=C["red"], opacity=.85,
    ))
    fig.update_layout(barmode="group")
    return chart_layout(fig, 280)


def chart_delta_bars(df: pd.DataFrame):
    colors = [C["green"] if d >= 0 else C["red"] for d in df["net_delta"]]
    fig = go.Figure(go.Bar(
        x=df["month_name"], y=df["net_delta"],
        marker_color=colors, opacity=.85,
    ))
    fig.add_hline(y=0, line_color=C["muted"], line_dash="dash", line_width=1)
    return chart_layout(fig, 280, legend=False)


def chart_price_cum_delta(trades: pd.DataFrame):
    trades = an.add_cumulative_delta(trades)
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                        row_heights=[0.58, 0.42], vertical_spacing=0.04)
    fig.add_trace(go.Scatter(
        x=trades["timestamp_us"], y=trades["trade_price"],
        mode="lines", name="Price",
        line=dict(color=C["accent"], width=1.5),
    ), row=1, col=1)
    # Volume markers sized by trade volume
    buy_t  = trades[trades["trade_type"] ==  1]
    sell_t = trades[trades["trade_type"] == -1]
    fig.add_trace(go.Scatter(
        x=buy_t["timestamp_us"], y=buy_t["trade_price"],
        mode="markers", name="Buy",
        marker=dict(color=C["green"], size=buy_t["trade_volume"].clip(upper=500)
                    .apply(lambda v: max(4, min(18, v / 50 + 3))),
                    opacity=.6, symbol="triangle-up"),
    ), row=1, col=1)
    fig.add_trace(go.Scatter(
        x=sell_t["timestamp_us"], y=sell_t["trade_price"],
        mode="markers", name="Sell",
        marker=dict(color=C["red"], size=sell_t["trade_volume"].clip(upper=500)
                    .apply(lambda v: max(4, min(18, v / 50 + 3))),
                    opacity=.6, symbol="triangle-down"),
    ), row=1, col=1)
    # Cumulative delta
    fig.add_trace(go.Scatter(
        x=trades["timestamp_us"], y=trades["cum_delta"],
        mode="lines", name="Cum Δ",
        line=dict(color=C["orange"], width=1.8),
        fill="tozeroy", fillcolor="rgba(255,159,67,.12)",
    ), row=2, col=1)
    fig.add_hline(y=0, line_color=C["muted"], line_dash="dash",
                  line_width=1, row=2, col=1)
    fig.update_layout(
        paper_bgcolor=C["bg"], plot_bgcolor=C["panel"],
        font=dict(color=C["text"], family="monospace", size=11),
        margin=dict(l=52, r=16, t=12, b=32), height=440,
        legend=dict(bgcolor="rgba(0,0,0,0)", x=0.01, y=0.99, font=dict(size=10)),
        xaxis2=dict(showgrid=False, zeroline=False, color=C["muted"]),
        xaxis=dict(showgrid=False, zeroline=False, color=C["muted"]),
        yaxis=dict(showgrid=True, gridcolor=C["border"], zeroline=False, color=C["muted"]),
        yaxis2=dict(showgrid=True, gridcolor=C["border"], zeroline=True,
                    zerolinecolor=C["muted"], color=C["muted"]),
    )
    return fig


def chart_volume_profile(trades: pd.DataFrame):
    buy_vp  = trades[trades["trade_type"] ==  1].groupby("trade_price")["trade_volume"].sum()
    sell_vp = trades[trades["trade_type"] == -1].groupby("trade_price")["trade_volume"].sum()
    prices  = sorted(set(buy_vp.index) | set(sell_vp.index))
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=prices, x=[-sell_vp.get(p, 0) for p in prices],
        orientation="h", name="Sell",
        marker_color=C["red"], opacity=.75,
    ))
    fig.add_trace(go.Bar(
        y=prices, x=[buy_vp.get(p, 0) for p in prices],
        orientation="h", name="Buy",
        marker_color=C["green"], opacity=.75,
    ))
    fig.update_layout(
        paper_bgcolor=C["bg"], plot_bgcolor=C["panel"],
        font=dict(color=C["text"], family="monospace", size=10),
        barmode="overlay", margin=dict(l=60, r=16, t=12, b=32), height=360,
        showlegend=True,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=10)),
        xaxis=dict(showgrid=True, gridcolor=C["border"], zeroline=True,
                   zerolinecolor=C["muted"], color=C["muted"]),
        yaxis=dict(showgrid=False, type="category", color=C["muted"]),
    )
    return fig


def chart_quadrant(df: pd.DataFrame):
    bmap = {
        "🟢 Long Build":    C["green"],
        "🔴 Short Build":   C["red"],
        "🟡 Short Covering":C["yellow"],
        "🟠 Long Unwinding":C["orange"],
        "⚪ Neutral":       C["muted"],
    }
    fig = go.Figure()
    max_vol = max(df["total_volume"].max(), 1)
    for bias_label, color in bmap.items():
        sub = df[df["bias"] == bias_label]
        if sub.empty:
            continue
        sizes = sub["total_volume"].apply(lambda v: max(12, min(54, v / max_vol * 52 + 10)))
        fig.add_trace(go.Scatter(
            x=sub["price_change"], y=sub["net_delta"],
            mode="markers+text",
            name=bias_label,
            text=sub["month_name"],
            textposition="top center",
            textfont=dict(size=10, color=color),
            marker=dict(size=sizes, color=color, opacity=.82,
                        line=dict(color="white", width=1)),
        ))
    fig.add_hline(y=0, line_color=C["muted"], line_dash="dash", line_width=1)
    fig.add_vline(x=0, line_color=C["muted"], line_dash="dash", line_width=1)
    # Quadrant labels
    mx = abs(df["price_change"]).max() or .001
    my = abs(df["net_delta"]).max() or 1
    for (xs, ys, lbl) in [(1,1,"LONG BUILD"),(-1,-1,"SHORT BUILD"),
                           (1,-1,"SHORT COVERING"),(-1,1,"LONG UNWINDING")]:
        fig.add_annotation(x=xs*mx*.72, y=ys*my*.82, text=lbl,
                            showarrow=False, font=dict(size=8, color=C["muted"]), opacity=.35)
    fig.update_layout(
        paper_bgcolor=C["bg"], plot_bgcolor=C["panel"],
        font=dict(color=C["text"], family="monospace", size=11),
        xaxis_title="Price Change", yaxis_title="Net Delta",
        margin=dict(l=52, r=16, t=12, b=52), height=420,
        legend=dict(bgcolor="rgba(0,0,0,0)", x=0.01, y=0.01, font=dict(size=10)),
        xaxis=dict(showgrid=True, gridcolor=C["border"], zeroline=False, color=C["muted"]),
        yaxis=dict(showgrid=True, gridcolor=C["border"], zeroline=False, color=C["muted"]),
    )
    return fig


def chart_agg_pie(flow: dict):
    neutral = max(0, flow["total_vol"] - flow["agg_buy_vol"] - flow["agg_sell_vol"])
    fig = go.Figure(go.Pie(
        labels=["Aggressive Buy", "Aggressive Sell", "Neutral / Two-sided"],
        values=[flow["agg_buy_vol"], flow["agg_sell_vol"], neutral],
        hole=.56,
        marker_colors=[C["green"], C["red"], C["muted"]],
        textfont=dict(family="monospace", size=11),
        hovertemplate="%{label}: %{value:,} lots (%{percent})<extra></extra>",
    ))
    fig.update_layout(
        paper_bgcolor=C["bg"],
        font=dict(color=C["text"], family="monospace"),
        margin=dict(l=12, r=12, t=12, b=12), height=270,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=10)),
    )
    return fig


def chart_intraday_aggression(trades: pd.DataFrame):
    t = trades.copy()
    t["timestamp_us"] = pd.to_datetime(t["timestamp_us"], errors="coerce")
    t = t.sort_values("timestamp_us")
    t["ab"] = t.apply(lambda r: r["trade_volume"] if r["agg_side"] == "ASK" else 0, axis=1)
    t["as"] = t.apply(lambda r: r["trade_volume"] if r["agg_side"] == "BID" else 0, axis=1)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=t["timestamp_us"], y=t["ab"].cumsum(),
        name="Cum Agg Buy", mode="lines",
        line=dict(color=C["green"], width=1.5),
        fill="tozeroy", fillcolor="rgba(0,255,136,.08)",
    ))
    fig.add_trace(go.Scatter(
        x=t["timestamp_us"], y=t["as"].cumsum(),
        name="Cum Agg Sell", mode="lines",
        line=dict(color=C["red"], width=1.5),
        fill="tozeroy", fillcolor="rgba(255,69,96,.08)",
    ))
    return chart_layout(fig, 270)


def chart_historical_delta(df: pd.DataFrame):
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                        row_heights=[0.5, 0.5], vertical_spacing=0.06)
    for contract in df["contract"].unique():
        cdf = df[df["contract"] == contract].sort_values("trade_date")
        name = db.CONTRACT_MAP.get(contract, contract)
        fig.add_trace(go.Scatter(
            x=cdf["trade_date"], y=cdf["net_delta"],
            mode="lines+markers", name=f"{name}", line=dict(width=1.5),
        ), row=1, col=1)
        fig.add_trace(go.Bar(
            x=cdf["trade_date"], y=cdf["total_volume"],
            name=f"{name} Vol", opacity=.55, showlegend=False,
        ), row=2, col=1)
    fig.add_hline(y=0, line_color=C["muted"], line_dash="dash", line_width=1, row=1, col=1)
    fig.update_layout(
        paper_bgcolor=C["bg"], plot_bgcolor=C["panel"],
        font=dict(color=C["text"], family="monospace", size=11),
        margin=dict(l=52, r=16, t=12, b=36), height=400,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=10)),
        xaxis=dict(showgrid=False, color=C["muted"]),
        xaxis2=dict(showgrid=False, color=C["muted"]),
        yaxis=dict(showgrid=True, gridcolor=C["border"],
                   zeroline=True, zerolinecolor=C["muted"], color=C["muted"]),
        yaxis2=dict(showgrid=True, gridcolor=C["border"], color=C["muted"]),
    )
    return fig


def chart_cum_delta_trend(df: pd.DataFrame):
    fig = go.Figure()
    for contract in df["contract"].unique():
        cdf = df[df["contract"] == contract].sort_values("trade_date")
        name = db.CONTRACT_MAP.get(contract, contract)
        fig.add_trace(go.Scatter(
            x=cdf["trade_date"], y=cdf["cum_net_delta"],
            mode="lines+markers", name=name, line=dict(width=2),
        ))
    fig.add_hline(y=0, line_color=C["muted"], line_dash="dash", line_width=1)
    return chart_layout(fig, 310)


def chart_oi_trend(df: pd.DataFrame):
    fig = go.Figure()
    for contract in df["contract"].unique():
        cdf = df[df["contract"] == contract].sort_values("trade_date")
        name = db.CONTRACT_MAP.get(contract, contract)
        fig.add_trace(go.Scatter(
            x=cdf["trade_date"], y=cdf["oi_close"],
            mode="lines+markers", name=name, line=dict(width=1.5),
        ))
    return chart_layout(fig, 280)


def chart_all_contracts_ohlc_grid(hist: pd.DataFrame):
    """
    Per-contract subplot grid — every contract gets its own panel showing:
      Row A  (tall)  : OHLC candlestick + VWAP line + H-L range ribbon
      Row B  (short) : Buy vol (green) / Sell vol (red) + Net-delta line (orange)

    Contracts are sorted by expiry. Each panel is self-contained so
    different contracts with different date ranges display correctly.
    """
    contracts = (
        hist.drop_duplicates("contract")
        .sort_values("sort_key")["contract"]
        .tolist()
    )
    n = len(contracts)
    if n == 0:
        return go.Figure()

    # 2 rows per contract: tall OHLC + short volume
    row_heights = []
    titles      = []
    for c in contracts:
        row_heights.extend([0.72, 0.28])
        name = db.CONTRACT_MAP.get(c, c)
        titles.extend([f"<b style='color:{C['accent']}'>{name}</b>  ({c})", ""])

    fig = make_subplots(
        rows=n * 2,
        cols=1,
        shared_xaxes=False,          # independent x-axes – each contract has its own dates
        row_heights=row_heights,
        vertical_spacing=0.02,
        subplot_titles=titles,
    )

    # shared axis style helpers
    ax_price  = dict(showgrid=True,  gridcolor=C["border"], zeroline=False,
                     color=C["muted"], showline=False, tickfont=dict(size=9))
    ax_vol    = dict(showgrid=True,  gridcolor=C["border"], zeroline=False,
                     color=C["muted"], showline=False, tickfont=dict(size=9))
    ax_x      = dict(showgrid=False, color=C["muted"],
                     tickfont=dict(size=9), rangeslider=dict(visible=False))

    # track whether we've added the shared legend entries already
    legend_added = set()

    for i, contract in enumerate(contracts):
        ohlc_row = i * 2 + 1
        vol_row  = i * 2 + 2
        name     = db.CONTRACT_MAP.get(contract, contract)

        cdf   = hist[hist["contract"] == contract].sort_values("trade_date").copy()
        dates = cdf["trade_date"].tolist()
        n_days = len(dates)

        delta_colors = [C["green"] if d >= 0 else C["red"] for d in cdf["net_delta"]]

        # ── OHLC candlestick ─────────────────────────────────────
        fig.add_trace(go.Candlestick(
            x=dates,
            open=cdf["open_price"],
            high=cdf["high_price"],
            low=cdf["low_price"],
            close=cdf["close_price"],
            name="OHLC",
            showlegend=("OHLC" not in legend_added),
            increasing=dict(line=dict(color=C["green"],  width=1.5),
                            fillcolor="rgba(0,255,136,.30)"),
            decreasing=dict(line=dict(color=C["red"],    width=1.5),
                            fillcolor="rgba(255,69,96,.30)"),
            hovertemplate=(
                f"<b>{name}</b>  %{{x}}<br>"
                "O %{open:.5f}  H %{high:.5f}<br>"
                "L %{low:.5f}   C %{close:.5f}<extra></extra>"
            ),
        ), row=ohlc_row, col=1)
        legend_added.add("OHLC")

        # ── VWAP overlay ─────────────────────────────────────────
        fig.add_trace(go.Scatter(
            x=dates, y=cdf["vwap"],
            mode="lines+markers",
            name="VWAP",
            showlegend=("VWAP" not in legend_added),
            line=dict(color=C["purple"], width=1.5, dash="dot"),
            marker=dict(size=5, color=C["purple"]),
            hovertemplate=f"<b>{name} VWAP</b>  %{{x}}<br>%{{y:.5f}}<extra></extra>",
        ), row=ohlc_row, col=1)
        legend_added.add("VWAP")

        # ── H-L range ribbon ─────────────────────────────────────
        if n_days > 1:
            fig.add_trace(go.Scatter(
                x=dates + dates[::-1],
                y=cdf["high_price"].tolist() + cdf["low_price"].tolist()[::-1],
                fill="toself",
                fillcolor="rgba(0,200,255,.04)",
                line=dict(color="rgba(0,0,0,0)"),
                name="H-L Range",
                showlegend=("H-L Range" not in legend_added),
                hoverinfo="skip",
            ), row=ohlc_row, col=1)
            legend_added.add("H-L Range")

        # ── Price-change annotations above each candle ────────────
        for d, hi, px_chg in zip(dates, cdf["high_price"], cdf["price_change"]):
            if px_chg != 0:
                clr = C["green"] if px_chg > 0 else C["red"]
                sym = "▲" if px_chg > 0 else "▼"
                fig.add_annotation(
                    x=d, y=hi,
                    text=f"{sym}{abs(px_chg):.5f}",
                    showarrow=False, yanchor="bottom",
                    font=dict(size=8, color=clr),
                    row=ohlc_row, col=1,
                )

        # Bias label below each candle (inside price panel)
        for d, lo, bias in zip(dates, cdf["low_price"], cdf["bias"]):
            emoji = bias.split(" ")[0] if bias else ""
            fig.add_annotation(
                x=d, y=lo,
                text=emoji,
                showarrow=False, yanchor="top",
                font=dict(size=11),
                row=ohlc_row, col=1,
            )

        # ── Buy / Sell volume bars ────────────────────────────────
        fig.add_trace(go.Bar(
            x=dates, y=cdf["buy_volume"],
            name="Buy Vol",
            showlegend=("Buy Vol" not in legend_added),
            marker_color=C["green"], opacity=.70,
            hovertemplate=f"<b>{name}</b>  %{{x}}<br>Buy: %{{y:,}}<extra></extra>",
        ), row=vol_row, col=1)
        legend_added.add("Buy Vol")

        fig.add_trace(go.Bar(
            x=dates, y=cdf["sell_volume"],
            name="Sell Vol",
            showlegend=("Sell Vol" not in legend_added),
            marker_color=C["red"], opacity=.70,
            hovertemplate=f"<b>{name}</b>  %{{x}}<br>Sell: %{{y:,}}<extra></extra>",
        ), row=vol_row, col=1)
        legend_added.add("Sell Vol")

        # Net delta as a line on volume subplot (secondary signal)
        fig.add_trace(go.Scatter(
            x=dates, y=cdf["net_delta"],
            mode="lines+markers",
            name="Net Δ",
            showlegend=("Net Δ" not in legend_added),
            line=dict(color=C["orange"], width=1.5),
            marker=dict(size=5, color=delta_colors),
            yaxis=f"y{vol_row * 2}",   # will use secondary y — handled below
            hovertemplate=f"<b>{name} Net Δ</b>  %{{x}}<br>%{{y:+,}}<extra></extra>",
        ), row=vol_row, col=1)
        legend_added.add("Net Δ")

        # Apply axis styles for this contract's subplot rows
        xk_ohlc = "" if ohlc_row == 1 else str(ohlc_row)
        xk_vol  = str(vol_row)
        yk_ohlc = "" if ohlc_row == 1 else str(ohlc_row)
        yk_vol  = str(vol_row)

        fig.update_layout(**{
            f"xaxis{xk_ohlc}": {**ax_x, "showticklabels": False},
            f"xaxis{xk_vol}":  {**ax_x, "showticklabels": True},
            f"yaxis{yk_ohlc}": {**ax_price,
                                  "title": dict(text="Price", font=dict(size=8)),
                                  "tickformat": ".5f"},
            f"yaxis{yk_vol}":  {**ax_vol,
                                  "title": dict(text="Volume", font=dict(size=8))},
        })

    total_height = max(420, n * 260)

    fig.update_layout(
        paper_bgcolor=C["bg"],
        plot_bgcolor=C["panel"],
        font=dict(color=C["text"], family="monospace", size=10),
        height=total_height,
        margin=dict(l=72, r=20, t=36, b=28),
        barmode="overlay",
        showlegend=True,
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            orientation="h",
            x=0.0, y=1.015,
            font=dict(size=10),
        ),
    )

    # Style subplot title annotations
    for ann in fig.layout.annotations:
        ann.font.color  = C["accent"]
        ann.font.size   = 11
        ann.font.family = "monospace"
        ann.x           = 0.0
        ann.xanchor     = "left"

    return fig


# ── Price Factor charts ───────────────────────────────────────────

def _hline_category(fig, y_str: str, prices: list, color: str,
                     dash: str, width: float, label: str):
    """
    Draw a horizontal reference line + annotation on a category y-axis.
    Uses add_shape (works with category axes) instead of add_hline
    (which fails because it tries to compute mean of string categories).
    """
    if y_str not in prices:
        return
    idx   = prices.index(y_str)          # integer position in category array
    x_max = 1.0                          # shape uses paper coords for x

    fig.add_shape(
        type="line",
        xref="paper", yref="y",
        x0=0, x1=x_max,
        y0=y_str, y1=y_str,
        line=dict(color=color, width=width, dash=dash),
    )
    fig.add_annotation(
        xref="paper", yref="y",
        x=1.01, y=y_str,
        text=label,
        showarrow=False,
        xanchor="left",
        font=dict(size=9, color=color, family="monospace"),
    )


def chart_market_profile(pf: dict, vwap: float):
    """Full market profile: horizontal buy/sell bars per price with POC/VAH/VAL/VWAP."""
    df     = pf["levels_df"].sort_values("price")
    prices = [str(round(p, 6)) for p in df["price"]]
    x_max  = max(df["total_vol"]) if not df.empty else 1

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=prices, x=df["buy_vol"],
        orientation="h", name="Buy Vol",
        marker_color=C["green"], opacity=.80,
        hovertemplate="Price %{y}<br>Buy: %{x:,}<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        y=prices, x=df["sell_vol"],
        orientation="h", name="Sell Vol",
        marker_color=C["red"], opacity=.80,
        hovertemplate="Price %{y}<br>Sell: %{x:,}<extra></extra>",
    ))

    poc_y  = str(round(pf["poc"],  6))
    vah_y  = str(round(pf["vah"],  6))
    val_y  = str(round(pf["val"],  6))
    vwap_y = str(round(vwap,       6))

    # Use add_shape + add_annotation — safe on category axes
    _hline_category(fig, poc_y,  prices, C["yellow"], "solid", 2.0, " ◆ POC")
    if vah_y != poc_y:
        _hline_category(fig, vah_y, prices, C["accent"], "dot",   1.2, " ▲ VAH")
    if val_y != poc_y and val_y != vah_y:
        _hline_category(fig, val_y, prices, C["orange"], "dot",   1.2, " ▼ VAL")
    _hline_category(fig, vwap_y, prices, C["purple"], "dash",  1.2, " VWAP")

    # Volume % + tag labels at end of each bar
    for _, row in df.iterrows():
        py  = str(round(row["price"], 6))
        clr = C["yellow"] if row["is_poc"] else C["muted"]
        fig.add_annotation(
            xref="x", yref="y",
            x=x_max * 1.02, y=py,
            text=f'{row["vol_pct"]:.1f}%  {row["tag"]}',
            showarrow=False, xanchor="left",
            font=dict(size=9, color=clr, family="monospace"),
        )

    fig.update_layout(
        paper_bgcolor=C["bg"], plot_bgcolor=C["panel"],
        font=dict(color=C["text"], family="monospace", size=11),
        barmode="stack",
        margin=dict(l=70, r=140, t=12, b=32),
        height=max(240, 60 + len(df) * 56),
        showlegend=True,
        legend=dict(bgcolor="rgba(0,0,0,0)", x=0.01, y=0.01, font=dict(size=10)),
        xaxis=dict(showgrid=True, gridcolor=C["border"], zeroline=False,
                   title="Volume (lots)", color=C["muted"],
                   range=[0, x_max * 1.25]),   # leave room for right-side labels
        yaxis=dict(showgrid=False, color=C["muted"], type="category",
                   categoryorder="array", categoryarray=prices),
    )
    return fig


def chart_price_net_delta(df: pd.DataFrame):
    """Horizontal bar: net delta at each price — green=positive, red=negative."""
    df = df.sort_values("price")
    colors = [C["green"] if d >= 0 else C["red"] for d in df["net_delta"]]
    prices = [str(round(p, 6)) for p in df["price"]]
    fig = go.Figure(go.Bar(
        y=prices, x=df["net_delta"],
        orientation="h", marker_color=colors, opacity=.85,
        hovertemplate="Price %{y}<br>Net Δ: %{x:,}<extra></extra>",
    ))
    # Use add_shape instead of add_vline — avoids _mean(Y) error on category y-axis
    fig.add_shape(
        type="line",
        xref="x", yref="paper",
        x0=0, x1=0, y0=0, y1=1,
        line=dict(color=C["muted"], dash="dash", width=1),
    )
    fig.update_layout(
        paper_bgcolor=C["bg"], plot_bgcolor=C["panel"],
        font=dict(color=C["text"], family="monospace", size=11),
        margin=dict(l=70, r=16, t=12, b=32),
        height=max(200, 60 + len(df) * 52),
        xaxis=dict(showgrid=True, gridcolor=C["border"], title="Net Delta", color=C["muted"]),
        yaxis=dict(showgrid=False, color=C["muted"], type="category",
                   categoryorder="array",
                   categoryarray=[str(round(p, 6)) for p in df["price"].sort_values()]),
    )
    return fig


def chart_price_time_heatmap(matrix: pd.DataFrame):
    """Price × time volume heatmap."""
    if matrix.empty:
        return go.Figure()
    z      = matrix.values.tolist()
    y_lbls = [str(round(p, 6)) for p in matrix.index]
    x_lbls = matrix.columns.tolist()

    colorscale = [
        [0.00, C["panel"]],
        [0.01, "#0d2137"],
        [0.30, "#0d4f6e"],
        [0.60, C["accent"]],
        [0.85, C["yellow"]],
        [1.00, C["green"]],
    ]
    fig = go.Figure(go.Heatmap(
        z=z, x=x_lbls, y=y_lbls,
        colorscale=colorscale,
        hovertemplate="Price %{y}  |  %{x}<br>Volume: %{z:,}<extra></extra>",
        showscale=True,
        colorbar=dict(
            title=dict(text="Vol", font=dict(color=C["muted"], size=9)),
            tickfont=dict(color=C["muted"], size=9),
            bgcolor=C["panel"], bordercolor=C["border"],
        ),
        xgap=2, ygap=2,
    ))
    fig.update_layout(
        paper_bgcolor=C["bg"], plot_bgcolor=C["panel"],
        font=dict(color=C["text"], family="monospace", size=11),
        margin=dict(l=80, r=80, t=12, b=48),
        height=max(200, 80 + len(matrix) * 46),
        xaxis=dict(color=C["muted"], showgrid=False, tickangle=-35),
        yaxis=dict(color=C["muted"], showgrid=False, autorange="reversed"),
    )
    return fig


def chart_aggression_by_price(df: pd.DataFrame):
    """Stacked bar: agg buy / agg sell / neutral volume at each price."""
    df = df.sort_values("price")
    prices = [str(round(p, 6)) for p in df["price"]]
    neutral = (df["total_vol"] - df["agg_buy_vol"] - df["agg_sell_vol"]).clip(lower=0)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=prices, x=df["agg_buy_vol"],
        name="Agg Buy", orientation="h",
        marker_color=C["green"], opacity=.85,
    ))
    fig.add_trace(go.Bar(
        y=prices, x=df["agg_sell_vol"],
        name="Agg Sell", orientation="h",
        marker_color=C["red"], opacity=.85,
    ))
    fig.add_trace(go.Bar(
        y=prices, x=neutral,
        name="Neutral", orientation="h",
        marker_color=C["muted"], opacity=.45,
    ))
    fig.update_layout(
        paper_bgcolor=C["bg"], plot_bgcolor=C["panel"],
        font=dict(color=C["text"], family="monospace", size=11),
        barmode="stack",
        margin=dict(l=70, r=16, t=12, b=32),
        height=max(200, 60 + len(df) * 52),
        showlegend=True,
        legend=dict(bgcolor="rgba(0,0,0,0)", x=0.60, y=0.01, font=dict(size=10)),
        xaxis=dict(showgrid=True, gridcolor=C["border"], title="Volume", color=C["muted"]),
        yaxis=dict(showgrid=False, color=C["muted"], type="category",
                   categoryorder="array",
                   categoryarray=[str(round(p, 6)) for p in df["price"].sort_values()]),
    )
    return fig


def chart_historical_price_bars(hpdf: pd.DataFrame):
    """Cross-day bar chart: total volume per price level."""
    # historical_price_persistence() returns the groupby key as 'trade_price'
    if "trade_price" in hpdf.columns and "price" not in hpdf.columns:
        hpdf = hpdf.rename(columns={"trade_price": "price"})
    hpdf = hpdf.sort_values("price")
    prices = [str(round(p, 6)) for p in hpdf["price"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=prices, x=hpdf["buy_vol"],
        name="Buy", orientation="h", marker_color=C["green"], opacity=.80,
    ))
    fig.add_trace(go.Bar(
        y=prices, x=hpdf["sell_vol"],
        name="Sell", orientation="h", marker_color=C["red"], opacity=.80,
    ))
    fig.update_layout(
        paper_bgcolor=C["bg"], plot_bgcolor=C["panel"],
        font=dict(color=C["text"], family="monospace", size=11),
        barmode="stack",
        margin=dict(l=80, r=16, t=12, b=32),
        height=max(220, 60 + len(hpdf) * 50),
        showlegend=True,
        legend=dict(bgcolor="rgba(0,0,0,0)", x=0.60, y=0.01, font=dict(size=10)),
        xaxis=dict(showgrid=True, gridcolor=C["border"], title="Cumulative Volume", color=C["muted"]),
        yaxis=dict(showgrid=False, color=C["muted"], type="category",
                   categoryorder="array",
                   categoryarray=[str(round(p, 6)) for p in hpdf["price"].sort_values()]),
    )
    return fig


def render_activity_cards(df: pd.DataFrame):
    """One card per price level — colour-coded by dominant activity."""
    df_sorted = df.sort_values("price", ascending=False)
    cols = st.columns(min(len(df_sorted), 6))
    for col, (_, row) in zip(cols, df_sorted.iterrows()):
        act   = row["dominant_activity"]
        color = an.ACTIVITY_COLORS.get(act, C["muted"])
        emoji = an.ACTIVITY_LABELS.get(act, "⚪")
        is_poc = row["is_poc"]
        border = C["yellow"] if is_poc else color
        tag = row["tag"]
        with col:
            st.markdown(f"""
<div style="background:{color}11;border:1.5px solid {border}55;border-radius:10px;
     padding:13px 10px;text-align:center;">
  <div style="font-size:11px;font-weight:700;color:{border};
       font-family:monospace;letter-spacing:.5px">{round(row['price'], 6)}</div>
  <div style="font-size:9px;color:{C['muted']};margin:2px 0 6px">{tag}</div>
  <div style="font-size:20px;margin-bottom:4px">{emoji}</div>
  <div style="font-size:9px;font-weight:600;color:{color};letter-spacing:.3px">{act}</div>
  <div style="margin-top:8px;border-top:1px solid {color}33;padding-top:7px;
       font-size:9px;color:{C['muted']};line-height:1.7">
    <b style="color:{C['text']}">{row['vol_pct']:.1f}%</b> of vol<br>
    Δ <b style="color:{C['green'] if row['net_delta']>=0 else C['red']}">{row['net_delta']:+,}</b><br>
    {row['trade_count']} prints · avg {row['avg_size']:.0f}
  </div>
</div>""", unsafe_allow_html=True)


# ── Directional bias helpers ──────────────────────────────────────

BIAS_SCORE = {
    "🟢 Long Build":     2,
    "🟡 Short Covering": 1,
    "⚪ Neutral":        0,
    "🟠 Long Unwinding": -1,
    "🔴 Short Build":    -2,
}

BIAS_COLORSCALE = [
    [0.00, "#FF4560"],   # -2  Short Build
    [0.25, "#FF9F43"],   # -1  Long Unwinding
    [0.50, "#374151"],   #  0  Neutral
    [0.75, "#FECA57"],   # +1  Short Covering
    [1.00, "#00FF88"],   # +2  Long Build
]


def chart_bias_heatmap(hist: pd.DataFrame):
    """Contract × Date matrix coloured by directional bias score (-2 … +2)."""
    hist = hist.copy()
    hist["bias_score"] = hist["bias"].map(BIAS_SCORE).fillna(0)
    hist["date_str"]   = hist["trade_date"].astype(str)

    dates     = sorted(hist["date_str"].unique())
    contracts = hist.sort_values("sort_key")["month_name"].unique().tolist()

    z, text = [], []
    for mn in contracts:
        row_z, row_t = [], []
        for d in dates:
            sub = hist[(hist["month_name"] == mn) & (hist["date_str"] == d)]
            if sub.empty:
                row_z.append(None)
                row_t.append("")
            else:
                score = sub.iloc[0]["bias_score"]
                label = sub.iloc[0]["bias"]
                delta = sub.iloc[0]["net_delta"]
                row_z.append(score)
                row_t.append(f"{label}<br>Δ {delta:+,}")
        z.append(row_z)
        text.append(row_t)

    fig = go.Figure(go.Heatmap(
        z=z, x=dates, y=contracts,
        text=text, hovertemplate="%{y}  |  %{x}<br>%{text}<extra></extra>",
        colorscale=BIAS_COLORSCALE,
        zmin=-2, zmax=2,
        showscale=True,
        colorbar=dict(
            title=dict(text="Bias", font=dict(color=C["muted"], size=10)),
            tickvals=[-2, -1, 0, 1, 2],
            ticktext=["Short Build", "Long Unwind", "Neutral", "Short Cover", "Long Build"],
            tickfont=dict(color=C["muted"], size=9),
            bgcolor=C["panel"], bordercolor=C["border"],
            len=0.85,
        ),
        xgap=3, ygap=3,
    ))
    fig.update_layout(
        paper_bgcolor=C["bg"], plot_bgcolor=C["panel"],
        font=dict(color=C["text"], family="monospace", size=11),
        margin=dict(l=100, r=120, t=12, b=60),
        height=max(200, 80 + len(contracts) * 44),
        xaxis=dict(side="bottom", tickangle=-35, color=C["muted"], showgrid=False),
        yaxis=dict(color=C["muted"], showgrid=False, autorange="reversed"),
    )
    return fig


def chart_bias_score_trend(hist: pd.DataFrame):
    """Line chart: bias score (-2…+2) per contract over time with region fills."""
    hist = hist.copy()
    hist["bias_score"] = hist["bias"].map(BIAS_SCORE).fillna(0)

    fig = go.Figure()

    # Shaded quadrant bands
    fig.add_hrect(y0=1.5,  y1=2.5,  fillcolor="#00FF88", opacity=.05, line_width=0)
    fig.add_hrect(y0=0.5,  y1=1.5,  fillcolor="#FECA57", opacity=.05, line_width=0)
    fig.add_hrect(y0=-0.5, y1=0.5,  fillcolor="#374151", opacity=.08, line_width=0)
    fig.add_hrect(y0=-1.5, y1=-0.5, fillcolor="#FF9F43", opacity=.05, line_width=0)
    fig.add_hrect(y0=-2.5, y1=-1.5, fillcolor="#FF4560", opacity=.05, line_width=0)

    for contract in hist["contract"].unique():
        cdf = hist[hist["contract"] == contract].sort_values("trade_date")
        name = db.CONTRACT_MAP.get(contract, contract)
        fig.add_trace(go.Scatter(
            x=cdf["trade_date"], y=cdf["bias_score"],
            mode="lines+markers+text",
            name=name,
            text=cdf["bias_score"].apply(lambda s: {2:"LB",1:"SC",0:"—",-1:"LU",-2:"SB"}.get(int(s),"?")),
            textposition="top center",
            textfont=dict(size=9),
            line=dict(width=2),
            marker=dict(size=8),
            hovertemplate=(
                f"<b>{name}</b><br>"
                "Date: %{x}<br>"
                "Bias Score: %{y}<br>"
                "<extra></extra>"
            ),
        ))

    fig.add_hline(y=0, line_color=C["muted"], line_dash="dash", line_width=1)
    fig.update_layout(
        paper_bgcolor=C["bg"], plot_bgcolor=C["panel"],
        font=dict(color=C["text"], family="monospace", size=11),
        margin=dict(l=52, r=16, t=12, b=48), height=340,
        yaxis=dict(
            tickvals=[-2, -1, 0, 1, 2],
            ticktext=["Short Build (-2)", "Long Unwind (-1)", "Neutral (0)",
                      "Short Cover (+1)", "Long Build (+2)"],
            showgrid=True, gridcolor=C["border"],
            range=[-2.7, 2.7], color=C["muted"],
        ),
        xaxis=dict(showgrid=False, color=C["muted"]),
        legend=dict(bgcolor="rgba(0,0,0,0)", x=0.01, y=0.01, font=dict(size=10)),
    )
    return fig


def render_bias_status_cards(hist: pd.DataFrame):
    """Render one status card per contract showing current bias + streak."""
    hist = hist.copy()
    hist["bias_score"] = hist["bias"].map(BIAS_SCORE).fillna(0)
    latest = (
        hist.sort_values("trade_date", ascending=False)
        .groupby("contract", as_index=False)
        .first()
        .sort_values("sort_key")
    )

    bias_bg = {
        "🟢 Long Build":     ("rgba(0,255,136,.12)",  "#00FF88"),
        "🔴 Short Build":    ("rgba(255,69,96,.12)",   "#FF4560"),
        "🟡 Short Covering": ("rgba(254,202,87,.12)",  "#FECA57"),
        "🟠 Long Unwinding": ("rgba(255,159,67,.12)",  "#FF9F43"),
        "⚪ Neutral":        ("rgba(100,116,139,.12)", "#64748B"),
    }

    cols = st.columns(len(latest))
    for col, (_, row) in zip(cols, latest.iterrows()):
        bg, fg = bias_bg.get(row["bias"], ("rgba(100,116,139,.12)", "#64748B"))
        streak = int(row["bias_streak_days"])
        delta  = int(row["net_delta"])
        score  = int(row["bias_score"])
        score_str = f"{score:+d}" if score != 0 else "0"
        with col:
            st.markdown(f"""
<div style="background:{bg};border:1px solid {fg}33;border-radius:10px;
     padding:14px 10px;text-align:center;">
  <div style="font-size:13px;font-weight:700;color:{fg};
       font-family:monospace;letter-spacing:.5px">{row['month_name']}</div>
  <div style="font-size:10px;color:{C['muted']};margin:4px 0 2px;
       letter-spacing:.8px">{row['trade_date']}</div>
  <div style="font-size:18px;margin:6px 0 2px">{row['bias'].split(' ',1)[0]}</div>
  <div style="font-size:10px;color:{fg};font-weight:600">
       {' '.join(row['bias'].split(' ')[1:])}</div>
  <div style="margin-top:8px;border-top:1px solid {fg}33;padding-top:8px;
       font-size:10px;color:{C['muted']}">
    <span style="color:{fg}">Score {score_str}</span> &nbsp;·&nbsp;
    Δ <span style="color:{C['text']}">{delta:+,}</span><br>
    <span style="color:{C['muted']}">Streak </span>
    <span style="color:{C['accent']}">{streak}d</span>
  </div>
</div>""", unsafe_allow_html=True)


# ── Init ─────────────────────────────────────────────────────────
db.init_db()

# ── Header ───────────────────────────────────────────────────────
stats = db.get_db_stats()
st.markdown(f"""
<div style="display:flex;align-items:center;justify-content:space-between;
     border-bottom:1px solid {C['border']};padding-bottom:14px;margin-bottom:18px">
  <div>
    <div style="font-size:20px;font-weight:700;color:{C['accent']};
         letter-spacing:2px">S1RFF &nbsp;|&nbsp; TAS FLOW INTELLIGENCE</div>
    <div style="font-size:10px;color:{C['muted']};letter-spacing:1.5px;margin-top:3px">
         INSTITUTIONAL POSITIONING &amp; FLOW ANALYSIS SYSTEM</div>
  </div>
  <div style="text-align:right;font-size:10px;color:{C['muted']};line-height:1.7">
    <div>TRADES IN DB &nbsp;<span style="color:{C['accent']}">{stats['total_trades']:,}</span></div>
    <div>TRADING DAYS &nbsp;<span style="color:{C['accent']}">{stats['total_days']}</span></div>
    <div>CONTRACTS &nbsp;<span style="color:{C['accent']}">{stats['contracts']}</span></div>
    <div style="color:{C['green']};margin-top:2px">● LIVE DATABASE</div>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        f'<div style="color:{C["accent"]};font-weight:700;font-size:12px;'
        f'letter-spacing:1px;margin-bottom:10px">📥 UPLOAD TAS FILES</div>',
        unsafe_allow_html=True,
    )
    uploaded = st.file_uploader(
        "Drop one or more TAS Excel files",
        type=["xlsx"],
        accept_multiple_files=True,
        help="Filename format: QH_TAS_S1RFF{CONTRACT}{DATE}.xlsx\n"
             "e.g. QH_TAS_S1RFFQ26_20260501.xlsx",
    )
    if uploaded:
        if st.button("⚡  INGEST ALL FILES"):
            with st.spinner("Ingesting files…"):
                for f in uploaded:
                    ok, msg = db.ingest_file(f)
                    if ok:
                        st.success(f"✓ {msg}")
                    else:
                        st.error(f"✗ {f.name}: {msg}")
            st.rerun()

    st.markdown("---")
    st.markdown(
        f'<div style="color:{C["muted"]};font-size:10px;letter-spacing:1.2px;'
        f'margin-bottom:8px">🎯  FILTERS</div>',
        unsafe_allow_html=True,
    )

    all_contracts = db.get_contracts()
    all_dates     = db.get_dates()

    if all_contracts:
        selected_contracts = st.multiselect(
            "CONTRACTS",
            options=all_contracts,
            default=all_contracts,
            format_func=lambda c: f"{db.CONTRACT_MAP.get(c, c)}  ({c})",
        )
    else:
        selected_contracts = []
        st.info("No data loaded. Upload TAS files above.")

    date_options = ["Latest per contract"] + all_dates
    selected_date_opt = st.selectbox("ANALYSIS DATE", options=date_options, index=0)

    block_thresh = st.number_input(
        "BLOCK TRADE THRESHOLD (lots)", value=100, min_value=1, step=10
    )

    st.markdown("---")
    st.markdown(
        f'<div style="color:{C["muted"]};font-size:10px;letter-spacing:1.2px;'
        f'margin-bottom:6px">📊  CONTRACT MAP</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        "<br>".join(
            f'<span style="color:{C["accent"]}">{k}</span>'
            f'<span style="color:{C["muted"]}"> → </span>'
            f'<span style="color:{C["text"]}">{v}</span>'
            for k, v in db.CONTRACT_MAP.items()
            if k in ["K26","M26","N26","Q26","U26","V26","X26","Z26"]
        ),
        unsafe_allow_html=True,
    )

# ── Guard ─────────────────────────────────────────────────────────
if not all_contracts:
    st.markdown(f"""
    <div style="text-align:center;padding:90px 20px;color:{C['muted']}">
      <div style="font-size:52px;margin-bottom:18px">📂</div>
      <div style="font-size:16px;font-weight:700;color:{C['text']};margin-bottom:10px">
           No TAS Data Loaded</div>
      <div style="font-size:12px">
           Upload TAS files in the sidebar to begin analysis.</div>
      <div style="font-size:11px;margin-top:10px;color:{C['accent']};font-family:monospace">
           QH_TAS_S1RFF[CONTRACT][YYYYMMDD].xlsx</div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# ── Data prep ─────────────────────────────────────────────────────
raw_summary = db.get_summary_all()
full_summary = an.enrich_summary(raw_summary, filter_contracts=selected_contracts if selected_contracts else None)

if selected_date_opt == "Latest per contract":
    view_summary = an.latest_per_contract(full_summary)
else:
    view_summary = full_summary[full_summary["trade_date"] == selected_date_opt]

if view_summary.empty:
    st.warning("No data for selected filters.")
    st.stop()

# ── Tabs ──────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "  📊  POSITIONING OVERVIEW  ",
    "  🏗️  POSITION BUILDING  ",
    "  🐋  INSTITUTIONAL FLOW  ",
    "  📐  PRICE FACTOR  ",
    "  📈  HISTORICAL ENGINE  ",
    "  📖  README / GUIDE  ",
])

# ═══════════════════════════════════════════════════════════════════
# TAB 1 — POSITIONING OVERVIEW
# ═══════════════════════════════════════════════════════════════════
with tab1:
    total_vol  = int(view_summary["total_volume"].sum())
    total_buy  = int(view_summary["buy_volume"].sum())
    total_sell = int(view_summary["sell_volume"].sum())
    total_net  = int(view_summary["net_delta"].sum())
    n_contracts= len(view_summary)

    c1,c2,c3,c4,c5 = st.columns(5)
    with c1: st.markdown(kpi("TOTAL VOLUME",  f"{total_vol:,}",  C["accent"]),  unsafe_allow_html=True)
    with c2: st.markdown(kpi("BUY VOLUME",    f"{total_buy:,}",  C["green"]),   unsafe_allow_html=True)
    with c3: st.markdown(kpi("SELL VOLUME",   f"{total_sell:,}", C["red"]),     unsafe_allow_html=True)
    with c4: st.markdown(kpi("NET DELTA",
                              f"{total_net:+,}",
                              C["green"] if total_net >= 0 else C["red"]),       unsafe_allow_html=True)
    with c5: st.markdown(kpi("CONTRACTS", str(n_contracts), C["purple"]),       unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    section_label("CONTRACT POSITIONING TABLE")

    disp = view_summary[[
        "month_name","total_volume","buy_volume","sell_volume",
        "net_delta","vwap","oi_close","oi_change","price_change",
        "agg_buy_pct","agg_sell_pct","bias",
    ]].copy()
    disp.columns = [
        "Contract","Total Vol","Buy Vol","Sell Vol",
        "Net Delta","VWAP","OI","OI Chg","PX Chg",
        "Agg Buy %","Agg Sell %","Position Bias",
    ]
    disp["Net Delta"] = disp["Net Delta"].apply(lambda x: f"{x:+,}")
    disp["OI Chg"]    = disp["OI Chg"].apply(lambda x: f"{x:+,}")
    disp["VWAP"]      = disp["VWAP"].round(5)
    disp["PX Chg"]    = disp["PX Chg"].round(5)
    disp["Agg Buy %"] = disp["Agg Buy %"].apply(lambda x: f"{x:.1f}%")
    disp["Agg Sell %"]= disp["Agg Sell %"].apply(lambda x: f"{x:.1f}%")

    st.dataframe(
        disp,
        use_container_width=True,
        hide_index=True,
        height=min(500, 60 + len(disp) * 38),
        column_config={
            "Total Vol":  st.column_config.NumberColumn(format="%d"),
            "Buy Vol":    st.column_config.NumberColumn(format="%d"),
            "Sell Vol":   st.column_config.NumberColumn(format="%d"),
            "OI":         st.column_config.NumberColumn(format="%d"),
            "VWAP":       st.column_config.NumberColumn(format="%.5f"),
            "PX Chg":     st.column_config.NumberColumn(format="%.5f"),
        },
    )

    st.markdown("<br>", unsafe_allow_html=True)
    cl, cr = st.columns(2)
    with cl:
        section_label("BUY / SELL VOLUME BY CONTRACT")
        st.plotly_chart(chart_volume_bars(view_summary), use_container_width=True)
    with cr:
        section_label("NET DELTA BY CONTRACT")
        st.plotly_chart(chart_delta_bars(view_summary), use_container_width=True)

# ═══════════════════════════════════════════════════════════════════
# TAB 2 — POSITION BUILDING ANALYSIS
# ═══════════════════════════════════════════════════════════════════
with tab2:
    bias_counts = view_summary["bias"].value_counts()

    b1,b2,b3,b4 = st.columns(4)
    bias_kpis = [
        ("LONG BUILD",     "🟢 Long Build",    C["green"]),
        ("SHORT BUILD",    "🔴 Short Build",   C["red"]),
        ("SHORT COVERING", "🟡 Short Covering",C["yellow"]),
        ("LONG UNWINDING", "🟠 Long Unwinding",C["orange"]),
    ]
    for col, (label, key, color) in zip([b1,b2,b3,b4], bias_kpis):
        with col:
            st.markdown(kpi(label, str(bias_counts.get(key, 0)), color),
                        unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    section_label("PRICE CHANGE vs NET DELTA — QUADRANT ANALYSIS")
    st.plotly_chart(chart_quadrant(view_summary), use_container_width=True)

    section_label("BIAS DETAIL TABLE")
    bias_tbl = view_summary[[
        "month_name","trade_date","open_price","close_price",
        "price_change","net_delta","total_volume","oi_change","bias",
    ]].copy()
    bias_tbl.columns = [
        "Contract","Date","Open","Close","PX Chg","Net Δ","Volume","OI Chg","Bias"
    ]
    bias_tbl["PX Chg"]  = bias_tbl["PX Chg"].round(5)
    bias_tbl["Net Δ"]   = bias_tbl["Net Δ"].apply(lambda x: f"{x:+,}")
    bias_tbl["OI Chg"]  = bias_tbl["OI Chg"].apply(lambda x: f"{x:+,}")
    st.dataframe(bias_tbl, use_container_width=True, hide_index=True,
                 height=min(400, 60 + len(bias_tbl) * 38))

    # Intraday drill-down (only when a specific date is selected)
    if selected_date_opt != "Latest per contract" and selected_contracts:
        st.markdown("---")
        section_label("INTRADAY DRILL-DOWN")
        sel_c = st.selectbox(
            "Select contract",
            options=[c for c in selected_contracts if c in view_summary["contract"].values],
            format_func=lambda c: f"{db.CONTRACT_MAP.get(c,c)}  ({c})",
            key="tab2_drill",
        )
        intra = db.get_trades(contract=sel_c, trade_date=selected_date_opt)
        if not intra.empty:
            section_label("PRICE  &  CUMULATIVE DELTA")
            st.plotly_chart(chart_price_cum_delta(intra), use_container_width=True)

            col_vp, col_log = st.columns([1, 2])
            with col_vp:
                section_label("VOLUME AT PRICE")
                st.plotly_chart(chart_volume_profile(intra), use_container_width=True)
            with col_log:
                section_label("TRADE LOG")
                log = intra[["timestamp_us","trade_price","trade_volume",
                              "trade_type","agg_side"]].copy()
                log["Side"]      = log["trade_type"].map({1:"🟢 BUY",-1:"🔴 SELL"})
                log["Aggressor"] = log["agg_side"].map(
                    {"ASK":"↑ AGG BUY","BID":"↓ AGG SELL","NEUTRAL":"—"})
                log = log.rename(columns={
                    "timestamp_us":"Time","trade_price":"Price","trade_volume":"Vol"})
                st.dataframe(log[["Time","Price","Vol","Side","Aggressor"]],
                             use_container_width=True, hide_index=True, height=360)

# ═══════════════════════════════════════════════════════════════════
# TAB 3 — INSTITUTIONAL FLOW
# ═══════════════════════════════════════════════════════════════════
with tab3:
    section_label("INSTITUTIONAL FLOW DETECTION ENGINE")

    if selected_contracts:
        flow_contract = st.selectbox(
            "Select contract for flow analysis",
            options=[c for c in selected_contracts if c in view_summary["contract"].values],
            format_func=lambda c: f"{db.CONTRACT_MAP.get(c,c)}  ({c})",
            key="tab3_contract",
        )
    else:
        st.warning("Select at least one contract in the sidebar.")
        st.stop()

    if selected_date_opt == "Latest per contract":
        flow_date = full_summary[
            full_summary["contract"] == flow_contract
        ]["trade_date"].max()
        flow_trades = db.get_trades(contract=flow_contract, trade_date=flow_date)
    else:
        flow_date   = selected_date_opt
        flow_trades = db.get_trades(contract=flow_contract, trade_date=flow_date)

    if flow_trades.empty:
        st.warning("No trades found for selected contract / date.")
    else:
        flow = an.detect_flow(flow_trades, block_threshold=int(block_thresh))

        # KPI row
        f1,f2,f3,f4,f5,f6 = st.columns(6)
        with f1: st.markdown(kpi("AGG BUY VOL",  f"{flow['agg_buy_vol']:,}",  C["green"]), unsafe_allow_html=True)
        with f2: st.markdown(kpi("AGG SELL VOL", f"{flow['agg_sell_vol']:,}", C["red"]),   unsafe_allow_html=True)
        with f3:
            rc = C["green"] if flow["agg_ratio"] >= 1 else C["red"]
            st.markdown(kpi("AGG RATIO",  f"{flow['agg_ratio']:.2f}×", rc),                unsafe_allow_html=True)
        with f4: st.markdown(kpi("BLOCK TRADES", f"{flow['block_count']}",    C["purple"]),unsafe_allow_html=True)
        with f5: st.markdown(kpi("BLOCK VOL",    f"{flow['block_volume']:,}", C["purple"]),unsafe_allow_html=True)
        with f6: st.markdown(kpi("ICEBERG HITS", f"{flow['iceberg_count']}",  C["orange"]),unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        col_pie, col_blocks = st.columns(2)
        with col_pie:
            section_label("AGGRESSOR FLOW BREAKDOWN")
            st.plotly_chart(chart_agg_pie(flow), use_container_width=True)
        with col_blocks:
            section_label(f"BLOCK TRADES  (≥ {int(block_thresh)} lots)")
            bdf = flow["blocks_df"].copy()
            if bdf.empty:
                st.info("No block trades at this threshold.")
            else:
                bdf["Side"] = bdf["trade_type"].map({1:"🟢 BUY",-1:"🔴 SELL"})
                bdf["Aggressor"] = bdf["agg_side"].map(
                    {"ASK":"↑ AGG BUY","BID":"↓ AGG SELL","NEUTRAL":"—"})
                bdf = bdf.sort_values("trade_volume", ascending=False)
                st.dataframe(
                    bdf[["timestamp_us","trade_price","trade_volume","Side","Aggressor"]].rename(
                        columns={"timestamp_us":"Time","trade_price":"Price","trade_volume":"Vol"}),
                    use_container_width=True, hide_index=True, height=270)

        # Absorption
        section_label("ABSORPTION DETECTION — HIGH-CONTESTATION PRICE LEVELS")
        abs_df = flow["absorption_df"]
        if abs_df.empty:
            st.info("No significant absorption detected (absorption score < 35%).")
        else:
            abs_show = abs_df[["trade_price","buy_vol","sell_vol","count","absorption_score"]].copy()
            abs_show.columns = ["Price","Buy Vol","Sell Vol","Trade Count","Absorption Score"]
            abs_show["Absorption Score"] = abs_show["Absorption Score"].apply(lambda x: f"{x:.1%}")
            st.dataframe(abs_show, use_container_width=True, hide_index=True)

        # Top prints
        section_label("TOP 10 LARGEST PRINTS")
        tp = flow["top_prints"].copy()
        tp["Side"] = tp["trade_type"].map({1:"🟢 BUY",-1:"🔴 SELL"})
        tp["Aggressor"] = tp["agg_side"].map(
            {"ASK":"↑ AGG BUY","BID":"↓ AGG SELL","NEUTRAL":"—"})
        tp = tp.rename(columns={
            "timestamp_us":"Time","trade_price":"Price","trade_volume":"Vol"})
        st.dataframe(tp[["Time","Price","Vol","Side","Aggressor"]],
                     use_container_width=True, hide_index=True)

        # Intraday aggression chart
        section_label("INTRADAY CUMULATIVE AGGRESSION FLOW")
        st.plotly_chart(chart_intraday_aggression(flow_trades), use_container_width=True)

# ═══════════════════════════════════════════════════════════════════
# TAB 4 — PRICE FACTOR ANALYSIS
# ═══════════════════════════════════════════════════════════════════
with tab4:
    section_label("PRICE FACTOR ANALYSIS — KEY PRICE LEVELS & ACTIVITY")

    # Contract + date selectors
    pf_contracts = [c for c in selected_contracts if c in view_summary["contract"].values]
    if not pf_contracts:
        st.warning("No contracts available.")
    else:
        pf_contract = st.selectbox(
            "Select contract",
            options=pf_contracts,
            format_func=lambda c: f"{db.CONTRACT_MAP.get(c, c)}  ({c})",
            key="tab4_contract",
        )

        if selected_date_opt == "Latest per contract":
            pf_date = full_summary[
                full_summary["contract"] == pf_contract
            ]["trade_date"].max()
        else:
            pf_date = selected_date_opt

        pf_trades = db.get_trades(contract=pf_contract, trade_date=pf_date)

        if pf_trades.empty:
            st.warning("No trades found.")
        else:
            pf = an.compute_price_levels(pf_trades, block_threshold=int(block_thresh))
            ldf = pf["levels_df"]

            # ── KPI row ──────────────────────────────────────────
            k1, k2, k3, k4, k5, k6, k7 = st.columns(7)
            px_range = pf["range_high"] - pf["range_low"]
            # VWAP range position (0% = at low, 100% = at high)
            vwap_pos = (
                (pf["vwap"] - pf["range_low"]) / max(px_range, 1e-12) * 100
                if px_range > 0 else 50.0
            )
            poc_row  = ldf[ldf["is_poc"]].iloc[0]
            poc_act  = poc_row["dominant_activity"]
            poc_color= an.ACTIVITY_COLORS.get(poc_act, C["accent"])

            with k1: st.markdown(kpi("POC PRICE",   f"{pf['poc']:.5f}",   C["yellow"]), unsafe_allow_html=True)
            with k2: st.markdown(kpi("POC VOLUME",  f"{int(poc_row['total_vol']):,}",
                                      C["yellow"],
                                      sub=f"{poc_row['vol_pct']:.1f}% of session"), unsafe_allow_html=True)
            with k3: st.markdown(kpi("VWAP",        f"{pf['vwap']:.5f}",  C["purple"]), unsafe_allow_html=True)
            with k4: st.markdown(kpi("SESSION RANGE",
                                      f"{pf['range_low']:.5f} – {pf['range_high']:.5f}",
                                      C["accent"]), unsafe_allow_html=True)
            with k5: st.markdown(kpi("VA HIGH",     f"{pf['vah']:.5f}",   C["accent"]), unsafe_allow_html=True)
            with k6: st.markdown(kpi("VA LOW",      f"{pf['val']:.5f}",   C["orange"]), unsafe_allow_html=True)
            with k7: st.markdown(kpi("POC ACTIVITY", poc_act,              poc_color),  unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)

            # ── Activity cards ────────────────────────────────────
            section_label("PRICE LEVEL ACTIVITY CLASSIFICATION")
            render_activity_cards(ldf)

            st.markdown("<br>", unsafe_allow_html=True)

            # ── Market Profile + Net Delta ────────────────────────
            col_mp, col_nd = st.columns([3, 2])
            with col_mp:
                section_label("MARKET PROFILE — VOLUME AT PRICE")
                st.plotly_chart(
                    chart_market_profile(pf, pf["vwap"]),
                    use_container_width=True,
                )
            with col_nd:
                section_label("NET DELTA AT PRICE")
                st.plotly_chart(
                    chart_price_net_delta(ldf),
                    use_container_width=True,
                )

            # ── Aggression by price ───────────────────────────────
            section_label("AGGRESSION BREAKDOWN BY PRICE LEVEL")
            st.markdown(
                f'<div style="font-size:10px;color:{C["muted"]};margin-bottom:6px">'
                'Stacked: aggressive buy (green) / aggressive sell (red) / neutral (grey). '
                'Reveals who is driving activity at each price.'
                '</div>', unsafe_allow_html=True)
            st.plotly_chart(chart_aggression_by_price(ldf), use_container_width=True)

            # ── Price × Time heatmap ──────────────────────────────
            section_label("PRICE × TIME ACTIVITY HEATMAP")
            bucket_opt = st.radio(
                "Time bucket",
                options=["30min", "1H", "2H"],
                horizontal=True,
                key="pf_bucket",
            )
            bucket_map = {"30min": "30min", "1H": "h", "2H": "2h"}
            pt_matrix = an.price_time_matrix(pf_trades, bucket=bucket_map[bucket_opt])
            st.markdown(
                f'<div style="font-size:10px;color:{C["muted"]};margin-bottom:6px">'
                'Volume intensity per price level across the session. '
                'Bright = high activity. Shows when each price level is most contested.'
                '</div>', unsafe_allow_html=True)
            st.plotly_chart(chart_price_time_heatmap(pt_matrix), use_container_width=True)

            # ── Full price level detail table ─────────────────────
            section_label("FULL PRICE LEVEL DETAIL TABLE")
            tbl = ldf[[
                "price","tag","total_vol","vol_pct","buy_vol","sell_vol",
                "net_delta","trade_count","avg_size",
                "agg_buy_vol","agg_sell_vol","absorption_score",
                "block_count","block_vol","block_pct","dominant_activity",
                "first_touch","last_touch",
            ]].copy()
            tbl.columns = [
                "Price","Tag","Total Vol","Vol %","Buy Vol","Sell Vol",
                "Net Δ","Trades","Avg Size",
                "Agg Buy","Agg Sell","Absorption",
                "Blocks","Block Vol","Block %","Activity",
                "First Touch","Last Touch",
            ]
            tbl["Price"]      = tbl["Price"].round(6)
            tbl["Net Δ"]      = tbl["Net Δ"].apply(lambda x: f"{x:+,}")
            tbl["Vol %"]      = tbl["Vol %"].apply(lambda x: f"{x:.2f}%")
            tbl["Block %"]    = tbl["Block %"].apply(lambda x: f"{x:.1f}%")
            tbl["Absorption"] = tbl["Absorption"].apply(lambda x: f"{x:.1%}")
            st.dataframe(tbl, use_container_width=True, hide_index=True)

            # ── Cross-day price persistence (if > 1 day loaded) ──
            all_trades_hist = db.get_trades(
                contract=pf_contract if selected_contracts else None
            )
            n_hist_days = all_trades_hist["trade_date"].nunique() if not all_trades_hist.empty else 0
            if n_hist_days >= 2:
                st.markdown("---")
                section_label(f"HISTORICAL PRICE PERSISTENCE — ALL DAYS  ({pf_contract})")
                hpdf = an.historical_price_persistence(all_trades_hist)
                if not hpdf.empty:
                    hp1, hp2 = st.columns(2)
                    with hp1:
                        section_label("CUMULATIVE VOLUME BY PRICE")
                        st.plotly_chart(chart_historical_price_bars(hpdf), use_container_width=True)
                    with hp2:
                        section_label("PRICE PERSISTENCE TABLE")
                        hp_tbl = hpdf[[
                            "trade_price","total_vol","vol_pct","buy_vol","sell_vol",
                            "net_delta","trade_count","days_active","contracts",
                        ]].copy()
                        hp_tbl.columns = [
                            "Price","Total Vol","Vol %","Buy Vol","Sell Vol",
                            "Net Δ","Trades","Days Active","Contracts",
                        ]
                        hp_tbl["Price"]   = hp_tbl["Price"].round(6)
                        hp_tbl["Vol %"]   = hp_tbl["Vol %"].apply(lambda x: f"{x:.2f}%")
                        hp_tbl["Net Δ"]   = hp_tbl["Net Δ"].apply(lambda x: f"{x:+,}")
                        st.dataframe(hp_tbl, use_container_width=True, hide_index=True)


# ═══════════════════════════════════════════════════════════════════
# TAB 5 — HISTORICAL POSITIONING ENGINE
# ═══════════════════════════════════════════════════════════════════
with tab5:
    section_label("HISTORICAL POSITIONING ENGINE — MULTI-DAY ANALYSIS")

    hist_summary = an.enrich_summary(
        db.get_summary_all(),
        filter_contracts=selected_contracts if selected_contracts else None,
    )
    hist = an.build_historical(hist_summary)

    n_days = hist["trade_date"].nunique()
    if n_days < 2:
        st.info(
            f"Historical analysis requires ≥ 2 trading days of data. "
            f"Currently {n_days} day(s) loaded. Upload more TAS files to unlock."
        )
    else:
        # ── KPI row ──
        h1, h2, h3, h4, h5 = st.columns(5)
        cum_net = int(hist["net_delta"].sum())
        with h1: st.markdown(kpi("TRADING DAYS",      str(n_days),                         C["accent"]),  unsafe_allow_html=True)
        with h2: st.markdown(kpi("TOTAL TRADES",      f"{db.get_db_stats()['total_trades']:,}", C["text"]),unsafe_allow_html=True)
        with h3: st.markdown(kpi("CUMULATIVE NET Δ",  f"{cum_net:+,}",
                                  C["green"] if cum_net >= 0 else C["red"]),                               unsafe_allow_html=True)
        with h4: st.markdown(kpi("CONTRACTS TRACKED", str(hist["contract"].nunique()),      C["purple"]),  unsafe_allow_html=True)
        # Dominant bias across all days
        dom_bias = hist["bias"].value_counts().idxmax() if not hist.empty else "—"
        with h5: st.markdown(kpi("DOMINANT BIAS",     dom_bias,                             an.bias_color(dom_bias)), unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Section A: Per-contract current bias status cards ──
        section_label("CURRENT DIRECTIONAL BIAS — PER CONTRACT")
        render_bias_status_cards(hist)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Section B: Bias Heatmap (Contract × Date) ──
        section_label("DIRECTIONAL BIAS HEATMAP  —  CONTRACT × DATE")
        st.markdown(
            f'<div style="font-size:10px;color:{C["muted"]};margin-bottom:6px">'
            'Each cell shows the daily bias and net delta. '
            'Green = Long Build  ·  Red = Short Build  ·  Yellow = Short Covering  ·  Orange = Long Unwinding  ·  Grey = Neutral'
            '</div>', unsafe_allow_html=True)
        st.plotly_chart(chart_bias_heatmap(hist), use_container_width=True)

        # ── Section C: Bias Score Trend ──
        section_label("DIRECTIONAL BIAS SCORE TREND  —  ALL CONTRACTS")
        st.markdown(
            f'<div style="font-size:10px;color:{C["muted"]};margin-bottom:6px">'
            'Bias encoded numerically: Long Build +2 · Short Covering +1 · Neutral 0 · Long Unwinding −1 · Short Build −2'
            '</div>', unsafe_allow_html=True)
        st.plotly_chart(chart_bias_score_trend(hist), use_container_width=True)

        # ── Section D: Price History — per-contract OHLC grid ────
        section_label("DAILY PRICE MOVEMENT  —  ALL CONTRACTS")
        st.markdown(
            f'<div style="font-size:10px;color:{C["muted"]};margin-bottom:8px">'
            'One panel per contract · Candlestick (O/H/L/C) + VWAP (purple dotted) · '
            'Bias emoji below each candle · Buy/Sell volume bars · Net delta (orange line) · '
            'Price-change annotation above each candle'
            '</div>', unsafe_allow_html=True)
        st.plotly_chart(
            chart_all_contracts_ohlc_grid(hist),
            use_container_width=True,
        )

        st.markdown("---")

        # ── Section E: Daily Net Delta & Volume ──
        section_label("DAILY NET DELTA  &  VOLUME TREND")
        st.plotly_chart(chart_historical_delta(hist), use_container_width=True)

        # ── Section E: Cumulative Delta ──
        section_label("CUMULATIVE NET DELTA BY CONTRACT")
        st.plotly_chart(chart_cum_delta_trend(hist), use_container_width=True)

        # ── Section F: OI ──
        section_label("OPEN INTEREST TREND")
        st.plotly_chart(chart_oi_trend(hist), use_container_width=True)

        # ── Section G: Full persistence table ──
        section_label("FULL HISTORICAL POSITIONING DATABASE")
        persist = hist[[
            "trade_date","month_name","net_delta","cum_net_delta",
            "delta_ma3","total_volume","oi_close","oi_change",
            "open_price","close_price","price_change",
            "agg_buy_vol","agg_sell_vol","block_count","block_volume",
            "bias","bias_streak_days",
        ]].copy()
        persist.columns = [
            "Date","Contract","Daily Δ","Cum Δ","3d MA Δ",
            "Volume","OI","OI Chg",
            "Open","Close","PX Chg",
            "Agg Buy","Agg Sell","Blocks","Block Vol",
            "Bias","Streak",
        ]
        persist = persist.sort_values(["Date","Contract"], ascending=[False, True])
        persist["Daily Δ"]  = persist["Daily Δ"].apply(lambda x: f"{x:+,}")
        persist["Cum Δ"]    = persist["Cum Δ"].apply(lambda x: f"{x:+,}")
        persist["3d MA Δ"]  = persist["3d MA Δ"].round(0).apply(lambda x: f"{x:+.0f}")
        persist["OI Chg"]   = persist["OI Chg"].apply(lambda x: f"{x:+,}")
        persist["PX Chg"]   = persist["PX Chg"].round(5)
        persist["Open"]     = persist["Open"].round(5)
        persist["Close"]    = persist["Close"].round(5)
        st.dataframe(persist, use_container_width=True, hide_index=True)


# ═══════════════════════════════════════════════════════════════════
# TAB 6 — README / GUIDE
# ═══════════════════════════════════════════════════════════════════
with tab6:

    def readme_h(text, size=14, color=None):
        c = color or C["accent"]
        st.markdown(
            f'<div style="color:{c};font-size:{size}px;font-weight:700;'
            f'letter-spacing:1px;text-transform:uppercase;'
            f'border-left:3px solid {c};padding-left:10px;margin:22px 0 10px">'
            f'{text}</div>', unsafe_allow_html=True)

    def readme_p(text):
        st.markdown(
            f'<div style="font-size:12px;color:{C["text"]};line-height:1.75;'
            f'margin-bottom:10px">{text}</div>', unsafe_allow_html=True)

    def readme_badge(label, value, color):
        return (f'<span style="background:{color}22;border:1px solid {color}55;'
                f'color:{color};border-radius:5px;padding:2px 8px;'
                f'font-size:11px;font-family:monospace;margin-right:6px">'
                f'<b>{label}</b> {value}</span>')

    def info_box(text, color=None):
        c = color or C["accent"]
        st.markdown(
            f'<div style="background:{c}11;border:1px solid {c}44;border-radius:8px;'
            f'padding:12px 16px;font-size:11px;color:{C["text"]};'
            f'line-height:1.7;margin-bottom:12px">{text}</div>',
            unsafe_allow_html=True)

    def metric_row(items):
        """items = list of (label, value, color) tuples"""
        html = '<div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:14px">'
        for label, value, color in items:
            html += (f'<div style="background:{C["panel"]};border:1px solid {C["border"]};'
                     f'border-radius:8px;padding:10px 14px;min-width:140px">'
                     f'<div style="font-size:10px;color:{C["muted"]};letter-spacing:.8px">{label}</div>'
                     f'<div style="font-size:14px;font-weight:700;color:{color};margin-top:3px">{value}</div>'
                     f'</div>')
        html += '</div>'
        st.markdown(html, unsafe_allow_html=True)

    # ── Masthead ──────────────────────────────────────────────────
    st.markdown(f"""
<div style="background:linear-gradient(135deg,{C['panel']} 0%,{C['panel2']} 100%);
     border:1px solid {C['border']};border-radius:12px;padding:28px 32px;margin-bottom:24px">
  <div style="font-size:24px;font-weight:700;color:{C['accent']};
       letter-spacing:2px;font-family:monospace">S1RFF TAS FLOW INTELLIGENCE</div>
  <div style="font-size:12px;color:{C['muted']};margin-top:6px;letter-spacing:1px">
       INSTITUTIONAL POSITIONING &amp; FLOW ANALYSIS DASHBOARD — USER GUIDE</div>
  <div style="margin-top:16px;display:flex;gap:10px;flex-wrap:wrap">
    {readme_badge("VERSION", "1.0", C['accent'])}
    {readme_badge("PRODUCT", "S1RFF", C['green'])}
    {readme_badge("DB", "SQLite", C['purple'])}
    {readme_badge("FORMAT", "XLSX", C['orange'])}
    {readme_badge("ENGINE", "Streamlit + Plotly", C['yellow'])}
  </div>
</div>
""", unsafe_allow_html=True)

    col_left, col_right = st.columns([3, 2])

    with col_left:
        # ── 1. Overview ───────────────────────────────────────────
        readme_h("1. System Overview")
        readme_p(
            "This dashboard ingests daily Time &amp; Sales (TAS) Excel files for S1RFF futures contracts, "
            "stores all trade-level data in a persistent SQLite database, and computes "
            "institutional-grade positioning and flow metrics across four analytical sections. "
            "Every day you upload new TAS files, the historical database grows automatically — "
            "no manual data management required."
        )

        # ── 2. File Format ────────────────────────────────────────
        readme_h("2. File Naming Convention")
        st.markdown(f"""
<div style="background:{C['panel']};border:1px solid {C['border']};border-radius:8px;
     padding:16px;font-family:monospace;font-size:13px;margin-bottom:12px">
  <span style="color:{C['muted']}">Format: </span>
  <span style="color:{C['accent']}">QH_TAS_</span><span style="color:{C['green']}">S1RFF</span><span style="color:{C['yellow']}">Q26</span><span style="color:{C['orange']}">_20260501</span><span style="color:{C['muted']}">.xlsx</span><br><br>
  <span style="color:{C['accent']}">QH_TAS_</span> <span style="color:{C['muted']}">→ file type prefix (fixed)</span><br>
  <span style="color:{C['green']}">S1RFF</span>    <span style="color:{C['muted']}">→ product code (fixed)</span><br>
  <span style="color:{C['yellow']}">Q26</span>      <span style="color:{C['muted']}">→ contract code  (e.g. K26, M26 …)</span><br>
  <span style="color:{C['orange']}">_20260501</span><span style="color:{C['muted']}">→ date YYYYMMDD</span>
</div>
""", unsafe_allow_html=True)
        info_box(
            "⚠️ The filename is the <b>sole source</b> of contract and date information. "
            "Rename files correctly before uploading — misnamed files will be rejected.",
            C["orange"])

        # ── 3. Columns ────────────────────────────────────────────
        readme_h("3. TAS File Columns")
        cols_data = [
            ("Product",       "Full product + contract code  (e.g. S1RFFQ26)",           C["accent"]),
            ("Trade.Price",   "Executed trade price (can be negative for calendar spreads)", C["text"]),
            ("Trade.Volume",  "Number of lots traded in this print",                      C["green"]),
            ("Trade.Type",    "<b>1 = BUY</b>  ·  <b>−1 = SELL</b>",                    C["yellow"]),
            ("OI",            "Open Interest at time of trade (0 if not reported)",       C["text"]),
            ("Best.Bid",      "Best bid price at time of trade",                          C["text"]),
            ("Best.Ask",      "Best ask price at time of trade",                          C["text"]),
            ("Qualifiers",    "Optional: contains aggressor side (BID / ASK) string",     C["muted"]),
            ("Timestamp_us",  "Microsecond-precision UTC timestamp",                      C["purple"]),
        ]
        for col_name, desc, color in cols_data:
            st.markdown(
                f'<div style="display:flex;gap:10px;padding:6px 0;'
                f'border-bottom:1px solid {C["border"]};align-items:baseline">'
                f'<span style="font-family:monospace;font-size:11px;color:{color};'
                f'min-width:140px;flex-shrink:0">{col_name}</span>'
                f'<span style="font-size:11px;color:{C["muted"]};line-height:1.5">{desc}</span>'
                f'</div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── 4. Metrics Glossary ───────────────────────────────────
        readme_h("4. Metrics Glossary")
        metrics_data = [
            ("Buy Volume",       "Sum of Trade.Volume where Trade.Type = 1",                                         C["green"]),
            ("Sell Volume",      "Sum of Trade.Volume where Trade.Type = −1",                                        C["red"]),
            ("Total Volume",     "Buy Volume + Sell Volume",                                                         C["accent"]),
            ("Net Delta",        "Buy Volume − Sell Volume  (positive = net buying pressure)",                       C["yellow"]),
            ("Cumulative Delta", "Running intraday sum of delta; resets each day",                                   C["orange"]),
            ("VWAP",             "Σ(Price × Volume) ÷ Total Volume  — volume-weighted average price",               C["text"]),
            ("OI",               "Open Interest: number of outstanding contracts (last reported value of the day)",  C["text"]),
            ("OI Change",        "OI at day close minus OI at day open",                                             C["text"]),
            ("Price Change",     "Close price minus Open price for the session",                                     C["text"]),
            ("Agg Buy %",        "Aggressive buy volume ÷ total buy volume × 100",                                   C["green"]),
            ("Agg Sell %",       "Aggressive sell volume ÷ total sell volume × 100",                                 C["red"]),
            ("Bias Score",       "Numeric encoding: Long Build +2, Short Cover +1, Neutral 0, Long Unwind −1, Short Build −2", C["purple"]),
            ("Bias Streak",         "Consecutive trading days with the same directional bias",                                         C["accent"]),
            ("3d MA Delta",         "3-day rolling average of daily Net Delta",                                                        C["muted"]),
            ("POC",                 "Point of Control — price level with highest total volume for the session",                        C["yellow"]),
            ("VAH / VAL",           "Value Area High / Low — price range containing 70% of session volume",                           C["accent"]),
            ("Absorption Score",    "min(Buy, Sell) ÷ Total at a price — measures two-sided contestation (0 = one-sided, 1 = equal)", C["yellow"]),
            ("Directional Purity",  "|Buy − Sell| ÷ Total — how one-sided activity is at a given price level",                        C["green"]),
            ("Block %",             "Block volume as % of total at a price — high % = institutionally dominated level",               C["purple"]),
            ("Days Active",         "Number of trading days on which a price level saw at least one trade",                           C["orange"]),
        ]
        for name, desc, color in metrics_data:
            st.markdown(
                f'<div style="display:flex;gap:10px;padding:7px 0;'
                f'border-bottom:1px solid {C["border"]};align-items:baseline">'
                f'<span style="font-family:monospace;font-size:11px;font-weight:600;'
                f'color:{color};min-width:160px;flex-shrink:0">{name}</span>'
                f'<span style="font-size:11px;color:{C["muted"]};line-height:1.5">{desc}</span>'
                f'</div>', unsafe_allow_html=True)

    with col_right:
        # ── 5. Contract Mapping ───────────────────────────────────
        readme_h("5. Contract → Month Mapping")
        cmap_html = f'<div style="background:{C["panel"]};border:1px solid {C["border"]};border-radius:8px;padding:12px;font-family:monospace;font-size:11px">'
        for k, v in db.CONTRACT_MAP.items():
            cmap_html += (
                f'<div style="display:flex;justify-content:space-between;'
                f'padding:5px 0;border-bottom:1px solid {C["border"]}22">'
                f'<span style="color:{C["accent"]}">{k}</span>'
                f'<span style="color:{C["muted"]}">→</span>'
                f'<span style="color:{C["text"]}">{v}</span></div>'
            )
        cmap_html += '</div>'
        st.markdown(cmap_html, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── 6. Bias Logic ─────────────────────────────────────────
        readme_h("6. Directional Bias Logic")
        readme_p("Bias is determined by the <b>combination of price direction and delta direction</b>:")

        bias_matrix = [
            ("Price ↑",  "Delta ↑",  "🟢 Long Build",     "+2", "New longs entering. Bullish momentum confirmed.",          C["green"]),
            ("Price ↓",  "Delta ↓",  "🔴 Short Build",    "−2", "New shorts entering. Bearish momentum confirmed.",          C["red"]),
            ("Price ↑",  "Delta ↓",  "🟡 Short Covering", "+1", "Shorts buying back. Price rises but buyers aren't fresh.", C["yellow"]),
            ("Price ↓",  "Delta ↑",  "🟠 Long Unwinding", "−1", "Longs selling out. Delta stays positive but price falls.", C["orange"]),
            ("Price =",  "Any",      "⚪ Neutral",         " 0", "No directional conclusion — price unchanged.",              C["muted"]),
        ]
        for px, dl, label, score, desc, color in bias_matrix:
            st.markdown(f"""
<div style="background:{color}11;border:1px solid {color}33;border-radius:8px;
     padding:10px 12px;margin-bottom:8px">
  <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">
    <span style="font-family:monospace;font-size:10px;color:{C['muted']};
          background:{C['panel']};border-radius:4px;padding:2px 6px">{px} + {dl}</span>
    <span style="font-size:12px;font-weight:700;color:{color}">{label}</span>
    <span style="font-family:monospace;font-size:11px;color:{C['muted']};
          margin-left:auto">Score {score}</span>
  </div>
  <div style="font-size:10px;color:{C['muted']};line-height:1.5">{desc}</div>
</div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── 7. Institutional Flow Signals ─────────────────────────
        readme_h("7. Institutional Flow Signals")
        flow_signals = [
            ("Aggressive Buy",  "ASK", "Trade printed at the ask — buyer lifted the offer. Directional buying urgency.",   C["green"]),
            ("Aggressive Sell", "BID", "Trade printed at the bid — seller hit the bid. Directional selling urgency.",     C["red"]),
            ("Block Trade",     "≥ N lots", "Single large print exceeding the block threshold. Institutional size.",      C["purple"]),
            ("Absorption",      "Score ≥ 35%", "High two-sided volume at same price level — both buyers & sellers.",     C["yellow"]),
            ("Iceberg / Repeat","Consec.", "Same price + same side consecutive prints. Hidden order splitting.",          C["orange"]),
        ]
        for name, tag, desc, color in flow_signals:
            st.markdown(f"""
<div style="border-left:3px solid {color};padding:8px 12px;margin-bottom:8px;
     background:{color}0A;border-radius:0 8px 8px 0">
  <div style="display:flex;align-items:center;gap:8px;margin-bottom:3px">
    <span style="font-size:12px;font-weight:700;color:{color}">{name}</span>
    <span style="font-family:monospace;font-size:9px;color:{C['muted']};
          background:{C['panel']};border-radius:3px;padding:1px 5px">{tag}</span>
  </div>
  <div style="font-size:10px;color:{C['muted']};line-height:1.5">{desc}</div>
</div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── 8. Aggressor Detection ────────────────────────────────
        readme_h("8. Aggressor Side Detection")
        info_box(
            "<b>Method A — Qualifiers column (preferred):</b> Some files include a Qualifiers "
            "string containing <code>\"BID\"</code> or <code>\"ASK\"</code> indicating which side "
            "of the book the aggressor hit.<br><br>"
            "<b>Method B — Price vs Spread (fallback):</b> When Qualifiers is absent, the dashboard "
            "infers the aggressor by comparing Trade.Price to Best.Bid / Best.Ask. "
            "Trade at Ask → aggressive buyer (ASK). Trade at Bid → aggressive seller (BID). "
            "Between spread → Trade.Type used as tiebreaker.",
            C["accent"])

    st.markdown("---")

    # ── 9. Dashboard Tabs Guide ───────────────────────────────────
    readme_h("9. Dashboard Tab Reference", color=C["text"])

    tab_guide = [
        ("📊 Positioning Overview", C["accent"],
         "The command-centre view. Shows a unified table for all loaded contracts with Total Vol, Buy Vol, "
         "Sell Vol, Net Delta, VWAP, OI, OI Change, Price Change, Agg Buy %, Agg Sell %, and Position Bias. "
         "Volume and delta bar charts give instant cross-contract comparison."),
        ("🏗️ Position Building", C["green"],
         "Classifies each contract into a bias quadrant via the Price Change × Net Delta scatter plot. "
         "When a specific date is selected, activates the intraday drill-down: price chart with sized "
         "buy/sell markers, cumulative delta overlay, volume-at-price profile, and full trade log."),
        ("🐋 Institutional Flow", C["purple"],
         "Deep-dive flow analysis for a chosen contract. Shows Aggressive Buy/Sell volumes and ratio, "
         "block trade table, absorption score at each price level, iceberg/repeated-print counter, "
         "top-10 largest single prints, and cumulative intraday aggression chart."),
        ("📈 Historical Engine", C["orange"],
         "Multi-day cross-contract view. Features: per-contract bias status cards (current bias + streak), "
         "directional bias heatmap (contract × date matrix), bias score trend line (−2 … +2), "
         "daily net delta / volume chart, cumulative net delta by contract, OI trend, "
         "and full historical positioning database table with 3-day delta MA."),
        ("📐 Price Factor", C["accent"],
         "Deep price-level analysis: market profile (POC / VAH / VAL / VWAP), "
         "per-price activity classification (Directional / Absorption / Block Dominated / Aggressive), "
         "aggression breakdown by price, price × time heatmap, full level detail table, "
         "and historical price persistence across days."),
        ("📖 README / Guide", C["muted"],
         "Full documentation of file formats, metrics, bias logic, flow signals, price factor methodology, and best practices."),
    ]

    guide_cols = st.columns(len(tab_guide))
    for col, (title, color, desc) in zip(guide_cols, tab_guide):
        with col:
            st.markdown(f"""
<div style="background:{C['panel']};border:1px solid {color}44;border-radius:10px;
     padding:14px;height:100%">
  <div style="font-size:12px;font-weight:700;color:{color};margin-bottom:8px">{title}</div>
  <div style="font-size:10px;color:{C['muted']};line-height:1.6">{desc}</div>
</div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── 10. Daily Workflow ────────────────────────────────────────
    readme_h("10. Daily Workflow", color=C["text"])
    steps = [
        ("1", "Receive TAS files",    "At end of each trading day, collect one XLSX file per active contract.", C["accent"]),
        ("2", "Verify filenames",     "Confirm each file matches QH_TAS_S1RFF[CODE][YYYYMMDD].xlsx format.",   C["yellow"]),
        ("3", "Upload via sidebar",   "Open Cowork, drag all files into the Upload widget, click INGEST.",      C["green"]),
        ("4", "Review dashboard",     "Switch through the four tabs for today's and historical analysis.",      C["purple"]),
        ("5", "Export if needed",     "Use the dataframe download buttons (↓) for Excel export of any table.", C["orange"]),
    ]
    steps_html = f'<div style="display:flex;gap:12px;flex-wrap:wrap;margin-bottom:16px">'
    for num, title, desc, color in steps:
        steps_html += f"""
<div style="background:{C['panel']};border:1px solid {color}44;border-radius:10px;
     padding:14px;flex:1;min-width:160px">
  <div style="display:flex;align-items:center;gap:8px;margin-bottom:6px">
    <div style="background:{color};color:{C['bg']};font-weight:700;font-size:12px;
         border-radius:50%;width:22px;height:22px;display:flex;align-items:center;
         justify-content:center;flex-shrink:0">{num}</div>
    <span style="font-size:11px;font-weight:700;color:{color}">{title}</span>
  </div>
  <div style="font-size:10px;color:{C['muted']};line-height:1.6">{desc}</div>
</div>"""
    steps_html += '</div>'
    st.markdown(steps_html, unsafe_allow_html=True)

    # ── 11. Tips ──────────────────────────────────────────────────
    readme_h("11. Tips & Best Practices", color=C["text"])
    tips = [
        (C["green"],  "Neutral bias with high net delta",
         "When bias shows Neutral (no price change) but net delta is large, check the aggressor ratio — "
         "strong directional flow is absorbed by the other side. Watch for a breakout next session."),
        (C["yellow"], "Short Covering vs Long Build",
         "Short Covering (price ↑, delta ↓) means existing shorts are buying back — exhaustion rally. "
         "Long Build (price ↑, delta ↑) is fresh money entering — real momentum. "
         "Treat them very differently."),
        (C["purple"], "Iceberg count as conviction signal",
         "High iceberg counts (same price, same side, repeated prints) indicate a large player working "
         "a hidden order. Pair with block volume to assess whether they completed their position."),
        (C["orange"], "Multi-day bias streak",
         "A 3-day+ bias streak (same classification every day) signals positioning persistence. "
         "A streak break — especially after Long Build turning to Short Covering — is a reversal warning."),
        (C["red"],    "Absorption score > 50%",
         "Very high absorption at a price level means both buyers and sellers are aggressively fighting. "
         "This is a key support/resistance node — watch for price to react sharply on a breakout."),
        (C["yellow"], "POC as magnet & pivot",
         "Price gravitates toward the POC throughout the session. A close above POC = bullish handoff. "
         "A close below = bearish. If the next session opens far from yesterday's POC, expect a rotation back "
         "to test it — the POC is the fairest price the market agreed on."),
        (C["accent"], "VAH / VAL as breakout levels",
         "Value Area High and Low act as the session's bracket. Price trading outside the VA with volume "
         "signals initiative (breakout). Price returning inside the VA signals responsive activity "
         "(mean reversion). A narrow VA (POC >> 70% of volume) = highly concentrated session = strong conviction."),
        (C["purple"], "Price × Time heatmap for session structure",
         "Bright horizontal bands = prices with sustained activity throughout the day. "
         "A single bright column = a burst of activity then abandonment (initiative move). "
         "Even brightness across columns = rotational session. Use this to classify the day's character."),
    ]
    for color, title, desc in tips:
        st.markdown(f"""
<div style="background:{color}0D;border-left:3px solid {color};border-radius:0 8px 8px 0;
     padding:12px 16px;margin-bottom:10px">
  <div style="font-size:11px;font-weight:700;color:{color};margin-bottom:4px">💡 {title}</div>
  <div style="font-size:10px;color:{C['muted']};line-height:1.6">{desc}</div>
</div>""", unsafe_allow_html=True)
