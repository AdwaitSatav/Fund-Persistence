import pandas as pd
from metrics import load_yearly, quartiles, binomial_p_value

yearly, excess = load_yearly()
q = quartiles(excess)

# One row per fund per year, with next year's quartile alongside
rows = []
for year in q.index[:-1]:
    for fund in q.columns:
        now, nxt = q.loc[year, fund], q.loc[year + 1, fund]
        if pd.isna(now):
            continue                        # fund not ranked this year
        if pd.isna(nxt):
            nxt_label = "closed"            # existed this year, gone next year
        else:
            nxt_label = f"Q{int(nxt)}"
        rows.append({"year": year, "fund": fund, "q": f"Q{int(now)}", "next": nxt_label})
pairs = pd.DataFrame(rows)

counts = pd.crosstab(pairs["q"], pairs["next"])
table = pd.crosstab(pairs["q"], pairs["next"], normalize="index") * 100
print("Counts (rows = this year, columns = next year):")
print(counts)
print("\nTransition table (% of each row):")
print(table.round(1))


def persistence_test(quartile):
    """Did funds in `quartile` stay there more often than luck would predict?"""
    hits, n, expected = 0, 0, 0.0
    for year in q.index[:-1]:
        this_year = pairs[(pairs["year"] == year) & (pairs["q"] == quartile)]
        pool = q.loc[year + 1].dropna()
        luck = (pool == int(quartile[1])).mean()   # share of next year's funds in that quartile
        hits += (this_year["next"] == quartile).sum()
        n += len(this_year)
        expected += luck * len(this_year)
    rate, luck_rate = hits / n, expected / n
    p = binomial_p_value(hits, n, luck_rate)
    print(f"{quartile} -> {quartile}: {hits}/{n} = {rate * 100:.1f}%   "
          f"luck would give {luck_rate * 100:.1f}%   p-value {p:.2f}")


print()
persistence_test("Q1")
persistence_test("Q4")