"""Daily pipeline: download NAVs -> calculate everything -> write site/data.json.

Run:  python build.py                  (download fresh data, then build)
      python build.py --skip-download  (use the existing data/navs.csv)
"""
import json
import sys
import time
from datetime import date

import numpy as np
import pandas as pd

from data import get_nav
from metrics import (BENCHMARK, binomial_p_value, load_categories, load_navs,
                     load_yearly, quartiles)

TOP_N = 5               # funds bought by the backtest
RISK_FREE = 0.065       # assumed yearly risk-free rate (Indian T-bills)
PASSIVE_NAME = "UTI Nifty 50 Index Fund (passive alternative)"


# ---------- 1. Download ----------

def fetch_with_retry(code, tries=3):
    for attempt in range(1, tries + 1):
        try:
            return get_nav(code)[1]
        except Exception as error:
            print(f"  attempt {attempt} failed for {code}: {type(error).__name__}")
            time.sleep(5)
    return None


def download_all():
    funds = pd.read_csv("funds.csv")
    navs = {}
    for code in list(funds["code"]) + [int(BENCHMARK)]:
        nav = fetch_with_retry(code)
        if nav is None:
            raise RuntimeError(f"Could not download {code}; keeping yesterday's data")
        navs[str(code)] = nav
        time.sleep(1)
    pd.DataFrame(navs).to_csv("data/navs.csv")
    print(f"Downloaded {len(navs)} series")


# ---------- 2. Calculations ----------

def clean(x, digits=4):
    """Make numbers JSON-friendly: round them, and turn NaN into null."""
    if isinstance(x, dict):
        return {k: clean(v, digits) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v, digits) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if np.isnan(x) else round(float(x), digits)
    if isinstance(x, np.integer):
        return int(x)
    return x


def transition_pairs(q, categories):
    rows = []
    for year in q.index[:-1]:
        for fund in q.columns:
            now, nxt = q.loc[year, fund], q.loc[year + 1, fund]
            if pd.isna(now):
                continue
            rows.append({"year": year, "fund": fund, "category": categories[fund],
                         "q": f"Q{int(now)}",
                         "next": "closed" if pd.isna(nxt) else f"Q{int(nxt)}"})
    return pd.DataFrame(rows)


def persistence_test(pairs, q, categories, quartile, category=None):
    sub = pairs if category is None else pairs[pairs["category"] == category]
    cats = categories.unique() if category is None else [category]
    hits, n, expected = 0, 0, 0.0
    for year in q.index[:-1]:
        for cat in cats:
            these = sub[(sub["year"] == year) & (sub["q"] == quartile) & (sub["category"] == cat)]
            pool = q.loc[year + 1, categories.index[categories == cat]].dropna()
            if len(these) == 0 or len(pool) == 0:
                continue
            hits += int((these["next"] == quartile).sum())
            n += len(these)
            expected += (pool == int(quartile[1])).mean() * len(these)
    return {"stayed": hits, "of": n, "rate": hits / n, "luck": expected / n,
            "p_value": binomial_p_value(hits, n, expected / n)}


def transition_table(pairs):
    cols = ["Q1", "Q2", "Q3", "Q4", "closed"]
    counts = pd.crosstab(pairs["q"], pairs["next"]).reindex(columns=cols, fill_value=0)
    pct = counts.div(counts.sum(axis=1), axis=0)
    return {"rows": list(counts.index), "columns": cols,
            "counts": counts.values.tolist(), "percent": pct.values.tolist()}


def run_backtest(navs, raw, yearly, categories):
    last_nav_date = raw.apply(lambda s: s.last_valid_index())
    first_day = navs.index.to_series().groupby(navs.index.year).min()

    def holding_return(fund, year):
        buy_date, sell_date = first_day[year], first_day[year + 1]
        buy = navs.loc[buy_date, fund]
        if last_nav_date[fund] >= sell_date:
            return navs.loc[sell_date, fund] / buy - 1
        closed = last_nav_date[fund]
        alive = last_nav_date[categories.index] >= sell_date
        peers = categories.index[(categories == categories[fund]) & alive]
        rest = (navs.loc[sell_date, peers] / navs.loc[closed, peers]).mean()
        return raw.loc[closed, fund] / buy * rest - 1

    def average(funds, year):
        return sum(holding_return(f, year) for f in funds) / len(funds)

    years = [int(y) + 1 for y in yearly.index[:-1]]
    result = {"years": years, "top_n": TOP_N,
              "passive": [holding_return(BENCHMARK, y) for y in years],
              "categories": {}}
    for cat in categories.unique():
        cat_funds = categories.index[categories == cat]
        winners, losers, everyone = [], [], []
        for year in yearly.index[:-1]:
            ranked = yearly.loc[year, cat_funds].dropna().sort_values(ascending=False)
            winners.append(average(ranked.index[:TOP_N], year + 1))
            losers.append(average(ranked.index[-TOP_N:], year + 1))
            everyone.append(average(ranked.index, year + 1))
        result["categories"][cat] = {"past_winners": winners, "past_losers": losers,
                                     "all_funds": everyone}
    return result


