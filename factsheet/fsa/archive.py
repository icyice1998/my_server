"""Cumulative statement archive. Yahoo serves only the last ~4 fiscal years, so every run merges what it
fetched into the archive kept on Drive; the training set grows as years roll off Yahoo."""

import pandas as pd

KEY = ["symbol", "freq", "period_end", "item"]


def merge(old: pd.DataFrame, new: pd.DataFrame, today: str) -> pd.DataFrame:
    new = new.assign(first_seen=today, last_seen=today)
    if old is None or old.empty:
        return new.sort_values(KEY, ignore_index=True)
    both = pd.concat([old, new], ignore_index=True)
    first = both.groupby(KEY)["first_seen"].min()
    out = both.drop_duplicates(KEY, keep="last").set_index(KEY)  # restated values replace older ones
    out["first_seen"] = first
    return out.reset_index().sort_values(KEY, ignore_index=True)


def merge_profiles(old: pd.DataFrame, new: pd.DataFrame, today: str) -> pd.DataFrame:
    new = new.dropna(subset=["price", "market_cap"], how="all").assign(updated=today)
    if old is None or old.empty:
        return new.reset_index(drop=True)
    return pd.concat([old, new]).drop_duplicates("symbol", keep="last").sort_values("symbol", ignore_index=True)
