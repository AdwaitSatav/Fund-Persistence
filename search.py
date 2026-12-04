import sys
import requests

# Everything typed after "python search.py" becomes the search text
query = " ".join(sys.argv[1:])

url = "https://api.mfapi.in/mf/search"
results = requests.get(url, params={"q": query}, timeout=60).json()

for fund in results:
    print(fund["schemeCode"], "|", fund["schemeName"])