"""Turn scored rows into the factsheet table, the run report (markdown) and CMD-style text factsheets."""

import json
import math

import numpy as np
import pandas as pd

from .dataset import FINANCIAL_SECTORS

COLUMNS = ["symbol", "name", "market", "sector", "fy_end", "price", "market_cap", "revenue", "net_income",
           "rev_growth", "ni_growth", "gross_margin", "op_margin", "net_margin", "roa", "roe", "fcf_margin",
           "debt_to_equity", "current_ratio", "interest_cover", "accruals", "f_score", "altman_z", "altman_zone",
           "pe", "pb", "earnings_yield", "fcf_yield", "div_yield", "mom_12m", "ml_prob", "ml_pct", "ml_decile",
           "model_drivers", "strengths", "weaknesses", "flags"]


def flags(r) -> str:
    out = []
    fin = r["sector"] in FINANCIAL_SECTORS
    if r["f_score"] >= 7: out.append("strong F-score")
    if r["f_score"] <= 2: out.append("weak F-score")
    if not fin and r["altman_z"] < 1.81: out.append("Altman distress zone")
    if r["accruals"] > 0.10: out.append("high accruals")
    if r["cfo"] < 0: out.append("negative operating cash flow")
    if r["share_change"] > 0.05: out.append("dilution >5%")
    if not fin and r["interest_cover"] < 1.5: out.append("low interest cover")
    if not fin and r["debt_to_equity"] > 2: out.append("high leverage")
    if r["equity"] <= 0: out.append("negative equity")
    if r["net_income"] < 0: out.append("loss-making")
    return "; ".join(out)


def build_table(latest: pd.DataFrame) -> pd.DataFrame:
    d = latest.rename(columns={"period_end": "fy_end"}).copy()
    d["fy_end"] = pd.to_datetime(d["fy_end"]).dt.strftime("%Y-%m-%d")
    d["pe"] = np.where(d["earnings_yield"] > 0, 1 / d["earnings_yield"], np.nan)
    d["pb"] = np.where(d["book_to_market"] > 0, 1 / d["book_to_market"], np.nan)
    d["altman_zone"] = np.select([d["sector"].isin(FINANCIAL_SECTORS) | d["altman_z"].isna(), d["altman_z"] > 2.99,
                                  d["altman_z"] >= 1.81], ["n/a", "safe", "grey"], "distress")
    d["flags"] = [flags(r) for _, r in d.iterrows()]
    return d[COLUMNS].sort_values(["market", "ml_prob"], ascending=[True, False], ignore_index=True)


def _fmt(v, kind="num"):
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return "-"
    if kind == "pct":
        return f"{v * 100:+.1f}%" if abs(v) < 100 else "n/m"
    if kind == "x":
        return f"{v:.2f}"
    if kind == "big":
        for div, suf in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
            if abs(v) >= div:
                return f"{v / div:.2f}{suf}"
        return f"{v:,.0f}"
    return f"{v:,.2f}"


def text_factsheet(r: dict) -> str:
    rows = [
        ("Profile", [("Market / sector", f"{r['market']} / {r['sector']}"), ("Fiscal year end", r["fy_end"]),
                     ("Price", _fmt(r["price"])), ("Market cap", _fmt(r["market_cap"], "big"))]),
        ("Size and growth", [("Revenue", _fmt(r["revenue"], "big")), ("Net income", _fmt(r["net_income"], "big")),
                             ("Revenue growth", _fmt(r["rev_growth"], "pct")), ("Net income growth", _fmt(r["ni_growth"], "pct"))]),
        ("Profitability", [("Gross margin", _fmt(r["gross_margin"], "pct")), ("Operating margin", _fmt(r["op_margin"], "pct")),
                           ("Net margin", _fmt(r["net_margin"], "pct")), ("ROA", _fmt(r["roa"], "pct")),
                           ("ROE", _fmt(r["roe"], "pct")), ("FCF margin", _fmt(r["fcf_margin"], "pct"))]),
        ("Balance sheet", [("Debt / equity", _fmt(r["debt_to_equity"], "x")), ("Current ratio", _fmt(r["current_ratio"], "x")),
                           ("Interest cover", _fmt(r["interest_cover"], "x")), ("Accruals / assets", _fmt(r["accruals"], "pct"))]),
        ("Scores", [("Piotroski F", f"{r['f_score']:.0f} / 9" if r["f_score"] == r["f_score"] else "-"),
                    ("Altman Z", f"{_fmt(r['altman_z'], 'x')} ({r['altman_zone']})")]),
        ("Valuation", [("P/E", _fmt(r["pe"], "x")), ("P/B", _fmt(r["pb"], "x")), ("FCF yield", _fmt(r["fcf_yield"], "pct")),
                       ("Dividend yield", _fmt(r["div_yield"], "pct")), ("12-month price change", _fmt(r["mom_12m"], "pct"))]),
        ("ML model", [("P(beat index, 12m)", _fmt(r["ml_prob"], "x")), ("Rank in market", f"decile {r['ml_decile']} of 10"),
                      ("Model drivers", r["model_drivers"] or "-")]),
        ("Reading", [("Strengths", r["strengths"] or "-"), ("Weaknesses", r["weaknesses"] or "-"), ("Flags", r["flags"] or "none")]),
    ]
    w = 76
    out = ["+" + "-" * w + "+", f"| {(r['symbol'] + '  ' + str(r['name']))[:w - 2]:<{w - 2}} |", "+" + "-" * w + "+"]
    for sec, items in rows:
        out.append(f"| {sec.upper():<{w - 2}} |")
        for k, v in items:
            out.append(f"|   {k:<24}{str(v)[:w - 28]:<{w - 28}} |")
        out.append("+" + "-" * w + "+")
    return "\n".join(out)


