import pandas as pd
from metrics import load_yearly, BENCHMARK

TOP_N = 5          # how many of last year's winners to buy
START = 100_000    # Rs 1 lakh

yearly, excess = load_yearly()
funds = excess.columns

rows = []
for year in excess.index[:-1]:              # 2014 ... 2024
    ranked = excess.loc[year].dropna().sort_values(ascending=False)
    winners = ranked.index[:TOP_N]          # last year's top N
    losers = ranked.index[-TOP_N:]          # last year's bottom N
    nxt = year + 1
    rows.append({
        "year": nxt,
        "past_winners": yearly.loc[nxt, winners].mean(),
        "past_losers": yearly.loc[nxt, losers].mean(),
        "all_funds": yearly.loc[nxt, funds].mean(),
        "nifty_50": yearly.loc[nxt, BENCHMARK],
    })

returns = pd.DataFrame(rows).set_index("year")
growth = START * (1 + returns).cumprod()

print("Yearly returns (%):")
print((returns * 100).round(1))

years = len(returns)
print(f"\nValue of Rs 1 lakh after {years} years (2015-2025):")
for col in returns.columns:
    final = growth[col].iloc[-1]
    cagr = (final / START) ** (1 / years) - 1
    print(f"  {col:13s} Rs {final:>9,.0f}   CAGR {cagr * 100:.1f}%")