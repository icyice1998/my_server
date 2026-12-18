"""Join statement ratios with prices from ../market/data to get point-in-time rows.

For a fiscal year ending on day E, the statement is treated as public on T = E + LAG_DAYS. Every feature uses
prices up to T; the label is whether the stock beat its market index from T to T + HORIZON_DAYS.
The latest statement of each stock is also scored "today" (T = last price date) for the factsheet.
"""

import json
import os

import numpy as np
import pandas as pd

from .ratios import FEATURES as STATEMENT_FEATURES

LAG_DAYS = 120          # annual reports: SEC 10-K 60-90 days, SET 3 months; 120 keeps a margin
HORIZON_DAYS = 365
MARKET_FEATURES = ["earnings_yield", "book_to_market", "sales_yield", "fcf_yield", "div_yield", "altman_z",
                   "mom_12m", "mom_6m"]
FEATURES = STATEMENT_FEATURES + MARKET_FEATURES
FINANCIAL_SECTORS = {"Financials", "Financial Services", "Real Estate"}


def load_panel(path: str):
    with open(path, encoding="utf-8") as f:
        p = json.load(f)
    dates = pd.Timestamp(p["d0"]) + pd.to_timedelta(np.cumsum(p["dt"]), unit="D")
    closes = pd.DataFrame(np.array(p["c"], dtype=float).T, index=dates, columns=p["s"])
    index = pd.Series(np.array(p["index"]["c"], dtype=float), index=dates)
    return closes, index


def load_prices(market_data: str) -> dict:
    out = {}
    for m in ("US", "TH"):
        path = os.path.join(market_data, f"panel_{m}.json")
        if os.path.exists(path):
            out[m] = load_panel(path)
    return out


def _asof(s: pd.Series, when) -> np.ndarray:
    s = s.dropna()
    if s.empty:
        return np.full(len(when), np.nan)
    v = s.reindex(s.index.union(when)).ffill().reindex(when).to_numpy(dtype=float, copy=True)
    v[np.asarray(when) < s.index[0]] = np.nan
    return v


def build_rows(ratios: pd.DataFrame, stocks: pd.DataFrame, profiles: pd.DataFrame, prices: dict) -> pd.DataFrame:
    """Return training rows (one per symbol and fiscal year) and today's rows (is_latest=True)."""
    info = stocks.set_index("s")
    prof = profiles.set_index("symbol") if len(profiles) else pd.DataFrame()
    parts = []
    for sym, g in ratios.groupby("symbol"):
        if sym not in info.index or info.at[sym, "m"] not in prices:
            continue
        m = info.at[sym, "m"]
        closes, idx = prices[m]
        if sym not in closes:
            continue
        px = closes[sym]
        last = closes.index[-1]
        p_now = px.dropna().iloc[-1] if px.notna().any() else np.nan
        mcap_now = prof.at[sym, "market_cap"] if sym in prof.index and "market_cap" in prof else np.nan
        if not (mcap_now == mcap_now and mcap_now):
            mcap_now = g["shares"].dropna().iloc[-1] * p_now if g["shares"].notna().any() else np.nan

        hist = g.assign(avail=g["period_end"] + pd.Timedelta(days=LAG_DAYS), is_latest=False)
        hist = hist[hist["avail"] <= last]
        latest = g.tail(1).assign(avail=last, is_latest=True)
        rows = pd.concat([hist, latest], ignore_index=True)
        t = pd.DatetimeIndex(rows["avail"])
        p_t = _asof(px, t)
        i_t = _asof(idx, t)
        exit_t = t + pd.Timedelta(days=HORIZON_DAYS)
        p_x, i_x = _asof(px, exit_t), _asof(idx, exit_t)
        ok_exit = (exit_t <= last) & ~rows["is_latest"].to_numpy()
        rows["fwd_return"] = np.where(ok_exit, p_x / p_t - 1, np.nan)
        rows["fwd_excess"] = np.where(ok_exit, (p_x / p_t) - (i_x / i_t), np.nan)
        rows["label"] = np.where(np.isfinite(rows["fwd_excess"]), (rows["fwd_excess"] > 0).astype(float), np.nan)
        rows["mom_12m"] = p_t / _asof(px, t - pd.Timedelta(days=365)) - 1
        rows["mom_6m"] = p_t / _asof(px, t - pd.Timedelta(days=182)) - 1

        # market value at T: today's market cap scaled by the adjusted price move (assumes a stable share count)
        mcap = mcap_now * p_t / p_now
        rows["market_cap"] = mcap
        rows["price"] = p_t
        pos = lambda x: x.where(mcap > 0)
        rows["earnings_yield"] = pos(rows["net_income"] / mcap)
        rows["book_to_market"] = pos(rows["equity"] / mcap)
        rows["sales_yield"] = pos(rows["revenue"] / mcap)
        rows["fcf_yield"] = pos(rows["fcf"] / mcap)
        rows["div_yield"] = pos(-rows["dividends"].fillna(0) / mcap)
        ta = rows["total_assets"].where(rows["total_assets"] > 0)
        z = (1.2 * (rows["current_assets"] - rows["current_liabilities"]) / ta + 1.4 * rows["retained_earnings"] / ta
             + 3.3 * rows["ebit"] / ta + 0.6 * mcap / rows["total_liabilities"].where(rows["total_liabilities"] > 0)
             + 1.0 * rows["revenue"] / ta)
        rows["altman_z"] = np.nan if info.at[sym, "sec"] in FINANCIAL_SECTORS else z
        rows["market"], rows["sector"], rows["name"] = m, info.at[sym, "sec"], info.at[sym, "n"]
        parts.append(rows)
    if not parts:
        return pd.DataFrame()
    df = pd.concat(parts, ignore_index=True).replace([np.inf, -np.inf], np.nan)
    df["cohort"] = np.where(df["is_latest"], "latest", pd.DatetimeIndex(df["avail"]).year.astype(str))
    return add_ranks(df)


def add_ranks(df: pd.DataFrame) -> pd.DataFrame:
    """Percentile rank of every feature within (market, cohort): removes currency, level and year effects."""
    g = df.groupby(["market", "cohort"])
    for f in FEATURES:
        df["r_" + f] = g[f].rank(pct=True)
    return df
