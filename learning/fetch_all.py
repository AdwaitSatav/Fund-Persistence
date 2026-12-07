import time
import pandas as pd
from data import get_nav

BENCHMARK_CODE = 120716   # UTI Nifty 50 Index Fund


def fetch_with_retry(code, tries=3):
    """Try to download a fund up to `tries` times. Returns None if all fail."""
    for attempt in range(1, tries + 1):
        try:
            name, nav = get_nav(code)
            return nav
        except Exception as error:
            print(f"  attempt {attempt} failed for {code}: {type(error).__name__}")
            time.sleep(5)
    return None


funds = pd.read_csv("funds.csv")
codes = list(funds["code"]) + [BENCHMARK_CODE]

navs = {}
for code in codes:
    nav = fetch_with_retry(code)
    if nav is None:
        print("FAILED:", code)
    else:
        navs[str(code)] = nav
        print(f"OK {code}: {nav.index[0].date()} to {nav.index[-1].date()}")
    time.sleep(1)   # be polite to the free API

# One table: rows = dates, columns = funds
table = pd.DataFrame(navs)
table.to_csv("data/navs.csv")
print("\nSaved data/navs.csv with shape", table.shape)