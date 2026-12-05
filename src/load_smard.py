"""
load_smard.py - Module 1 of the Germany power market project (v2)

Reads the three SMARD CSV exports (generation, consumption, day-ahead prices),
cleans them, converts German local time to UTC and combines them into ONE
hourly table for 2021-2025.

Input : data/raw/*.csv   (SMARD "Download market data", resolution: hour)
Output: data/processed/germany_hourly.parquet
        data/processed/germany_hourly_sample.csv  (first 48 rows, easy to look at)

Run from the project folder:  python src/load_smard.py
"""

from pathlib import Path

import pandas as pd
PROJECT_DIR = Path(__file__).resolve().parents[1]   # germany-power-market/
RAW_DIR = PROJECT_DIR / "data" / "raw"
OUT_DIR = PROJECT_DIR / "data" / "processed"

# The analysis period in German local time (end is exclusive)
PERIOD_START = pd.Timestamp("2021-01-01 00:00", tz="Europe/Berlin")
PERIOD_END = pd.Timestamp("2026-01-01 00:00", tz="Europe/Berlin")

# Short, code-friendly column names (SMARD name -> our name)
GENERATION_COLUMNS = {
    "Biomass": "biomass",
    "Hydropower": "hydro",
    "Wind offshore": "wind_offshore",
    "Wind onshore": "wind_onshore",
    "Photovoltaics": "solar",
    "Other renewable": "other_renewables",
    "Nuclear": "nuclear",
    "Lignite": "lignite",
    "Hard coal": "hard_coal",
    "Fossil gas": "gas",
    "Hydro pumped storage": "pumped_storage",
    "Other conventional": "other_conventional",
}
CONSUMPTION_COLUMNS = {
    "grid load": "load",
    "Residual load": "residual_load",
    "Hydro pumped storage": "pumped_storage_consumption",
}
PRICE_COLUMNS = {
    "Germany/Luxembourg": "price_de_lu",
}


# ---------------------------------------------------------------------------
# 2. Helper functions
# ---------------------------------------------------------------------------
def find_file(prefix: str) -> Path:
    """Find the one CSV in data/raw whose name starts with `prefix`."""
    matches = sorted(RAW_DIR.glob(f"{prefix}*.csv"))
    if len(matches) != 1:
        raise FileNotFoundError(
            f"Expected exactly 1 file starting with '{prefix}' in {RAW_DIR}, "
            f"found {len(matches)}: {[m.name for m in matches]}"
        )
    return matches[0]


def read_smard_csv(path: Path, column_map: dict) -> pd.DataFrame:
    """Read one SMARD export and return a clean table indexed by UTC time.

    SMARD English exports use:
      - ';' as separator and ',' as thousands separator (e.g. 4,726.75)
      - '-' for 'no value' (e.g. nuclear after April 2023)
      - local German time written like 'Jan 1, 2021 12:00 AM'
    """
    df = pd.read_csv(
        path,
        sep=";",
        thousands=",",
        na_values="-",
        encoding="utf-8-sig",   # removes the invisible BOM at the file start
    )

    # Column names look like 'Biomass [MWh] Calculated resolutions' -> 'Biomass'
    df.columns = [c.split(" [")[0].strip() for c in df.columns]

    # Parse the local start time (no time zone yet)
    local_time = pd.to_datetime(df["Start date"], format="%b %d, %Y %I:%M %p")

    # Attach the German time zone, then convert to UTC.
    # ambiguous="infer": the repeated hour in late October (clocks go back)
    #   is resolved from the order of the rows (first = summer time, second = winter time).
    # nonexistent="raise": SMARD skips the missing spring hour, so it should never appear.
    berlin_time = pd.DatetimeIndex(local_time).tz_localize(
        "Europe/Berlin", ambiguous="infer", nonexistent="raise"
    )

    df.index = berlin_time.tz_convert("UTC")
    df.index.name = "timestamp_utc"

    # Keep only the columns we need, with our short names
    missing = [c for c in column_map if c not in df.columns]
    if missing:
        raise KeyError(f"{path.name}: columns not found: {missing}")
    df = df[list(column_map)].rename(columns=column_map)

    # Keep only the analysis period
    in_period = (df.index >= PERIOD_START) & (df.index < PERIOD_END)
    return df.loc[in_period]


# ---------------------------------------------------------------------------
# 3. Main pipeline
# ---------------------------------------------------------------------------
def build_hourly_table() -> pd.DataFrame:
    generation = read_smard_csv(find_file("Actual_generation"), GENERATION_COLUMNS)
    consumption = read_smard_csv(find_file("Actual_consumption"), CONSUMPTION_COLUMNS)
    prices = read_smard_csv(find_file("Day-ahead_prices"), PRICE_COLUMNS)

    # Nuclear is '-' after the shutdown on 15 April 2023 -> treat as 0 MWh
    generation["nuclear"] = generation["nuclear"].fillna(0)

    # Combine the three tables side by side on the UTC timestamp.
    # 'inner' keeps only hours that exist in all three files.
    df = generation.join(consumption, how="inner").join(prices, how="inner")

    # Useful extra columns
    df["timestamp_berlin"] = df.index.tz_convert("Europe/Berlin")
    renewables = ["biomass", "hydro", "wind_offshore", "wind_onshore", "solar", "other_renewables"]
    df["total_generation"] = df[list(GENERATION_COLUMNS.values())].sum(axis=1)
    df["renewable_generation"] = df[renewables].sum(axis=1)

    return df.sort_index()


def print_summary(df: pd.DataFrame) -> None:
    berlin = df["timestamp_berlin"]
    print(f"Rows: {len(df):,}  |  {berlin.min()}  ->  {berlin.max()}")
    print(f"Duplicate timestamps: {df.index.duplicated().sum()}")
    print(f"Missing values: {int(df.drop(columns='timestamp_berlin').isna().sum().sum())}")

    year = berlin.dt.year
    summary = pd.DataFrame({
        "generation_TWh": df.groupby(year)["total_generation"].sum() / 1e6,
        "renewable_share_%": df.groupby(year)["renewable_generation"].sum()
        / df.groupby(year)["total_generation"].sum() * 100,
        "avg_price_EUR_MWh": df.groupby(year)["price_de_lu"].mean(),
        "negative_price_hours": df.groupby(year)["price_de_lu"].apply(lambda p: (p < 0).sum()),
    }).round(2)
    summary.index.name = "year"
    print("\nYearly check:")
    print(summary.to_string())


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    table = build_hourly_table()
    print_summary(table)

    table.to_parquet(OUT_DIR / "germany_hourly.parquet")
    table.head(48).to_csv(OUT_DIR / "germany_hourly_sample.csv")
    print(f"\nSaved: {OUT_DIR / 'germany_hourly.parquet'}")