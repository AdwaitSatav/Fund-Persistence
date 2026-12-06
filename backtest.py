import pandas as pd
from metrics import load_navs, load_yearly, load_categories, BENCHMARK

TOP_N = 5          # how many funds to buy
START = 100_000    # Rs 1 lakh

navs = load_navs()
raw = load_navs(fill_gaps=False)
last_nav_date = raw.apply(lambda s: s.last_valid_index())   # when each fund ended
first_day = navs.index.to_series().groupby(navs.index.year).min()
yearly, _ = load_yearly()
categories = load_categories()


def holding_return(fund, year):
    """Buy on the first trading day of `year`, sell on the first trading day of
    the next year. If the fund closes in between, take its return up to its last
    NAV, then the average of the surviving funds in its category for the rest of
    the period (the money is moved into another fund of the same type)."""
    buy_date, sell_date = first_day[year], first_day[year + 1]
    buy = navs.loc[buy_date, fund]
    if last_nav_date[fund] >= sell_date:            # fund still alive at the end
        return navs.loc[sell_date, fund] / buy - 1
    closed = last_nav_date[fund]                     # fund closed during the year
    fund_part = raw.loc[closed, fund] / buy
    alive = last_nav_date[categories.index] >= sell_date
    peers = categories.index[(categories == categories[fund]) & alive]
    rest = (navs.loc[sell_date, peers] / navs.loc[closed, peers]).mean()
    return fund_part * rest - 1


def average_return(funds, year):
    return sum(holding_return(f, year) for f in funds) / len(funds)


summary = []
for cat in categories.unique():
    cat_funds = categories.index[categories == cat]
    rows = []
    for year in yearly.index[:-1]:                  # rank on 2014 ... 2024
        ranked = yearly.loc[year, cat_funds].dropna().sort_values(ascending=False)
        hold = year + 1                             # ...hold during 2015 ... 2025
        rows.append({
            "year": hold,
            "past_winners": average_return(ranked.index[:TOP_N], hold),
            "past_losers": average_return(ranked.index[-TOP_N:], hold),
            "all_funds": average_return(ranked.index, hold),
        })
    returns = pd.DataFrame(rows).set_index("year")
    final = START * (1 + returns).prod()
    cagr = (final / START) ** (1 / len(returns)) - 1
    summary.append({"category": cat, **(cagr * 100).round(1).to_dict()})

nifty = pd.Series([holding_return(BENCHMARK, y + 1) for y in yearly.index[:-1]])
nifty_cagr = ((1 + nifty).prod() ** (1 / len(nifty)) - 1) * 100

print(f"CAGR 2015-2025 (%), before exit loads and tax, top/bottom {TOP_N} funds:")
print(pd.DataFrame(summary).set_index("category").to_string())
print(f"\nNifty 50 index fund, same dates: {nifty_cagr:.1f}%")