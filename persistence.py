import numpy as np
import pandas as pd

BENCHMARK = "120716"

navs = pd.read_csv("data/navs.csv", index_col=0, parse_dates=True)

# Fill small gaps (a missing day here and there), but not years of missing data
navs = navs.ffill(limit=5)

# NAV on the last trading day of each year
last_days = navs.index.to_series().groupby(navs.index.year).max()
year_end = navs.loc[last_days.values]
year_end.index = last_days.index.rename("year")

# Yearly returns; keep only full years
yearly = year_end.pct_change(fill_method=None).loc[2014:2025]

# Excess return over the benchmark, for funds only
excess = yearly.drop(columns=BENCHMARK).sub(yearly[BENCHMARK], axis=0)

# Rank funds within each year: Q1 = best 25%, Q4 = worst 25%
pct_rank = excess.rank(axis=1, ascending=False, pct=True)
quartile = np.ceil(pct_rank * 4)

print("Funds ranked per year:")
print(quartile.notna().sum(axis=1).to_string())

# Long format: one row per fund per year
long = quartile.reset_index().melt(id_vars="year", var_name="fund", value_name="q")
long = long.sort_values(["fund", "year"])
long["next_q"] = long.groupby("fund")["q"].shift(-1)
pairs = long.dropna()

counts = pd.crosstab(pairs["q"], pairs["next_q"])
table = pd.crosstab(pairs["q"], pairs["next_q"], normalize="index") * 100

print("\nCounts (rows = quartile this year, columns = next year):")
print(counts)
print("\nTransition table (% of each row):")
print(table.round(1))
print(f"\nTop-quartile funds that stayed top quartile: {table.loc[1, 1]:.1f}% (25% if pure luck)")