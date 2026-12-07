from data import get_nav

name, nav = get_nav(118989)
print("Fund:", name)

# Daily returns
daily = nav.pct_change()
print("\nLast 5 daily returns (%):")
print((daily.tail() * 100).round(2))

# Yearly returns: last NAV of each year, then % change year to year
year_end = nav.resample("YE").last()
yearly = year_end.pct_change().dropna()
print("\nYearly returns (%):")
print((yearly * 100).round(1))

# CAGR over the whole history
years = (nav.index[-1] - nav.index[0]).days / 365.25
cagr = (nav.iloc[-1] / nav.iloc[0]) ** (1 / years) - 1
print(f"\nCAGR over {years:.1f} years: {cagr * 100:.1f}%")