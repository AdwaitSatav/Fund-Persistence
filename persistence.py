import pandas as pd
from metrics import load_yearly, load_categories, quartiles, binomial_p_value, BENCHMARK

yearly, _ = load_yearly()
categories = load_categories()
q = quartiles(yearly.drop(columns=BENCHMARK), categories)

# One row per fund per year, with next year's quartile alongside
rows = []
for year in q.index[:-1]:
    for fund in q.columns:
        now, nxt = q.loc[year, fund], q.loc[year + 1, fund]
        if pd.isna(now):
            continue                        # fund not ranked this year
        nxt_label = "closed" if pd.isna(nxt) else f"Q{int(nxt)}"
        rows.append({"year": year, "fund": fund, "category": categories[fund],
                     "q": f"Q{int(now)}", "next": nxt_label})
pairs = pd.DataFrame(rows)

print("Transition table, all categories together (% of each row):")
print((pd.crosstab(pairs["q"], pairs["next"], normalize="index") * 100).round(1))
print("\nNumber of pairs per row:")
print(pairs["q"].value_counts().sort_index().to_string())


def persistence_test(quartile, category=None):
    """Did funds in `quartile` stay there more often than luck would predict?"""
    sub = pairs if category is None else pairs[pairs["category"] == category]
    cats = categories.unique() if category is None else [category]
    hits, n, expected = 0, 0, 0.0
    for year in q.index[:-1]:
        for cat in cats:
            these = sub[(sub["year"] == year) & (sub["q"] == quartile) & (sub["category"] == cat)]
            pool = q.loc[year + 1, categories.index[categories == cat]].dropna()
            if len(these) == 0 or len(pool) == 0:
                continue
            luck = (pool == int(quartile[1])).mean()
            hits += (these["next"] == quartile).sum()
            n += len(these)
            expected += luck * len(these)
    rate, luck_rate = hits / n, expected / n
    p = binomial_p_value(hits, n, luck_rate)
    label = category or "all"
    print(f"{label:6s} {quartile} -> {quartile}: {hits:3d}/{n:3d} = {rate * 100:4.1f}%   "
          f"luck {luck_rate * 100:4.1f}%   p-value {p:.2f}")


print()
for cat in [None, "large", "mid", "small"]:
    persistence_test("Q1", cat)
    persistence_test("Q4", cat)