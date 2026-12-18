"""Statement analysis on annual statements: margins, returns, leverage, liquidity, efficiency, growth,
accruals and the Piotroski F-score. Ratios that need a market value (yields, Altman Z) are in dataset.py,
because they depend on the price at the date the statement became public."""

import numpy as np
import pandas as pd

ALIASES = {
    "revenue": ["TotalRevenue", "OperatingRevenue"],
    "gross_profit": ["GrossProfit"],
    "op_income": ["OperatingIncome", "EBIT"],
    "ebit": ["EBIT", "OperatingIncome"],
    "net_income": ["NetIncomeCommonStockholders", "NetIncome", "NetIncomeContinuousOperations"],
    "interest_expense": ["InterestExpense", "InterestExpenseNonOperating"],
    "eps": ["DilutedEPS", "BasicEPS"],
    "total_assets": ["TotalAssets"],
    "current_assets": ["CurrentAssets"],
    "current_liabilities": ["CurrentLiabilities"],
    "total_liabilities": ["TotalLiabilitiesNetMinorityInterest"],
    "equity": ["StockholdersEquity", "CommonStockEquity", "TotalEquityGrossMinorityInterest"],
    "retained_earnings": ["RetainedEarnings"],
    "total_debt": ["TotalDebt"],
    "long_term_debt": ["LongTermDebt", "LongTermDebtAndCapitalLeaseObligation"],
    "cash": ["CashAndCashEquivalents", "CashCashEquivalentsAndShortTermInvestments"],
    "shares": ["OrdinarySharesNumber", "ShareIssued", "DilutedAverageShares"],
    "cfo": ["OperatingCashFlow", "CashFlowFromContinuingOperatingActivities"],
    "capex": ["CapitalExpenditure"],
    "fcf": ["FreeCashFlow"],
    "dividends": ["CashDividendsPaid", "CommonStockDividendPaid"],
    "buyback": ["RepurchaseOfCapitalStock", "CommonStockPayments"],
}

# Statement features used by the model (market-value features are added in dataset.py)
FEATURES = ["gross_margin", "op_margin", "net_margin", "roa", "roe", "cfo_to_assets", "fcf_margin", "accruals",
            "debt_to_equity", "debt_to_assets", "current_ratio", "interest_cover", "asset_turnover",
            "rev_growth", "ni_growth", "eps_growth", "asset_growth", "gm_change", "share_change", "f_score"]
# +1: higher is better, -1: lower is better (used for plain-language strengths / weaknesses)
GOOD_DIRECTION = {"accruals": -1, "debt_to_equity": -1, "debt_to_assets": -1, "asset_growth": -1, "share_change": -1}


def wide_annual(long: pd.DataFrame) -> pd.DataFrame:
    """Long archive -> one row per (symbol, period_end) with canonical columns."""
    a = long[long["freq"] == "A"]
    raw = a.pivot_table(index=["symbol", "period_end"], columns="item", values="value", aggfunc="last")
    out = pd.DataFrame(index=raw.index)
    for name, keys in ALIASES.items():
        col = pd.Series(np.nan, index=raw.index)
        for k in keys:
            if k in raw:
                col = col.fillna(raw[k])
        out[name] = col
    if "fcf" in out:
        out["fcf"] = out["fcf"].fillna(out["cfo"] + out["capex"])
    out = out.reset_index()
    out["period_end"] = pd.to_datetime(out["period_end"])
    return out.sort_values(["symbol", "period_end"], ignore_index=True)


def div(a, b, positive=True):
    a, b = pd.to_numeric(a), pd.to_numeric(b)
    bad = (b <= 0) if positive else (b == 0)
    return (a / b).where(~bad & b.notna())


