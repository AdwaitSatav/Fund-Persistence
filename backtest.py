import pandas as pd
from metrics import load_navs, load_yearly, BENCHMARK

TOP_N = 5          # how many funds to buy
START = 100_000    # Rs 1 lakh

navs = load_navs()
raw = load_navs(fill_gaps=False)
last_nav_date = raw.apply(lambda s: s.last_valid_index())   # when each fund ended
first_day = navs.index.to_series().groupby(navs.index.year).min()
_, excess = load_yearly()


def holding_return(fund, year):
    """Buy on the first trading day of `year`, sell on the first trading day of
    the next year. If the fund closes in between, take its return up to its last
    NAV, then the benchmark's return for the rest of the period (the money is
    moved into another fund)."""
    buy_date, sell_date = first_day[year], first_day[year + 1]
    buy = navs.loc[buy_date, fund]
    if last_nav_date[fund] >= sell_date:            # fund still alive at the end
        return navs.loc[sell_date, fund] / buy - 1
    closed = last_nav_date[fund]                     # fund closed during the year
    fund_part = raw.loc[closed, fund] / buy
    rest = navs.loc[sell_date, BENCHMARK] / navs.loc[closed, BENCHMARK]
    return fund_part * rest - 1


rows = []
for year in excess.index[:-1]:              # rank on 2014 ... 2024
    ranked = excess.loc[year].dropna().sort_values(ascending=False)
    winners, losers, everyone = ranked.index[:TOP_N], ranked.index[-TOP_N:], ranked.index
    hold = year + 1                         # ...and hold during 2015 ... 2025
    rows.append({
        "year": hold,
        "past_winners": sum(holding_return(f, hold) for f in winners) / len(winners),
        "past_losers": sum(holding_return(f, hold) for f in losers) / len(losers),
        "all_funds": sum(holding_return(f, hold) for f in everyone) / len(everyone),
        "nifty_50": holding_return(BENCHMARK, hold),
    })

returns = pd.DataFrame(rows).set_index("year")
growth = START * (1 + returns).cumprod()

print("\nYearly returns, Jan to Jan (%):")
print((returns * 100).round(1))

years = len(returns)
cagr = (growth.iloc[-1] / START) ** (1 / years) - 1
print(f"\nValue of Rs 1 lakh after {years} years, before exit loads and tax:")
for col in returns.columns:
    print(f"  {col:13s} Rs {growth[col].iloc[-1]:>9,.0f}   CAGR {cagr[col] * 100:.1f}%")

edge = (cagr["past_winners"] - cagr["nifty_50"]) * 100
print(f"\nPast winners beat the Nifty 50 by {edge:.1f}% a year before costs.")
print("If yearly switching costs (exit loads + tax) are bigger than that, the edge disappears.")