"""Download annual and quarterly statements plus a small price profile per stock from Yahoo (yfinance).

Statements come back in long format: symbol, freq (A/Q), period_end, item, value. Item names are Yahoo's
raw keys (TotalRevenue, NetIncome, ...); ratios.py maps them to canonical names.
"""

import logging
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

log = logging.getLogger(__name__)
LONG_COLS = ["symbol", "freq", "period_end", "item", "value"]
STATEMENTS = ("get_income_stmt", "get_balance_sheet", "get_cashflow")
FREQS = {"A": "yearly", "Q": "quarterly"}


def to_long(df: pd.DataFrame, symbol: str, freq: str) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame(columns=LONG_COLS)
    d = df.copy()
    d.columns = [pd.Timestamp(c).strftime("%Y-%m-%d") for c in d.columns]
    d.index = d.index.astype(str)
    long = d.rename_axis("item").reset_index().melt(id_vars="item", var_name="period_end", value_name="value")
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    long = long.dropna(subset=["value"]).assign(symbol=symbol, freq=freq)
    return long[LONG_COLS]


def _retry(fn, retries=3, pause=2.0):
    for k in range(retries):
        try:
            return fn()
        except Exception as e:  # network / rate limit
            if k == retries - 1:
                log.warning("giving up: %s", e)
                return None
            time.sleep(pause * 2 ** k)


def _fast(fi, *keys):
    for k in keys:
        try:
            v = fi[k]
            if v is not None:
                return v
        except Exception:
            pass
    return None


def fetch_symbol(symbol: str, freqs=("A", "Q")):
    import yfinance as yf
    t = yf.Ticker(symbol)
    frames = []
    for f in freqs:
        for meth in STATEMENTS:
            df = _retry(lambda: getattr(t, meth)(pretty=False, freq=FREQS[f]))
            frames.append(to_long(df, symbol, f))
    fi = _retry(lambda: t.fast_info)
    profile = {"symbol": symbol, "price": None, "market_cap": None, "shares": None, "currency": None}
    if fi is not None:
        profile.update(price=_fast(fi, "lastPrice", "last_price"), market_cap=_fast(fi, "marketCap", "market_cap"),
                       shares=_fast(fi, "shares"), currency=_fast(fi, "currency"))
    frames = [x for x in frames if len(x)]
    return (pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=LONG_COLS)), profile


def fetch_all(symbols: list, workers: int = 4, freqs=("A", "Q")):
    stmts, profiles, done = [], [], 0
    with ThreadPoolExecutor(workers) as ex:
        for s, (long, prof) in zip(symbols, ex.map(lambda s: fetch_symbol(s, freqs), symbols)):
            done += 1
            stmts.append(long)
            profiles.append(prof)
            if not len(long):
                log.warning("%s: no statements", s)
            if done % 50 == 0:
                log.info("fetched %d/%d", done, len(symbols))
    stmts = [x for x in stmts if len(x)]
    return (pd.concat(stmts, ignore_index=True) if stmts else pd.DataFrame(columns=LONG_COLS)), pd.DataFrame(profiles)
