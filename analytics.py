"""
TAS Flow Intelligence — Analytics Engine
Bias detection, cumulative delta, institutional flow, absorption, iceberg
"""
import pandas as pd
import numpy as np
from database import CONTRACT_MAP, MONTH_SORT


# ─── Bias logic ──────────────────────────────────────────────────

def position_bias(price_change: float, net_delta: float) -> str:
    if price_change > 0 and net_delta > 0:
        return "🟢 Long Build"
    elif price_change < 0 and net_delta < 0:
        return "🔴 Short Build"
    elif price_change > 0 and net_delta < 0:
        return "🟡 Short Covering"
    elif price_change < 0 and net_delta > 0:
        return "🟠 Long Unwinding"
    return "⚪ Neutral"


def bias_color(bias: str) -> str:
    mapping = {
        "🟢 Long Build":     "#00FF88",
        "🔴 Short Build":    "#FF4560",
        "🟡 Short Covering": "#FECA57",
        "🟠 Long Unwinding": "#FF9F43",
        "⚪ Neutral":        "#64748B",
    }
    return mapping.get(bias, "#64748B")


# ─── Cumulative delta ─────────────────────────────────────────────

def add_cumulative_delta(df: pd.DataFrame) -> pd.DataFrame:
    """Add delta and cum_delta columns to a trades DataFrame."""
    df = df.copy()
    df["delta"] = df.apply(
        lambda r: r["trade_volume"] if r["trade_type"] == 1 else -r["trade_volume"],
        axis=1,
    )
    df["cum_delta"] = df["delta"].cumsum()
    return df


# ─── Enrich summary DataFrame ─────────────────────────────────────

def enrich_summary(summary: pd.DataFrame, filter_contracts=None) -> pd.DataFrame:
    df = summary.copy()
    if filter_contracts:
        df = df[df["contract"].isin(filter_contracts)]
    df["month_name"] = df["contract"].map(lambda c: CONTRACT_MAP.get(c, c))
    df["bias"] = df.apply(
        lambda r: position_bias(r["price_change"], r["net_delta"]), axis=1
    )
    df["agg_buy_pct"] = (
        df["agg_buy_vol"] / df["buy_volume"].replace(0, np.nan) * 100
    ).fillna(0).round(1)
    df["agg_sell_pct"] = (
        df["agg_sell_vol"] / df["sell_volume"].replace(0, np.nan) * 100
    ).fillna(0).round(1)
    df["sort_key"] = df["month_name"].map(lambda m: MONTH_SORT.get(m, 999))
    df = df.sort_values("sort_key")
    return df


def latest_per_contract(summary: pd.DataFrame) -> pd.DataFrame:
    """Keep only the most recent row per contract."""
    return (
        summary.sort_values("trade_date", ascending=False)
        .groupby("contract", as_index=False)
        .first()
    )


# ─── Institutional flow detection ────────────────────────────────

