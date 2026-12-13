import json

import numpy as np
import pandas as pd
import pytest

from fsa import archive, dataset, factsheet, fetch, gdrive, model, ratios, run
from tests import synth


def two_years(**over):
    base = {"TotalRevenue": [100, 120], "GrossProfit": [40, 54], "NetIncome": [10, 15], "TotalAssets": [200, 220],
            "CurrentAssets": [80, 90], "CurrentLiabilities": [40, 40], "TotalDebt": [50, 40], "LongTermDebt": [40, 30],
            "StockholdersEquity": [100, 120], "OrdinarySharesNumber": [10, 10], "OperatingCashFlow": [12, 20],
            "CapitalExpenditure": [-5, -5], "EBIT": [14, 20], "InterestExpense": [2, 2], "DilutedEPS": [1.0, 1.5]}
    base.update(over)
    rows = []
    for item, (a, b) in base.items():
        rows += [{"symbol": "X", "freq": "A", "period_end": "2023-12-31", "item": item, "value": a},
                 {"symbol": "X", "freq": "A", "period_end": "2024-12-31", "item": item, "value": b}]
    return pd.DataFrame(rows)


def test_to_long_reads_yahoo_layout():
    df = pd.DataFrame({pd.Timestamp("2024-12-31"): [100.0, np.nan], pd.Timestamp("2023-12-31"): [90.0, 5.0]},
                      index=["TotalRevenue", "NetIncome"])
    long = fetch.to_long(df, "X", "A")
    assert len(long) == 3 and set(long["period_end"]) == {"2024-12-31", "2023-12-31"}


def test_ratios_and_piotroski():
    r = ratios.compute_ratios(ratios.wide_annual(two_years())).iloc[-1]
    assert r["gross_margin"] == pytest.approx(0.45)
    assert r["roa"] == pytest.approx(15 / 210)
    assert r["rev_growth"] == pytest.approx(0.2)
    assert r["accruals"] == pytest.approx((15 - 20) / 210)
    assert r["current_ratio"] == pytest.approx(2.25)
    assert r["fcf_margin"] == pytest.approx(15 / 120)
    # all nine tests pass: ROA>0, CFO>0, dROA, CFO>NI, less leverage, better liquidity, no issue, margin, turnover
    assert r["f_score"] == 9 and r["f_tests"] == 9


def test_piotroski_counts_failures_and_prior_year_gap():
    r = ratios.compute_ratios(ratios.wide_annual(two_years(OrdinarySharesNumber=[10, 12], OperatingCashFlow=[12, 5]))).iloc[-1]
    assert r["f_score"] == 7  # fails only no-issue and CFO > NI
    w = ratios.wide_annual(two_years())
    w.loc[0, "period_end"] = pd.Timestamp("2022-06-30")  # not one year apart -> no prior-year comparisons
    assert np.isnan(ratios.compute_ratios(w).iloc[-1]["rev_growth"])


def test_archive_keeps_first_seen_and_new_values():
    a = pd.DataFrame([{"symbol": "X", "freq": "A", "period_end": "2024-12-31", "item": "NetIncome", "value": 1.0}])
    old = archive.merge(None, a, "2026-01-01")
    new = archive.merge(old, a.assign(value=2.0), "2026-02-01")
    assert len(new) == 1 and new.iloc[0]["value"] == 2.0 and new.iloc[0]["first_seen"] == "2026-01-01"


@pytest.fixture(scope="module")
def synthetic():
    lines, stocks, prices = synth.make()
    rat = ratios.compute_ratios(ratios.wide_annual(lines))
    return lines, stocks, prices, rat


def test_no_look_ahead_in_features_or_labels(synthetic):
    _, stocks, prices, rat = synthetic
    rows = dataset.build_rows(rat, stocks, pd.DataFrame(columns=["symbol"]), prices)
    r = rows[(rows["symbol"] == "S001") & ~rows["is_latest"]].iloc[2]
    c, idx = prices["US"]
    exit_t = r["avail"] + pd.Timedelta(days=dataset.HORIZON_DAYS)
    c2 = c.copy()
    c2.loc[c2.index > exit_t, "S001"] *= 3  # the future after the label window
    rows2 = dataset.build_rows(rat, stocks, pd.DataFrame(columns=["symbol"]), {**prices, "US": (c2, idx)})
    r2 = rows2[(rows2["symbol"] == "S001") & ~rows2["is_latest"]].iloc[2]
    for f in ["mom_12m", "fwd_excess", "label"]:
        assert r[f] == pytest.approx(r2[f])
    # market value uses today's cap scaled by price, so only the ratio to today's price may change: yields scale together
    assert r2["earnings_yield"] / r["earnings_yield"] == pytest.approx(r2["book_to_market"] / r["book_to_market"])
    # the latest year has no label yet; statements not yet public are not training rows
    assert rows[rows["is_latest"]]["label"].isna().all()
    assert (rows.loc[~rows["is_latest"], "avail"] <= c.index[-1]).all()


