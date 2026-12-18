"""Train and test a 'beats the index over 12 months' classifier on ranked statement features.

Test  = the latest labelled cohort (statements that became public in the most recent labelled year).
Train = rows whose 12-month outcome window ended before the first test date (purged, no overlap).
Model choice (logistic vs gradient-boosted trees) is made on a validation cohort inside the train set,
so the test set is used once, for reporting.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline

from .dataset import FEATURES, HORIZON_DAYS
from .ratios import GOOD_DIRECTION

RANKED = ["r_" + f for f in FEATURES]
MIN_ROWS = 150


def _logistic():
    # scikit-learn >= 1.10 names the penalty alpha (= 1/C)
    if "alpha" in LogisticRegression().get_params():
        return LogisticRegression(alpha=10.0, max_iter=2000)
    return LogisticRegression(C=0.1, max_iter=2000)


def make_models():
    return {
        "logistic": make_pipeline(SimpleImputer(strategy="constant", fill_value=0.5), _logistic()),
        "trees": HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=150, min_samples_leaf=40,
                                                l2_regularization=1.0, random_state=0),
    }


def time_split(df: pd.DataFrame):
    cohorts = sorted(df["cohort"].unique())
    if len(cohorts) < 2:
        return None, None
    test = df[df["cohort"] == cohorts[-1]]
    train = df[df["avail"] + pd.Timedelta(days=HORIZON_DAYS) <= test["avail"].min()]
    return train, test


def auc(y, s):
    y, s = np.asarray(y), np.asarray(s, dtype=float)
    ok = np.isfinite(s)
    if ok.sum() < 10 or len(np.unique(y[ok])) < 2:
        return np.nan
    return float(roc_auc_score(y[ok], s[ok]))


def auc_ci(y, s, n=500, seed=0):
    y, s = np.asarray(y), np.asarray(s, dtype=float)
    rng, vals = np.random.default_rng(seed), []
    for _ in range(n):
        k = rng.integers(0, len(y), len(y))
        vals.append(auc(y[k], s[k]))
    vals = np.array(vals)
    vals = vals[np.isfinite(vals)]
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))) if len(vals) else (np.nan, np.nan)


def top_quintile(df, score):
    """Mean 12-month excess return and hit rate of the top 20% by score, per market, vs all stocks."""
    d = df.assign(_s=score).dropna(subset=["_s"])
    q = d.groupby("market")["_s"].rank(pct=True) > 0.8
    top = d[q]
    return {"top_excess": float(top["fwd_excess"].mean()), "all_excess": float(d["fwd_excess"].mean()),
            "top_hit": float(top["label"].mean()), "base_hit": float(d["label"].mean()), "n_top": int(len(top))}


def verdict(test_auc, lo):
    if lo > 0.5:
        return "useful: the test AUC is above 0.5 with 95% confidence"
    if test_auc > 0.52:
        return "small edge, not proven: the confidence interval includes 0.5"
    return "no reliable edge on unseen data"


def train_evaluate(df: pd.DataFrame) -> dict:
    lab = df[df["label"].notna() & ~df["is_latest"]]
    train, test = time_split(lab)
    if train is None or len(train) < MIN_ROWS or len(test) < 30:
        return {"status": "not enough labelled history", "n_labelled": int(len(lab)),
                "cohorts": sorted(lab["cohort"].unique().tolist())}

    # choose the model on a validation cohort inside train (falls back to logistic when train has one cohort)
    choice, val_scores = "logistic", {}
    tr2, val = time_split(train)
    if tr2 is not None and len(tr2) >= MIN_ROWS and len(val) >= 30:
        for name, m in make_models().items():
            m.fit(tr2[RANKED], tr2["label"])
            val_scores[name] = auc(val["label"], m.predict_proba(val[RANKED])[:, 1])
        choice = max(val_scores, key=lambda k: -1 if np.isnan(val_scores[k]) else val_scores[k])

    res = {"status": "ok", "chosen": choice, "validation_auc": val_scores, "n_train": int(len(train)),
           "n_test": int(len(test)), "train_cohorts": sorted(train["cohort"].unique().tolist()),
           "test_cohort": str(test["cohort"].iloc[0]), "models": {}, "baselines": {}}
    fitted = {}
    for name, m in make_models().items():
        m.fit(train[RANKED], train["label"])
        s = m.predict_proba(test[RANKED])[:, 1]
        fitted[name] = (m, s)
        lo, hi = auc_ci(test["label"], s)
        res["models"][name] = {"test_auc": auc(test["label"], s), "ci": [lo, hi],
                               "train_auc": auc(train["label"], m.predict_proba(train[RANKED])[:, 1]),
                               **top_quintile(test, s),
                               "by_market": {mk: auc(g["label"], s[test["market"].to_numpy() == mk])
                                             for mk, g in test.groupby("market")}}
    for b, col in {"Piotroski F-score": "r_f_score", "Earnings yield": "r_earnings_yield",
                   "12-month momentum": "r_mom_12m"}.items():
        res["baselines"][b] = {"test_auc": auc(test["label"], test[col]), **top_quintile(test, test[col].to_numpy())}

    best = res["models"][choice]
    res["verdict"] = verdict(best["test_auc"], best["ci"][0])
    res["importance"] = importance(fitted[choice][0], test)
    return res


def importance(model, test, repeats=5, seed=0):
    """Permutation importance: AUC lost when one feature is shuffled on the test set."""
    rng = np.random.default_rng(seed)
    base = auc(test["label"], model.predict_proba(test[RANKED])[:, 1])
    out = {}
    for c in RANKED:
        drops = []
        for _ in range(repeats):
            x = test[RANKED].copy()
            x[c] = rng.permutation(x[c].to_numpy())
            drops.append(base - auc(test["label"], model.predict_proba(x)[:, 1]))
        out[c[2:]] = float(np.mean(drops))
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def fit_final(df: pd.DataFrame, choice: str):
    lab = df[df["label"].notna() & ~df["is_latest"]]
    m = make_models()[choice]
    m.fit(lab[RANKED], lab["label"])
    return m


def score_latest(df: pd.DataFrame, model, res: dict) -> pd.DataFrame:
    latest = df[df["is_latest"]].copy()
    latest["ml_prob"] = model.predict_proba(latest[RANKED])[:, 1]
    latest["ml_pct"] = latest.groupby("market")["ml_prob"].rank(pct=True)
    latest["ml_decile"] = np.ceil(latest["ml_pct"] * 10).clip(1, 10).astype(int)

    # plain-language reasons: importance x how far the stock sits from the median, signed by what the data rewarded
    lab = df[df["label"].notna() & ~df["is_latest"]]
    imp = res.get("importance") or {f: 1.0 for f in FEATURES}
    sign = {f: np.sign(lab["r_" + f].corr(lab["label"], method="spearman") or 0) for f in FEATURES}
    w = {f: max(imp.get(f, 0), 0) * sign[f] for f in FEATURES}
    contrib = pd.DataFrame({f: (latest["r_" + f] - 0.5).fillna(0) * w[f] for f in FEATURES}, index=latest.index)
    latest["model_drivers"] = [", ".join(f"{'+' if r[f] > 0 else '-'}{f}" for f in r.abs().nlargest(4).index if r[f] != 0)
                               for _, r in contrib.iterrows()]
    good = pd.DataFrame({f: latest["r_" + f] * GOOD_DIRECTION.get(f, 1) + (1 if GOOD_DIRECTION.get(f, 1) < 0 else 0)
                         for f in FEATURES if f not in ("mom_6m",)}, index=latest.index)
    latest["strengths"] = [", ".join(r.dropna().nlargest(3).index) for _, r in good.iterrows()]
    latest["weaknesses"] = [", ".join(r.dropna().nsmallest(3).index) for _, r in good.iterrows()]
    return latest