def detect_flow(trades: pd.DataFrame, block_threshold: int = 100) -> dict:
    result = {}

    agg_buys  = trades[trades["agg_side"] == "ASK"]
    agg_sells = trades[trades["agg_side"] == "BID"]
    result["agg_buy_vol"]   = int(agg_buys["trade_volume"].sum())
    result["agg_sell_vol"]  = int(agg_sells["trade_volume"].sum())
    result["agg_buy_count"] = int(len(agg_buys))
    result["agg_sell_count"]= int(len(agg_sells))
    total_vol = int(trades["trade_volume"].sum())
    result["total_vol"] = total_vol

    # Aggression ratio
    result["agg_ratio"] = (
        result["agg_buy_vol"] / max(result["agg_sell_vol"], 1)
    )

    # Block trades
    blocks = trades[trades["trade_volume"] >= block_threshold].copy()
    result["block_count"]    = int(len(blocks))
    result["block_volume"]   = int(blocks["trade_volume"].sum())
    result["block_buy_vol"]  = int(blocks[blocks["trade_type"] ==  1]["trade_volume"].sum())
    result["block_sell_vol"] = int(blocks[blocks["trade_type"] == -1]["trade_volume"].sum())
    result["blocks_df"]      = blocks

    # Absorption: price levels with high two-sided contestation
    grp = (
        trades.groupby("trade_price")
        .apply(_price_level_stats, include_groups=False)
        .reset_index()
    )
    grp["absorption_score"] = grp.apply(
        lambda r: min(r["buy_vol"], r["sell_vol"]) / max(r["buy_vol"] + r["sell_vol"], 1),
        axis=1,
    )
    result["absorption_df"] = (
        grp[grp["absorption_score"] >= 0.35]
        .sort_values("absorption_score", ascending=False)
    )

    # Iceberg / repeated large trades (same price, same side, consecutive)
    t = trades.sort_values("timestamp_us").reset_index(drop=True)
    t["is_repeat"] = (
        (t["trade_volume"] >= max(10, block_threshold // 5))
        & (t["trade_price"] == t["trade_price"].shift(1))
        & (t["trade_type"]  == t["trade_type"].shift(1))
    )
    result["iceberg_count"]  = int(t["is_repeat"].sum())
    result["iceberg_volume"] = int(t.loc[t["is_repeat"], "trade_volume"].sum())

    # Large single prints
    result["top_prints"] = (
        trades.nlargest(10, "trade_volume")[
            ["timestamp_us", "trade_price", "trade_volume", "trade_type", "agg_side"]
        ].copy()
    )

    return result


def _price_level_stats(g: pd.DataFrame) -> pd.Series:
    return pd.Series({
        "buy_vol":  int(g.loc[g["trade_type"] ==  1, "trade_volume"].sum()),
        "sell_vol": int(g.loc[g["trade_type"] == -1, "trade_volume"].sum()),
        "count":    int(len(g)),
    })


# ─── Historical multi-day analytics ──────────────────────────────

def build_historical(summary: pd.DataFrame) -> pd.DataFrame:
    """Add cumulative delta and persistence columns to multi-day summary."""
    df = summary.sort_values(["contract", "trade_date"]).copy()
    df["cum_net_delta"] = df.groupby("contract")["net_delta"].cumsum()
    df["cum_volume"]    = df.groupby("contract")["total_volume"].cumsum()
    df["delta_ma3"]     = (
        df.groupby("contract")["net_delta"]
        .transform(lambda x: x.rolling(3, min_periods=1).mean())
    )
    df["bias"] = df.apply(
        lambda r: position_bias(r["price_change"], r["net_delta"]), axis=1
    )
    df["streak"] = (
        df.groupby("contract")["bias"]
        .transform(lambda x: (x != x.shift()).cumsum())
    )
    # Bias persistence: how many consecutive days same bias
    streak_len = (
        df.groupby(["contract", "streak"])
        .cumcount() + 1
    )
    df["bias_streak_days"] = streak_len
    return df


# ─── Price Factor Analysis ────────────────────────────────────────

ACTIVITY_LABELS = {
    "Block Dominated":    "🟣",
    "Absorption":         "🟡",
    "Aggressive Buying":  "🟢",
    "Aggressive Selling": "🔴",
    "Directional Buy":    "⬆️",
    "Directional Sell":   "⬇️",
    "Balanced":           "⚪",
}

ACTIVITY_COLORS = {
    "Block Dominated":    "#A78BFA",
    "Absorption":         "#FECA57",
    "Aggressive Buying":  "#00FF88",
    "Aggressive Selling": "#FF4560",
    "Directional Buy":    "#00C8FF",
    "Directional Sell":   "#FF9F43",
    "Balanced":           "#64748B",
}


def compute_price_levels(trades: pd.DataFrame, block_threshold: int = 100) -> dict:
    """
    Compute full market-profile statistics for each price level.

    Returns dict with:
        levels_df   — per-price DataFrame
        poc         — Point of Control price
        vah         — Value Area High
        val         — Value Area Low
        vwap        — session VWAP
        range_high  — session high
        range_low   — session low
        total_vol   — session total volume
        va_pct      — value area % (always 70)
    """
    if trades.empty:
        return {}

    total_vol = int(trades["trade_volume"].sum())
    vwap = float(
        (trades["trade_price"] * trades["trade_volume"]).sum() / total_vol
    ) if total_vol > 0 else float(trades["trade_price"].mean())

    rows = []
    for price, g in trades.groupby("trade_price"):
        buy_mask  = g["trade_type"] == 1
        sell_mask = g["trade_type"] == -1

        buy_vol   = int(g.loc[buy_mask,  "trade_volume"].sum())
        sell_vol  = int(g.loc[sell_mask, "trade_volume"].sum())
        vol       = buy_vol + sell_vol
        net_delta = buy_vol - sell_vol
        trade_cnt = int(len(g))
        avg_size  = round(vol / max(trade_cnt, 1), 1)

        agg_buy  = int(g.loc[g["agg_side"] == "ASK", "trade_volume"].sum())
        agg_sell = int(g.loc[g["agg_side"] == "BID", "trade_volume"].sum())

        blocks    = g[g["trade_volume"] >= block_threshold]
        blk_cnt   = int(len(blocks))
        blk_vol   = int(blocks["trade_volume"].sum())
        blk_pct   = round(blk_vol / max(vol, 1) * 100, 1)

        absorption = min(buy_vol, sell_vol) / max(vol, 1)

        # One-sidedness: how lopsided is the volume?
        directional_purity = abs(buy_vol - sell_vol) / max(vol, 1)
        agg_skew = (agg_buy - agg_sell) / max(vol, 1)

        # Activity classification (hierarchy)
        if blk_pct > 50:
            activity = "Block Dominated"
        elif absorption > 0.42:
            activity = "Absorption"
        elif directional_purity > 0.80 and net_delta > 0:
            activity = "Directional Buy"
        elif directional_purity > 0.80 and net_delta < 0:
            activity = "Directional Sell"
        elif agg_skew > 0.30:
            activity = "Aggressive Buying"
        elif agg_skew < -0.30:
            activity = "Aggressive Selling"
        else:
            activity = "Balanced"

        # First touch time
        g_sorted = g.sort_values("timestamp_us")
        first_touch = str(g_sorted["timestamp_us"].iloc[0])
        last_touch  = str(g_sorted["timestamp_us"].iloc[-1])

        rows.append(dict(
            price=float(price),
            total_vol=vol,
            buy_vol=buy_vol,
            sell_vol=sell_vol,
            net_delta=net_delta,
            trade_count=trade_cnt,
            avg_size=avg_size,
            agg_buy_vol=agg_buy,
            agg_sell_vol=agg_sell,
            absorption_score=round(absorption, 3),
            directional_purity=round(directional_purity, 3),
            block_count=blk_cnt,
            block_vol=blk_vol,
            block_pct=blk_pct,
            vol_pct=round(vol / max(total_vol, 1) * 100, 2),
            dominant_activity=activity,
            first_touch=first_touch,
            last_touch=last_touch,
        ))

    df = pd.DataFrame(rows).sort_values("price", ascending=False).reset_index(drop=True)

    # ── Value Area (70 % of volume) ──
    poc_price = float(df.loc[df["total_vol"].idxmax(), "price"])
    df_va = df.sort_values("total_vol", ascending=False)
    cumvol, va_prices = 0, []
    for _, r in df_va.iterrows():
        cumvol += r["total_vol"]
        va_prices.append(r["price"])
        if cumvol >= total_vol * 0.70:
            break
    vah = float(max(va_prices)) if va_prices else poc_price
    val = float(min(va_prices)) if va_prices else poc_price

    df["is_poc"] = df["price"] == poc_price
    df["in_va"]  = df["price"].between(val, vah)
    df["tag"]    = df.apply(
        lambda r: "◆ POC" if r["is_poc"]
        else ("▲ VAH" if r["price"] == vah
              else ("▼ VAL" if r["price"] == val
                    else ("VA" if r["in_va"] else "—"))),
        axis=1,
    )

    return dict(
        levels_df=df,
        poc=poc_price,
        vah=vah,
        val=val,
        vwap=vwap,
        range_high=float(df["price"].max()),
        range_low=float(df["price"].min()),
        total_vol=total_vol,
        va_pct=70,
    )


def price_time_matrix(trades: pd.DataFrame, bucket: str = "H") -> pd.DataFrame:
    """
    Build a price × time matrix of volume.
    bucket: pandas freq string — 'H' hourly, '30T' 30-min, etc.
    """
    t = trades.copy()
    t["ts"]     = pd.to_datetime(t["timestamp_us"], errors="coerce")
    t["bucket"] = t["ts"].dt.floor(bucket).dt.strftime("%H:%M")
    pivot = (
        t.groupby(["trade_price", "bucket"])["trade_volume"]
        .sum()
        .unstack(fill_value=0)
    )
    # Sort prices descending (high at top)
    pivot = pivot.sort_index(ascending=False)
    return pivot


def historical_price_persistence(all_trades: pd.DataFrame) -> pd.DataFrame:
    """
    Across all days/contracts: cumulative volume and day-count per price level.
    """
    if all_trades.empty:
        return pd.DataFrame()

    grp = (
        all_trades.groupby("trade_price")
        .agg(
            total_vol=("trade_volume", "sum"),
            trade_count=("trade_volume", "count"),
            days_active=("trade_date", "nunique"),
            contracts=("contract", "nunique"),
            buy_vol=("trade_volume",
                     lambda x: x[all_trades.loc[x.index, "trade_type"] == 1].sum()),
            sell_vol=("trade_volume",
                      lambda x: x[all_trades.loc[x.index, "trade_type"] == -1].sum()),
        )
        .reset_index()
        .sort_values("total_vol", ascending=False)
    )
    grand = grp["total_vol"].sum()
    grp["vol_pct"]   = (grp["total_vol"] / max(grand, 1) * 100).round(2)
    grp["net_delta"] = grp["buy_vol"] - grp["sell_vol"]
    return grp
