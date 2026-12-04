import pandas as pd
from data import get_nav

FUND_CODE = 120586        # ICICI Prudential Large Cap (Direct, Growth)
BENCHMARK_CODE = 120716   # UTI Nifty 50 Index Fund (Direct, Growth)

fund_name, fund = get_nav(FUND_CODE)
bench_name, bench = get_nav(BENCHMARK_CODE)
print("Fund:     ", fund_name)
print("Benchmark:", bench_name)

# Keep only dates where BOTH have a NAV
both = pd.concat([fund, bench], axis=1, join="inner")
both.columns = ["fund", "bench"]

# Yearly returns for both
year_end = both.resample("YE").last()
yearly = year_end.pct_change().dropna()
yearly["excess"] = yearly["fund"] - yearly["bench"]

print("\nYearly returns (%):")
print((yearly * 100).round(1))

beat = (yearly["excess"] > 0).sum()
print(f"\nBeat the Nifty 50 in {beat} of {len(yearly)} years")
print(f"Average excess return: {yearly['excess'].mean() * 100:.1f}% a year")