def test_split_is_purged(synthetic):
    _, stocks, prices, rat = synthetic
    rows = dataset.build_rows(rat, stocks, pd.DataFrame(columns=["symbol"]), prices)
    lab = rows[rows["label"].notna() & ~rows["is_latest"]]
    train, test = model.time_split(lab)
    assert (train["avail"] + pd.Timedelta(days=365)).max() <= test["avail"].min()


def test_end_to_end_finds_planted_signal(synthetic, tmp_path):
    lines, stocks, prices, _ = synthetic
    res, table = run.analyse(lines, pd.DataFrame(columns=["symbol"]), stocks, prices, str(tmp_path), "2026-12-13")
    assert res["status"] == "ok"
    assert res["models"][res["chosen"]]["test_auc"] > 0.6
    assert list(res["importance"])[0] in ("roa", "earnings_yield", "net_margin", "cfo_to_assets", "roe")
    assert len(table) == len(stocks) and table["ml_prob"].between(0, 1).all()
    for f in ["factsheet.csv", "factsheets.json", "factsheets.txt", "report.md", "metrics.json", "model.joblib"]:
        assert (tmp_path / "latest" / f).exists()
    assert "Verdict" in (tmp_path / "latest" / "report.md").read_text()
    data = json.loads((tmp_path / "latest" / "factsheets.json").read_text())
    txt = factsheet.text_factsheet(data["S001"])
    assert "Piotroski F" in txt and all(len(l) == 78 for l in txt.splitlines())


def test_load_panel_matches_market_format(tmp_path):
    p = {"d0": "2024-01-02", "dt": [0, 1, 3], "index": {"name": "X", "c": [1, 2, 3]}, "s": ["A"], "c": [[10, None, 12]]}
    (tmp_path / "panel_US.json").write_text(json.dumps(p))
    c, idx = dataset.load_prices(str(tmp_path))["US"]
    assert list(c.index.strftime("%Y-%m-%d")) == ["2024-01-02", "2024-01-03", "2024-01-06"]
    assert np.isnan(c["A"].iloc[1]) and idx.iloc[-1] == 3


class FakeDrive:
    """Minimal in-memory Drive v3: files().list/create/update/get_media."""

    def __init__(self):
        self.files_, self.n = {}, 0

    def files(self):
        return self

    def _call(self, fn):
        return type("R", (), {"execute": staticmethod(fn)})()

    def list(self, q, **_):
        name = q.split("name = '")[1].split("'")[0]
        parent = q.split("' in parents")[0].split("'")[-1]
        hits = [{"id": i} for i, f in self.files_.items() if f["name"] == name and f["parent"] == parent]
        return self._call(lambda: {"files": hits})

    def create(self, body, media_body=None, **_):
        self.n += 1
        fid = f"id{self.n}"
        self.files_[fid] = {"name": body["name"], "parent": (body.get("parents") or ["root"])[0],
                            "data": open(media_body._filename, "rb").read() if media_body else None}
        return self._call(lambda: {"id": fid})

    def update(self, fileId, media_body, **_):
        self.files_[fileId]["data"] = open(media_body._filename, "rb").read()
        return self._call(lambda: {"id": fileId})

    def get_media(self, fileId, **_):
        return self._call(lambda: self.files_[fileId]["data"])


def test_drive_store_roundtrip(tmp_path):
    svc = FakeDrive()
    st = gdrive.DriveStore(svc)
    src = tmp_path / "a.csv"
    src.write_text("v1")
    st.upload(str(src), "latest/a.csv")
    src.write_text("v2")
    st.upload(str(src), "latest/a.csv")  # update, not a duplicate
    assert sum(f["name"] == "a.csv" for f in svc.files_.values()) == 1
    st2 = gdrive.DriveStore(svc)  # finds the existing FactsheetML folder
    assert st2.root == st.root
    assert st2.download("latest/a.csv", str(tmp_path / "b.csv")) and (tmp_path / "b.csv").read_text() == "v2"
    assert not st2.download("archive/none.csv", str(tmp_path / "c.csv"))
