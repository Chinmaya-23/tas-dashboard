"""
TAS Flow Intelligence — Database Layer
SQLite ingestion, deduplication, daily summary computation
"""
import sqlite3
import re
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path

DB_PATH = "tas_database.db"

CONTRACT_MAP = {
    "K26": "May26", "M26": "Jun26", "N26": "Jul26",  "Q26": "Aug26",
    "U26": "Sep26", "V26": "Oct26", "X26": "Nov26",  "Z26": "Dec26",
    "F26": "Jan26", "G26": "Feb26", "H26": "Mar26",  "J26": "Apr26",
    "K27": "May27", "M27": "Jun27", "N27": "Jul27",  "Q27": "Aug27",
    "U27": "Sep27", "V27": "Oct27", "X27": "Nov27",  "Z27": "Dec27",
    "F27": "Jan27", "G27": "Feb27", "H27": "Mar27",  "J27": "Apr27",
}

MONTH_SORT = {v: i for i, v in enumerate(CONTRACT_MAP.values())}

BLOCK_DEFAULT = 100


def get_connection():
    return sqlite3.connect(DB_PATH)


def init_db():
    conn = get_connection()
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS trades (
        id                INTEGER PRIMARY KEY AUTOINCREMENT,
        product           TEXT,
        contract          TEXT,
        trade_date        TEXT,
        timestamp_us      TEXT,
        bid_size          INTEGER,
        best_bid          REAL,
        best_ask          REAL,
        ask_size          INTEGER,
        trade_price       REAL,
        trade_volume      INTEGER,
        buyer_id          INTEGER,
        seller_id         INTEGER,
        oi                INTEGER,
        trade_type        INTEGER,
        qualifiers        TEXT,
        agg_side          TEXT,
        UNIQUE(contract, trade_date, timestamp_us, trade_price, trade_volume, trade_type)
    )""")

    c.execute("""
    CREATE TABLE IF NOT EXISTS daily_summary (
        contract      TEXT,
        trade_date    TEXT,
        buy_volume    INTEGER,
        sell_volume   INTEGER,
        total_volume  INTEGER,
        net_delta     INTEGER,
        vwap          REAL,
        open_price    REAL,
        close_price   REAL,
        high_price    REAL,
        low_price     REAL,
        price_change  REAL,
        oi_open       INTEGER,
        oi_close      INTEGER,
        oi_change     INTEGER,
        agg_buy_vol   INTEGER,
        agg_sell_vol  INTEGER,
        block_count   INTEGER,
        block_volume  INTEGER,
        PRIMARY KEY (contract, trade_date)
    )""")

    # Indexes for fast lookups
    c.execute("CREATE INDEX IF NOT EXISTS idx_trades_contract_date ON trades(contract, trade_date)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_summary_contract ON daily_summary(contract)")
    conn.commit()
    conn.close()


def parse_filename(filename: str):
    """Extract contract code + date from QH_TAS_S1RFF{CONTRACT}_{YYYYMMDD}.xlsx"""
    m = re.search(r"S1RFF([A-Z]\d{2})_(\d{8})", filename)
    if m:
        contract_code = m.group(1)
        trade_date = datetime.strptime(m.group(2), "%Y%m%d").date()
        return contract_code, trade_date
    return None, None


def _parse_agg_side_from_qualifiers(qualifiers) -> str:
    """
    Primary method: parse aggressor from the Qualifiers string.
    BID in qualifier → seller is aggressor (hits bid) → 'BID'
    ASK in qualifier → buyer is aggressor (lifts offer) → 'ASK'
    """
    if pd.isna(qualifiers):
        return "NEUTRAL"
    qs = str(qualifiers)
    if '"BID' in qs or 'BID  ' in qs:
        return "BID"
    if '"ASK' in qs or 'ASK  ' in qs:
        return "ASK"
    return "NEUTRAL"


def _infer_agg_side_from_price(trade_price: float, best_bid: float,
                                best_ask: float, trade_type: int) -> str:
    """
    Fallback when Qualifiers column is absent.
    Trade at ask price → buyer lifted offer → 'ASK' (aggressive buy).
    Trade at bid price → seller hit bid    → 'BID' (aggressive sell).
    Between spread or Trade.Type disambiguates.
    """
    tol = 1e-9
    if abs(trade_price - best_ask) < tol:
        return "ASK"
    if abs(trade_price - best_bid) < tol:
        return "BID"
    # Price between spread: use Trade.Type as secondary signal
    if trade_type == 1:
        return "ASK"
    if trade_type == -1:
        return "BID"
    return "NEUTRAL"


def ingest_file(file_obj) -> tuple[bool, str]:
    """Ingest a single TAS Excel file. Returns (success, message)."""
    filename = getattr(file_obj, "name", str(file_obj))
    contract_code, trade_date = parse_filename(filename)
    if not contract_code:
        return False, f"Cannot parse contract/date from filename: {filename}"

    try:
        df = pd.read_excel(file_obj, engine="openpyxl")
    except Exception as e:
        return False, f"Error reading file: {e}"

    # Core required columns — Qualifiers is optional
    required = {"Product", "Timestamp_us", "Bid.Size", "Best.Bid", "Best.Ask",
                "Ask.Size", "Trade.Price", "Trade.Volume", "Buyer.ID", "Seller.ID",
                "OI", "Trade.Type"}
    missing = required - set(df.columns)
    if missing:
        return False, f"Missing required columns: {missing}"

    df["contract"]   = contract_code
    df["trade_date"] = str(trade_date)
    df["Timestamp_us"] = df["Timestamp_us"].astype(str)

    has_qualifiers = "Qualifiers" in df.columns

    if has_qualifiers:
        df["agg_side"] = df["Qualifiers"].apply(_parse_agg_side_from_qualifiers)
    else:
        # Infer from trade price vs bid/ask
        df["agg_side"] = df.apply(
            lambda r: _infer_agg_side_from_price(
                r["Trade.Price"], r["Best.Bid"], r["Best.Ask"], r["Trade.Type"]
            ),
            axis=1,
        )

    conn = get_connection()
    inserted = 0
    for _, row in df.iterrows():
        qual_val = str(row["Qualifiers"]) if has_qualifiers else None
        try:
            conn.execute("""
            INSERT OR IGNORE INTO trades
            (product, contract, trade_date, timestamp_us, bid_size, best_bid,
             best_ask, ask_size, trade_price, trade_volume, buyer_id, seller_id,
             oi, trade_type, qualifiers, agg_side)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                str(row["Product"]), contract_code, str(trade_date),
                str(row["Timestamp_us"]),
                int(row["Bid.Size"]),   float(row["Best.Bid"]),
                float(row["Best.Ask"]), int(row["Ask.Size"]),
                float(row["Trade.Price"]), int(row["Trade.Volume"]),
                int(row["Buyer.ID"]),   int(row["Seller.ID"]),
                int(row["OI"]),         int(row["Trade.Type"]),
                qual_val, str(row["agg_side"]),
            ))
            inserted += 1
        except Exception:
            pass

    conn.commit()
    _rebuild_daily_summary(conn, contract_code, str(trade_date))
    conn.close()

    month_label = CONTRACT_MAP.get(contract_code, contract_code)
    return True, f"Ingested {inserted} trades → {month_label} ({contract_code})  |  {trade_date}"


