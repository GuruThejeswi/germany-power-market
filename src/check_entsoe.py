import os
import pandas as pd
from dotenv import load_dotenv
from entsoe import EntsoePandasClient

load_dotenv()
api_key = os.getenv("ENTSOE_API_KEY")
if not api_key:
    raise SystemExit("No API key found. Check that .env is in the project folder.")

client = EntsoePandasClient(api_key=api_key)

start = pd.Timestamp("2025-12-01", tz="Europe/Berlin")
end = pd.Timestamp("2025-12-02", tz="Europe/Berlin")

prices = client.query_day_ahead_prices("DE_LU", start=start, end=end)
print(prices.head(8))
print(f"Rows: {len(prices)} | Average: {prices.mean():.2f} EUR/MWh")