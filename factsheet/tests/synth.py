"""Synthetic statements and prices with a planted signal: high-ROA companies beat the index after publishing."""

import numpy as np
import pandas as pd

YEARS = [2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]


def make(n=120, seed=0, signal=5.0):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2018-06-01", "2026-12-11")
    stocks, lines, closes = [], [], {}
    for k in range(n):
        sym = f"S{k:03d}" if k % 3 else f"T{k:03d}.BK"
        m = "TH" if sym.endswith(".BK") else "US"
        stocks.append({"s": sym, "n": f"Co {k}", "sec": "Industrials" if k % 5 else "Financials", "m": m})
        ta, rev, shares = 1000.0, 800.0, 100.0
        drift = pd.Series(0.0, index=dates)
        for y in YEARS:
            roa = rng.normal(0.06, 0.05)
            ta *= 1 + rng.normal(0.05, 0.05)
            rev *= 1 + rng.normal(0.05, 0.08)
            ni = roa * ta
            vals = {"TotalRevenue": rev, "GrossProfit": rev * rng.uniform(0.2, 0.5), "OperatingIncome": ni * 1.3,
                    "EBIT": ni * 1.4, "NetIncome": ni, "InterestExpense": 5.0, "DilutedEPS": ni / shares,
                    "TotalAssets": ta, "CurrentAssets": ta * 0.4, "CurrentLiabilities": ta * rng.uniform(0.15, 0.4),
                    "TotalLiabilitiesNetMinorityInterest": ta * 0.5, "StockholdersEquity": ta * 0.5,
                    "RetainedEarnings": ta * 0.2, "TotalDebt": ta * rng.uniform(0.1, 0.4), "LongTermDebt": ta * 0.2,
                    "OrdinarySharesNumber": shares, "OperatingCashFlow": ni * rng.uniform(0.6, 1.6),
                    "CapitalExpenditure": -ta * 0.03, "CashDividendsPaid": -ni * 0.3}
            pe = f"{y}-12-31"
            lines += [{"symbol": sym, "freq": "A", "period_end": pe, "item": i, "value": v} for i, v in vals.items()]
            start = pd.Timestamp(pe) + pd.Timedelta(days=120)
            drift[(dates >= start) & (dates < start + pd.Timedelta(days=365))] = signal * (roa - 0.06) / 252
        r = rng.normal(0.0003, 0.015, len(dates)) + drift.to_numpy()
        closes[sym] = pd.Series(50 * np.exp(np.cumsum(r)), index=dates)
    prices = {}
    for m in ("US", "TH"):
        c = pd.DataFrame({s["s"]: closes[s["s"]] for s in stocks if s["m"] == m})
        idx = 1000 * (1 + c.pct_change().mean(axis=1).fillna(0)).cumprod()
        prices[m] = (c, idx)
    return pd.DataFrame(lines), pd.DataFrame(stocks), prices
