import requests
import pandas as pd


def get_nav(scheme_code):
    """Download a fund's NAV history from mfapi.in, oldest first."""
    url = f"https://api.mfapi.in/mf/{scheme_code}"
    data = requests.get(url, timeout=60).json()

    df = pd.DataFrame(data["data"])
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
    df["nav"] = df["nav"].astype(float)
    df = df.drop_duplicates("date")
    df = df.sort_values("date").set_index("date")

    return data["meta"]["scheme_name"], df["nav"]