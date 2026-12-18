# Factsheet ML: financial-statement analysis and a 12-month model

A weekly GitHub job that, for every S&P 500 and SET stock tracked by [`market/`](../market/README.md):

1. **Fetches** annual and quarterly income statements, balance sheets and cash-flow statements (Yahoo, `fsa/fetch.py`).
2. **Archives** them on Google Drive. Yahoo keeps only ~4 years; the archive keeps every year ever seen, so the
   training set grows each year (`fsa/archive.py`).
3. **Analyses** each annual statement (`fsa/ratios.py`, `fsa/dataset.py`):

   | Group | Measures |
   |---|---|
   | Profitability | gross, operating, net and FCF margin; ROA, ROE, CFO / assets |
   | Quality | accruals (NI - CFO) / assets; Piotroski F-score 0-9 |
   | Balance sheet | debt / equity, debt / assets, current ratio, interest cover; Altman Z (not for financials / real estate) |
   | Growth | revenue, net income, EPS, assets, gross-margin change, share-count change |
   | Market | earnings, book, sales, FCF and dividend yield; 6 and 12-month price change |

4. **Trains** a model of "beats its market index over the 12 months after the statement is public" (`fsa/model.py`).
5. **Writes factsheets**: one row per stock with all of the above, the model probability, its decile in the market,
   the features driving the score, strengths, weaknesses and red flags.

## Point-in-time rules (no look-ahead)

- A fiscal year ending on day E is treated as public on **T = E + 120 days**. Features use prices up to T; the label
  is the stock's return from T to T + 365 days minus the index return over the same window.
- Features are percentile ranks within (market, year), so the model compares companies with their peers that year.
- **Test** = the latest labelled year, never used for fitting or model choice. **Train** = years whose outcome window
  ended before the test year starts. Logistic regression vs gradient-boosted trees is chosen on a validation year
  inside the train set. Reported: test AUC with a bootstrap 95% CI, top-20% excess return and hit rate, compared with
  the Piotroski F-score, earnings yield and momentum alone.
- Limits: Yahoo statements carry restatements; market value at T is today's market cap scaled by the adjusted price;
  the stock list is today's index members (survivorship bias). With only ~3 labelled years at the start, expect a
  wide confidence interval. Education only, not investment advice.

## Google Drive storage

```
FactsheetML/
  archive/statements.csv.gz     every statement line (symbol, freq, period_end, item, value, first_seen, last_seen)
  archive/profiles.csv          price, market cap, shares, currency
  latest/factsheet.csv          one row per stock
  latest/factsheets.json        the same, keyed by symbol
  latest/factsheets.txt         CMD-style text factsheet for every stock
  latest/report.md              verdict, test metrics, feature importance, top 20 per market
  latest/metrics.json           full metrics
  latest/model.joblib           final model (refitted on all labelled years)
  history/factsheet_<date>.csv  one snapshot per run
```

One-time setup (personal Gmail; the token only sees files this job creates, scope `drive.file`):

1. Google Cloud console: create a project, enable **Google Drive API**.
2. OAuth consent screen: External, add yourself as test user, then **Publish app** (otherwise the token dies after 7 days).
3. Credentials: OAuth client ID, type **Desktop app**, download as `client_secret.json`.
4. On your computer: `pip install google-auth-oauthlib && python tools/gdrive_auth.py client_secret.json`
5. GitHub repo: Settings, Secrets and variables, Actions: add **`GDRIVE_OAUTH_JSON`** = the printed line.
6. Actions tab: **Factsheet ML**, Run workflow. The first full run takes ~30-60 min (701 stocks).

Optional secrets: `GDRIVE_FOLDER_ID` (use an existing folder the job created), `GDRIVE_SERVICE_ACCOUNT_JSON`
(only for a Shared Drive). Without any secret the job still runs and keeps the results as a workflow artifact.

## Local use

```bash
cd factsheet
pip install -r requirements.txt
python -m pytest -q tests                      # synthetic data: ratios, F-score, no look-ahead, purged split, Drive
python -m fsa.run --local --symbols AAPL,MSFT,PTT.BK,ADVANC.BK   # results in ./work
python -m fsa.run --skip-fetch                 # retrain from the archive only
python -m fsa.show AAPL PTT.BK                 # CMD-style factsheets
python -m fsa.show --top 20 --market TH        # top by model score
python -m fsa.show --report --drive            # latest report straight from Drive
```