def report_md(res: dict, table: pd.DataFrame, run_date: str) -> str:
    L = [f"# Factsheet ML report, {run_date}", ""]
    if res.get("status") != "ok":
        L += [f"Model not trained: {res.get('status')} ({res.get('n_labelled', 0)} labelled rows, cohorts "
              f"{res.get('cohorts')}). Factsheets still use the statement analysis; ML columns use a model fitted on "
              "whatever is labelled.", ""]
    else:
        b = res["models"][res["chosen"]]
        L += [f"Verdict: {res['verdict']}.", "",
              f"Target: beats its market index over the 12 months after the annual statement is public "
              f"(fiscal year end + 120 days). Train cohorts {', '.join(res['train_cohorts'])} ({res['n_train']} rows), "
              f"unseen test cohort {res['test_cohort']} ({res['n_test']} rows). Chosen on validation: {res['chosen']}.", "",
              "```", f"{'Model / baseline':<22}{'Test AUC':>9}{'95% CI':>16}{'Top-20% excess':>16}{'All excess':>12}{'Top hit':>9}{'Base':>7}"]
        for name, m in list(res["models"].items()) + list(res["baselines"].items()):
            ci = f"{m['ci'][0]:.3f}-{m['ci'][1]:.3f}" if "ci" in m else ""
            L.append(f"{name:<22}{m['test_auc']:>9.3f}{ci:>16}{m['top_excess'] * 100:>15.1f}%{m['all_excess'] * 100:>11.1f}%"
                     f"{m['top_hit'] * 100:>8.0f}%{m['base_hit'] * 100:>6.0f}%")
        L += ["```", "", "Most important features (test AUC lost when shuffled): " +
              ", ".join(f"{k} {v:+.3f}" for k, v in list(res["importance"].items())[:8]), ""]
    for mk, g in table.groupby("market"):
        L += [f"## Top 20 by ML score, {mk}", "", "```",
              f"{'Symbol':<12}{'P(beat)':>8}{'F':>4}{'Z zone':>10}{'ROE':>9}{'Rev g':>9}{'P/E':>8}  Flags"]
        for _, r in g.head(20).iterrows():
            f = "-" if r["f_score"] != r["f_score"] else f"{r['f_score']:.0f}"
            L.append(f"{r['symbol']:<12}{r['ml_prob']:>8.2f}{f:>4}{r['altman_zone']:>10}{_fmt(r['roe'], 'pct'):>9}"
                     f"{_fmt(r['rev_growth'], 'pct'):>9}{_fmt(r['pe'], 'x'):>8}  {r['flags']}")
        L += ["```", ""]
    L += ["Education only, not investment advice. Statements from Yahoo Finance; market values are approximated "
          "from today's market cap and the adjusted price path; tracked stocks are today's index members "
          "(survivorship bias)."]
    return "\n".join(L)


def to_json(table: pd.DataFrame) -> str:
    recs = json.loads(table.to_json(orient="records", double_precision=6))
    return json.dumps({r["symbol"]: r for r in recs}, ensure_ascii=False, separators=(",", ":"))
