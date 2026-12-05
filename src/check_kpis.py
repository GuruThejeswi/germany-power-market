import pandas as pd

df = pd.read_parquet("data/processed/germany_hourly.parquet")
d = df[df["timestamp_berlin"].dt.year == 2025]

baseload = d["price_de_lu"].mean()
solar_capture = (d["solar"] * d["price_de_lu"]).sum() / d["solar"].sum()
print("Baseload price:", round(baseload, 2))
print("Solar capture price:", round(solar_capture, 2))
print("Solar capture rate:", round(solar_capture / baseload, 3))

neg = d["price_de_lu"] < 0
print("Solar share in negative hours %:", round(d.loc[neg, "solar"].sum() / d["solar"].sum() * 100, 1))