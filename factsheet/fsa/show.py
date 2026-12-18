"""Print CMD-style factsheets or the top list from the latest run.

  python -m fsa.show AAPL PTT.BK          # factsheets
  python -m fsa.show --top 15 --market TH # top by ML score
  python -m fsa.show --report             # model report
Reads ./work/latest (or Drive with --drive).
"""

import argparse
import json
import os

from .factsheet import _fmt, text_factsheet
from .gdrive import DriveStore

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("symbols", nargs="*")
    p.add_argument("--top", type=int)
    p.add_argument("--market", default=None)
    p.add_argument("--report", action="store_true")
    p.add_argument("--drive", action="store_true", help="download latest results from Drive first")
    p.add_argument("--work", default=os.path.join(HERE, "work"))
    a = p.parse_args(argv)
    latest = os.path.join(a.work, "latest")
    if a.drive:
        store = DriveStore.from_env()
        if store is None:
            raise SystemExit("set GDRIVE_OAUTH_JSON (see tools/gdrive_auth.py)")
        for f in ("factsheets.json", "report.md"):
            store.download(f"latest/{f}", os.path.join(latest, f))
    if a.report:
        print(open(os.path.join(latest, "report.md"), encoding="utf-8").read())
    data = json.load(open(os.path.join(latest, "factsheets.json"), encoding="utf-8"))
    for s in a.symbols:
        r = data.get(s) or data.get(s.upper()) or data.get(s.upper() + ".BK")
        print(text_factsheet(r) if r else f"{s}: not found")
    if a.top:
        rows = [r for r in data.values() if not a.market or r["market"] == a.market]
        rows.sort(key=lambda r: -(r["ml_prob"] or 0))
        print(f"{'#':>3} {'Symbol':<11}{'Mkt':<4}{'P(beat)':>8}{'F':>3}{'Z zone':>9}{'ROE':>9}{'P/E':>8}  Sector")
        for i, r in enumerate(rows[: a.top], 1):
            f = "-" if r["f_score"] is None else f"{r['f_score']:.0f}"
            print(f"{i:>3} {r['symbol']:<11}{r['market']:<4}{_fmt(r['ml_prob'], 'x'):>8}{f:>3}{r['altman_zone']:>9}"
                  f"{_fmt(r['roe'], 'pct'):>9}{_fmt(r['pe'], 'x'):>8}  {r['sector']}")


if __name__ == "__main__":
    main()