def _rebuild_daily_summary(conn, contract: str, trade_date: str):
    df = pd.read_sql(
        "SELECT * FROM trades WHERE contract=? AND trade_date=?",
        conn, params=(contract, trade_date)
    )
    if df.empty:
        return

    buy_mask  = df["trade_type"] == 1
    sell_mask = df["trade_type"] == -1

    buy_vol   = int(df.loc[buy_mask,  "trade_volume"].sum())
    sell_vol  = int(df.loc[sell_mask, "trade_volume"].sum())
    total_vol = buy_vol + sell_vol
    net_delta = buy_vol - sell_vol

    weighted = (df["trade_price"] * df["trade_volume"]).sum()
    vwap = float(weighted / total_vol) if total_vol > 0 else float(df["trade_price"].mean())

    open_px  = float(df["trade_price"].iloc[0])
    close_px = float(df["trade_price"].iloc[-1])
    high_px  = float(df["trade_price"].max())
    low_px   = float(df["trade_price"].min())
    px_chg   = close_px - open_px

    oi_open  = int(df["oi"].iloc[0])
    oi_close = int(df["oi"].iloc[-1])
    oi_chg   = oi_close - oi_open

    agg_buy_vol  = int(df.loc[df["agg_side"] == "ASK", "trade_volume"].sum())
    agg_sell_vol = int(df.loc[df["agg_side"] == "BID", "trade_volume"].sum())

    blocks       = df[df["trade_volume"] >= BLOCK_DEFAULT]
    block_count  = int(len(blocks))
    block_volume = int(blocks["trade_volume"].sum())

    conn.execute("""
    INSERT OR REPLACE INTO daily_summary VALUES
    (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
    (contract, trade_date, buy_vol, sell_vol, total_vol, net_delta, vwap,
     open_px, close_px, high_px, low_px, px_chg,
     oi_open, oi_close, oi_chg,
     agg_buy_vol, agg_sell_vol, block_count, block_volume))
    conn.commit()


# ─── Query helpers ───────────────────────────────────────────────

def get_summary_all() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql(
        "SELECT * FROM daily_summary ORDER BY trade_date DESC, contract",
        conn
    )
    conn.close()
    return df


def get_trades(contract=None, trade_date=None) -> pd.DataFrame:
    conn = get_connection()
    q = "SELECT * FROM trades WHERE 1=1"
    params = []
    if contract:
        q += " AND contract=?";  params.append(contract)
    if trade_date:
        q += " AND trade_date=?"; params.append(str(trade_date))
    q += " ORDER BY timestamp_us"
    df = pd.read_sql(q, conn, params=params)
    conn.close()
    return df


def get_contracts() -> list[str]:
    conn = get_connection()
    df = pd.read_sql("SELECT DISTINCT contract FROM daily_summary", conn)
    conn.close()
    return sorted(df["contract"].tolist())


def get_dates() -> list[str]:
    conn = get_connection()
    df = pd.read_sql(
        "SELECT DISTINCT trade_date FROM daily_summary ORDER BY trade_date DESC", conn
    )
    conn.close()
    return df["trade_date"].tolist()


def get_db_stats() -> dict:
    conn = get_connection()
    c = conn.cursor()
    total_trades = c.execute("SELECT COUNT(*) FROM trades").fetchone()[0]
    total_days   = c.execute("SELECT COUNT(DISTINCT trade_date) FROM trades").fetchone()[0]
    contracts    = c.execute("SELECT COUNT(DISTINCT contract) FROM trades").fetchone()[0]
    conn.close()
    return {"total_trades": total_trades, "total_days": total_days, "contracts": contracts}