def compute_ratios(w: pd.DataFrame) -> pd.DataFrame:
    w = w.sort_values(["symbol", "period_end"]).reset_index(drop=True)
    prev = w.groupby("symbol").shift(1)
    gap = (w["period_end"] - prev["period_end"]).dt.days
    prev = prev.where(gap.between(300, 430), axis=0)  # only a true prior fiscal year counts
    avg_ta = pd.concat([w["total_assets"], prev["total_assets"]], axis=1).mean(axis=1)

    r = w[["symbol", "period_end"]].copy()
    r["gross_margin"] = div(w["gross_profit"], w["revenue"])
    r["op_margin"] = div(w["op_income"], w["revenue"])
    r["net_margin"] = div(w["net_income"], w["revenue"])
    r["roa"] = div(w["net_income"], avg_ta)
    r["roe"] = div(w["net_income"], w["equity"])
    r["cfo_to_assets"] = div(w["cfo"], avg_ta)
    r["fcf_margin"] = div(w["fcf"], w["revenue"])
    r["accruals"] = div(w["net_income"] - w["cfo"], avg_ta)
    r["debt_to_equity"] = div(w["total_debt"], w["equity"])
    r["debt_to_assets"] = div(w["total_debt"], w["total_assets"])
    r["current_ratio"] = div(w["current_assets"], w["current_liabilities"])
    r["interest_cover"] = div(w["ebit"], w["interest_expense"].abs())
    r["asset_turnover"] = div(w["revenue"], avg_ta)

    r["rev_growth"] = div(w["revenue"], prev["revenue"]) - 1
    r["ni_growth"] = div(w["net_income"] - prev["net_income"], prev["net_income"].abs())
    r["eps_growth"] = div(w["eps"] - prev["eps"], prev["eps"].abs())
    r["asset_growth"] = div(w["total_assets"], prev["total_assets"]) - 1
    p_gm = div(prev["gross_profit"], prev["revenue"])
    r["gm_change"] = r["gross_margin"] - p_gm
    r["share_change"] = div(w["shares"], prev["shares"]) - 1

    # Piotroski F-score (0-9). A test whose inputs are missing scores 0; f_tests says how many could be run.
    p_ta2 = prev["total_assets"]  # beginning-of-year assets
    roa_b = div(w["net_income"], p_ta2)
    roa_prev = div(prev["net_income"], prev["total_assets"])
    lev = div(w["long_term_debt"].fillna(0), w["total_assets"])
    lev_prev = div(prev["long_term_debt"].fillna(0), prev["total_assets"])
    cr_prev = div(prev["current_assets"], prev["current_liabilities"])
    at_prev = div(prev["revenue"], prev["total_assets"])
    at_now = div(w["revenue"], w["total_assets"])
    tests = pd.DataFrame({
        "f_roa": roa_b > 0,
        "f_cfo": w["cfo"] > 0,
        "f_droa": roa_b > roa_prev,
        "f_accrual": w["cfo"] > w["net_income"],
        "f_dlever": lev < lev_prev,
        "f_dliquid": r["current_ratio"] > cr_prev,
        "f_noissue": w["shares"] <= prev["shares"],
        "f_dmargin": r["gm_change"] > 0,
        "f_dturn": at_now > at_prev,
    })
    valid = pd.DataFrame({
        "f_roa": roa_b.notna(), "f_cfo": w["cfo"].notna(), "f_droa": roa_b.notna() & roa_prev.notna(),
        "f_accrual": w["cfo"].notna() & w["net_income"].notna(), "f_dlever": lev.notna() & lev_prev.notna(),
        "f_dliquid": r["current_ratio"].notna() & cr_prev.notna(),
        "f_noissue": w["shares"].notna() & prev["shares"].notna(), "f_dmargin": r["gm_change"].notna(),
        "f_dturn": at_now.notna() & at_prev.notna(),
    })
    r["f_score"] = (tests & valid).sum(axis=1).astype(float)
    r["f_tests"] = valid.sum(axis=1)
    r.loc[r["f_tests"] < 5, "f_score"] = np.nan

    keep = ["revenue", "net_income", "eps", "total_assets", "total_liabilities", "equity", "total_debt", "cash",
            "cfo", "fcf", "dividends", "buyback", "shares", "ebit", "current_assets", "current_liabilities",
            "retained_earnings"]
    return pd.concat([r, w[keep]], axis=1).replace([np.inf, -np.inf], np.nan)
