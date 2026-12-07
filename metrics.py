import math
import numpy as np
import pandas as pd

BENCHMARK = "120716"
FIRST_YEAR = 2014   # first full calendar year we analyse

def load_navs(path="data/navs.csv", fill_gaps=True):
    """All NAVs, one column per fund. With fill_gaps, a missing day or two is
    filled with the previous NAV (closed funds still end, after 5 days)."""
    navs = pd.read_csv(path, index_col=0, parse_dates=True)
    return navs.ffill(limit=5) if fill_gaps else navs


def navs_on(navs, which):
    """NAV of every fund on the first or last trading day of each year."""
    dates = navs.index.to_series().groupby(navs.index.year)
    days = dates.min() if which == "first" else dates.max()
    out = navs.loc[days.values]
    out.index = days.index.rename("year")
    return out


def load_yearly(path="data/navs.csv"):
    """Calendar-year returns (Dec to Dec) and excess returns over the benchmark."""
    navs = load_navs(path)
    year_end = navs_on(navs, "last")
    last_full_year = navs.index[-1].year - 1   # newest year with all 12 months of data
    yearly = year_end.pct_change(fill_method=None).loc[FIRST_YEAR:last_full_year]
    excess = yearly.drop(columns=BENCHMARK).sub(yearly[BENCHMARK], axis=0)
    return yearly, excess


def load_categories(path="funds.csv"):
    """Category of each fund, e.g. {'118269': 'large', ...}."""
    funds = pd.read_csv(path, dtype={"code": str})
    return funds.set_index("code")["category"]


def quartiles(returns, categories):
    """Rank each fund against the other funds in its own category, every year.
    Q1 = best 25%, Q4 = worst 25%."""
    parts = []
    for cat in categories.unique():
        cols = categories.index[categories == cat]
        pct_rank = returns[cols].rank(axis=1, ascending=False, pct=True)
        parts.append(np.ceil(pct_rank * 4))
    return pd.concat(parts, axis=1)


def binomial_p_value(hits, n, p):
    """Chance of seeing `hits` or more successes out of `n` if each has probability `p`."""
    return sum(math.comb(n, k) * p**k * (1 - p) ** (n - k) for k in range(hits, n + 1))