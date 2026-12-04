from data import get_nav

RISK_FREE = 0.065  # assumed yearly risk-free rate (Indian T-bills)

name, nav = get_nav(118989)
print("Fund:", name)

daily = nav.pct_change().dropna()

# 1. Volatility (yearly)
vol = daily.std() * (252 ** 0.5)

# CAGR, same as Step 3
years = (nav.index[-1] - nav.index[0]).days / 365.25
cagr = (nav.iloc[-1] / nav.iloc[0]) ** (1 / years) - 1

# 2. Sharpe ratio
sharpe = (cagr - RISK_FREE) / vol

# 3. Maximum drawdown
running_peak = nav.cummax()          # highest NAV seen so far, on each day
drawdown = nav / running_peak - 1    # how far below that peak we are
max_dd = drawdown.min()              # the worst value
bottom_date = drawdown.idxmin()      # the day it happened

print(f"CAGR:         {cagr * 100:.1f}%")
print(f"Volatility:   {vol * 100:.1f}% a year")
print(f"Sharpe ratio: {sharpe:.2f}")
print(f"Max drawdown: {max_dd * 100:.1f}% (lowest point on {bottom_date.date()})")