def trailing_stats(nav, end, years):
    """Return, volatility, Sharpe and max drawdown over the last `years` years."""
    window = nav.loc[end - pd.DateOffset(years=years):end].dropna()
    if len(window) < 200 * years or window.index[0] > end - pd.DateOffset(years=years, days=-10):
        return {}
    growth = window.iloc[-1] / window.iloc[0]
    ret = growth ** (1 / years) - 1
    vol = window.pct_change().std() * 252 ** 0.5
    drawdown = (window / window.cummax() - 1).min()
    return {"return": ret, "volatility": vol, "sharpe": (ret - RISK_FREE) / vol,
            "max_drawdown": drawdown}


def build():
    funds = pd.read_csv("funds.csv", dtype={"code": str}).set_index("code")
    categories = load_categories()
    navs = load_navs()
    raw = load_navs(fill_gaps=False)
    yearly, _ = load_yearly()
    q = quartiles(yearly.drop(columns=BENCHMARK), categories)
    pairs = transition_pairs(q, categories)
    as_of = raw[BENCHMARK].last_valid_index()

    findings = {}
    for cat in [None, "large", "mid", "small"]:
        findings[cat or "all"] = {
            "winners": persistence_test(pairs, q, categories, "Q1", cat),
            "losers": persistence_test(pairs, q, categories, "Q4", cat),
        }

    passive_1y = trailing_stats(navs[BENCHMARK], as_of, 1).get("return")
    leaderboard, fund_pages = [], {}
    for code, info in funds.iterrows():
        last = raw[code].last_valid_index()
        alive = (as_of.to_pydatetime() - last.to_pydatetime()).days <= 7
        one, three = trailing_stats(navs[code], as_of, 1), trailing_stats(navs[code], as_of, 3)
        if alive and one:
            leaderboard.append({
                "code": code, "name": info["name"], "category": info["category"],
                "return_1y": one["return"],
                "vs_passive_1y": one["return"] - passive_1y,
                "return_3y": three.get("return"), "sharpe_3y": three.get("sharpe"),
                "max_drawdown_3y": three.get("max_drawdown"),
                "last_quartile": q[code].dropna().iloc[-1] if q[code].notna().any() else None,
            })
        monthly = raw[code].dropna().resample("ME").last().dropna()
        fund_pages[code] = {
            "name": info["name"], "category": info["category"], "status": info["status"],
            "nav_dates": [d.strftime("%Y-%m") for d in monthly.index],
            "nav": monthly.round(2).tolist(),
            "yearly": {str(y): yearly.loc[y, code] for y in yearly.index},
            "quartile": {str(y): q.loc[y, code] for y in q.index},
        }

    counts = funds["category"].value_counts().to_dict()
    closed = funds[funds["status"] != "active"]["category"].value_counts().to_dict()
    return {
        "updated": date.today().isoformat(),
        "data_as_of": as_of.date().isoformat(),
        "period": [int(yearly.index[0]), int(yearly.index[-1])],
        "universe": {cat: {"funds": counts[cat], "closed": closed.get(cat, 0)} for cat in counts},
        "passive_name": PASSIVE_NAME,
        "findings": findings,
        "transition": {"all": transition_table(pairs),
                       **{c: transition_table(pairs[pairs["category"] == c])
                          for c in categories.unique()}},
        "backtest": run_backtest(navs, raw, yearly, categories),
        "leaderboard": sorted(leaderboard, key=lambda r: -r["return_1y"]),
        "funds": fund_pages,
    }


if __name__ == "__main__":
    if "--skip-download" not in sys.argv:
        download_all()
    result = clean(build())
    with open("site/data.json", "w") as f:
        json.dump(result, f, separators=(",", ":"))
    print("Wrote site/data.json")
    print("Data as of", result["data_as_of"])
    for name, r in result["findings"].items():
        print(f"  {name:6s} winners stayed {r['winners']['rate']:.1%} (luck {r['winners']['luck']:.1%}), "
              f"losers stayed {r['losers']['rate']:.1%} (luck {r['losers']['luck']:.1%}, p {r['losers']['p_value']:.2f})")