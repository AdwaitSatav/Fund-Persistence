\# Do winning mutual funds keep winning?



\*\*Live site:\*\* https://fund-persistence-site.vercel.app (updates every weekday)



A test of whether Indian equity mutual funds that beat their peers one year keep doing it the next, using 60 large, mid and small cap funds from 2014 onwards, including funds that were later merged or closed.



!\[Screenshot of the live site](docs/screenshot.png)



\## The finding



\*\*Picking last year's best fund barely helps. Avoiding last year's worst fund does.\*\*



| | Stayed in the same quartile next year | Luck would give | p-value |

| --- | --- | --- | --- |

| Top-quartile funds (all categories) | 29.7% (43 of 145) | 23.5% | 0.05 |

| Bottom-quartile funds (all categories) | \*\*36.1%\*\* (60 of 166) | 26.7% | < 0.01 |

| Bottom-quartile \*\*mid cap\*\* funds | \*\*44.2%\*\* (23 of 52) | 25.3% | < 0.01 |



\- Weak funds stay weak more reliably than strong funds stay strong, especially in mid caps.

\- In large caps and small caps on their own, neither result is statistically significant.

\- A simple rule backs this up. Buying last year's top 5 funds each January would have grown ₹1 lakh at 14.0% a year in large caps and 17.5% in mid caps, against 12.6% and 14.4% for last year's bottom 5 (2015–2025, before exit loads and tax). In small caps it made no difference (17.3% vs 17.3%).



\## How it works



```

GitHub Actions (8 AM IST, Tue–Sat)

&#x20; └─ build.py: download NAVs from mfapi.in → calculate → write site/data.json → commit

&#x20;       └─ Vercel sees the commit → redeploys the static site (HTML + JS + Chart.js)

```



The website does no calculations. Python works out everything once a day, and the page only displays `data.json`.



\## Method



1\. \*\*Funds:\*\* 26 large cap, 20 mid cap and 14 small cap funds (Direct Growth plans), of which 11 were later merged or closed. Closed funds are kept for the years they existed, to reduce survivorship bias.

2\. \*\*Yearly returns:\*\* last NAV of December to last NAV of December. Only complete calendar years are used.

3\. \*\*Quartiles:\*\* each year, funds are ranked against others \*\*in the same category\*\* and split into quartiles (Q1 = best 25%).

4\. \*\*Transition table:\*\* for every fund and year, where it ranked next year, including a "closed" column.

5\. \*\*Luck baseline and test:\*\* the expected share is worked out from the actual number of funds in each quartile (not a flat 25%), and tested with a one-sided binomial test.

6\. \*\*Backtest:\*\* rank on 31 December, buy on the first trading day of January, hold for a year. If a fund closes mid-year, its money moves into the average surviving fund of the same category.



\## Limitations



\- The same funds appear in many years, so the p-values are somewhat optimistic.

\- Small caps have only 12–14 funds, so the top 5 and bottom 5 cover most of the category.

\- The passive comparison is the UTI Nifty 50 Index Fund, a real fund you could have bought since 2013. The official large cap benchmark (Nifty 100 TRI) is only available as a manual download, so it is not used.

\- Exit loads and capital gains tax are ignored. They would reduce the returns of any strategy that switches funds every year.

\- Funds come from mfapi.in with today's SEBI category. Funds that changed category before 2018, or are missing from that list, are not included. Flexi cap funds are left out because that category only exists from 2020.



\## Run it yourself



```

pip install -r requirements.txt

python build.py                  # download fresh data and rebuild site/data.json

python build.py --skip-download  # rebuild from data/navs.csv

python persistence.py            # print the transition analysis

python backtest.py               # print the backtest

python -m http.server 8000 --directory site   # view the site at http://localhost:8000

```



\## Project structure



```

build.py            daily pipeline: download → calculate → data.json

data.py             download one fund's NAV history

metrics.py          shared calculations (returns, quartiles, p-values)

persistence.py      transition analysis, printed

backtest.py         backtest, printed

search.py           find a fund's scheme code

funds.csv           the 60 funds, with category and status

data/navs.csv       all NAVs (updated daily)

site/               the website (index.html, style.css, app.js, data.json)

learning/           the first scripts written while building this

.github/workflows/  the daily GitHub Actions job

```



\## Data sources



\- Fund NAVs: \[mfapi.in](https://www.mfapi.in/), which republishes AMFI data

\- Charts: \[Chart.js](https://www.chartjs.org/)



An independent student project based on public data. Not investment advice.

