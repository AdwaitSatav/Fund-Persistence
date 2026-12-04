import requests
import pandas as pd

SCHEME_CODE = 118989

# 1. Ask the website for this fund's data
url = f"https://api.mfapi.in/mf/{SCHEME_CODE}"
response = requests.get(url, timeout=30)
data = response.json()

# 2. Show which fund this is
print("Fund:", data["meta"]["scheme_name"])
print("Category:", data["meta"]["scheme_category"])

# 3. Make a table, and turn text into real dates and numbers
df = pd.DataFrame(data["data"])
df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
df["nav"] = df["nav"].astype(float)

# 4. Put oldest dates first
df = df.sort_values("date").reset_index(drop=True)

print(df.head())
print(df.tail())
print("Rows:", len(df))