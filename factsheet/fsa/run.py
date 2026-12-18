"""Run the whole job: pull the archive from Drive, fetch statements, analyse, train, score, push back.

  python -m fsa.run                         # full run (Drive if GDRIVE_* secrets are set, else ./work)
  python -m fsa.run --symbols AAPL,PTT.BK   # a few stocks
  python -m fsa.run --skip-fetch            # re-analyse / retrain from the archive only

Drive layout (folder FactsheetML):
  archive/statements.csv.gz   every statement line ever fetched (symbol, freq, period_end, item, value, first/last seen)
  archive/profiles.csv        latest price, market cap, shares, currency per stock
  latest/factsheet.csv        one row per stock: ratios, scores, valuation, ML probability, flags
  latest/factsheets.json      the same keyed by symbol
  latest/factsheets.txt       CMD-style text factsheet for every stock
  latest/report.md            model test results and top 20 per market
  latest/metrics.json         full model metrics
  latest/model.joblib         the final fitted model
  history/factsheet_<date>.csv  one snapshot per run
"""

import argparse
import json
import logging
import os
from datetime import datetime, timezone

import joblib
import pandas as pd

from . import archive, dataset, factsheet, fetch, model, ratios
from .gdrive import DriveStore, LocalStore

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARKET = os.path.join(os.path.dirname(HERE), "market")
log = logging.getLogger("fsa")
ARCHIVE_FILES = ["archive/statements.csv.gz", "archive/profiles.csv"]


def load_stocks():
    return pd.read_json(os.path.join(MARKET, "pipeline", "stocks.json"))


def read_csv(path):
    return pd.read_csv(path, dtype={"period_end": str}) if os.path.exists(path) else None


def analyse(stmts, profiles, stocks, prices, work, run_date):
    rat = ratios.compute_ratios(ratios.wide_annual(stmts))
    rows = dataset.build_rows(rat, stocks, profiles, prices)
    res = model.train_evaluate(rows)
    labelled = rows["label"].notna() & ~rows["is_latest"]
    choice = res.get("chosen", "logistic")
    if labelled.sum() >= 50 and rows.loc[labelled, "label"].nunique() == 2:
        mdl = model.fit_final(rows, choice)
    else:
        mdl = None
    latest = rows[rows["is_latest"]].copy()
    if mdl is not None:
        latest = model.score_latest(rows, mdl, res)
    else:
        latest[["ml_prob", "ml_pct", "ml_decile", "model_drivers", "strengths", "weaknesses"]] = [float("nan"), float("nan"), 0, "", "", ""]
    table = factsheet.build_table(latest)

    out = os.path.join(work, "latest")
    os.makedirs(out, exist_ok=True)
    table.to_csv(os.path.join(out, "factsheet.csv"), index=False)
    with open(os.path.join(out, "factsheets.json"), "w", encoding="utf-8") as f:
        f.write(factsheet.to_json(table))
    with open(os.path.join(out, "factsheets.txt"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(factsheet.text_factsheet(r) for r in table.to_dict("records")))
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as f:
        f.write(factsheet.report_md(res, table, run_date))
    with open(os.path.join(out, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump({"run": run_date, "n_rows": int(len(rows)), "n_labelled": int(labelled.sum()), **res}, f, indent=1, default=str)
    if mdl is not None:
        joblib.dump({"model": mdl, "features": model.RANKED, "chosen": choice, "run": run_date}, os.path.join(out, "model.joblib"))
    os.makedirs(os.path.join(work, "history"), exist_ok=True)
    table.to_csv(os.path.join(work, "history", f"factsheet_{run_date}.csv"), index=False)
    return res, table


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--work", default=os.path.join(HERE, "work"))
    p.add_argument("--local", action="store_true", help="ignore Drive secrets, keep everything in --work")
    p.add_argument("--symbols", help="comma-separated subset")
    p.add_argument("--limit", type=int)
    p.add_argument("--skip-fetch", action="store_true")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--market-data", default=os.path.join(MARKET, "data"))
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    run_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    store = None if a.local else DriveStore.from_env()
    store = store or LocalStore(a.work)
    log.info("storage: %s", store.describe())
    for name in ARCHIVE_FILES:
        log.info("pull %s: %s", name, store.download(name, os.path.join(a.work, name)))

    stocks = load_stocks()
    stmts = read_csv(os.path.join(a.work, ARCHIVE_FILES[0]))
    profiles = read_csv(os.path.join(a.work, ARCHIVE_FILES[1]))
    if not a.skip_fetch:
        syms = a.symbols.split(",") if a.symbols else stocks["s"].tolist()
        syms = syms[: a.limit] if a.limit else syms
        new, prof = fetch.fetch_all(syms, workers=a.workers)
        log.info("fetched %d statement lines for %d symbols", len(new), new["symbol"].nunique() if len(new) else 0)
        stmts = archive.merge(stmts, new, run_date)
        profiles = archive.merge_profiles(profiles, prof, run_date)
        os.makedirs(os.path.join(a.work, "archive"), exist_ok=True)
        stmts.to_csv(os.path.join(a.work, ARCHIVE_FILES[0]), index=False)
        profiles.to_csv(os.path.join(a.work, ARCHIVE_FILES[1]), index=False)
    if stmts is None or stmts.empty:
        raise SystemExit("no statements: the fetch returned nothing (is Yahoo reachable?) and the archive is empty")

    res, table = analyse(stmts, profiles if profiles is not None else pd.DataFrame(columns=["symbol"]),
                         stocks, dataset.load_prices(a.market_data), a.work, run_date)
    log.info("model: %s | %s", res.get("status"), res.get("verdict", ""))

    uploads = ([] if a.skip_fetch else ARCHIVE_FILES) + \
        [f"latest/{f}" for f in os.listdir(os.path.join(a.work, "latest"))] + [f"history/factsheet_{run_date}.csv"]
    for name in uploads:
        store.upload(os.path.join(a.work, name), name)
    log.info("saved %d files to %s; %d factsheets", len(uploads), store.describe(), len(table))


if __name__ == "__main__":
    main()
