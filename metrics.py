import pandas as pd

BENCHMARK = "120716"


def load_yearly(path="data/navs.csv"):
    """Yearly returns (full years 2014-2025) for all funds and the benchmark,
    plus each fund's excess return over the benchmark."""
    navs = pd.read_csv(path, index_col=0, parse_dates=True)
    navs = navs.ffill(limit=5)

    last_days = navs.index.to_series().groupby(navs.index.year).max()
    year_end = navs.loc[last_days.values]
    year_end.index = last_days.index.rename("year")

    yearly = year_end.pct_change(fill_method=None).loc[2014:2025]
    excess = yearly.drop(columns=BENCHMARK).sub(yearly[BENCHMARK], axis=0)
    return yearly, excess