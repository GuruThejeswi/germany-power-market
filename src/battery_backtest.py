"""
Module 4 - Battery backtest on real German prices, 2021-2025.

For every day, runs the battery optimisation (src/battery.py) on that day's
real day-ahead prices, for a 1-hour, 2-hour and 4-hour battery (all 1 MW).
Perfect foresight: the result is the MAXIMUM a battery could have earned
from day-ahead arbitrage alone.

Run from the project root:
    python src/battery_backtest.py
"""

import time
from pathlib import Path

import pandas as pd

from battery import optimise_day

PROJECT_DIR = Path(__file__).resolve().parents[1]
PARQUET_PATH = PROJECT_DIR / "data" / "processed" / "germany_hourly.parquet"
OUTPUT_DIR = PROJECT_DIR / "reports" / "tables"

# Battery settings (all 1 MW, so results are "per MW")
POWER_MW = 1.0
DURATIONS_H = [1, 2, 4]          # energy_mwh = power x duration
EFFICIENCY = 0.88                # round-trip efficiency, typical for lithium-ion


def run_backtest(df: pd.DataFrame) -> pd.DataFrame:
    """Return one row per day with the optimal revenue of each battery size."""
    df = df.copy()
    df["day"] = df["timestamp_berlin"].dt.date

    rows = []
    for day, day_data in df.groupby("day"):
        prices = day_data["price_de_lu"].tolist()   # 24 values (23/25 on clock-change days)
        row = {"day": day, "year": day.year}
        for duration in DURATIONS_H:
            revenue, _ = optimise_day(prices, POWER_MW, POWER_MW * duration, EFFICIENCY)
            row[f"revenue_{duration}h"] = revenue
        rows.append(row)
    return pd.DataFrame(rows)


def yearly_summary(daily: pd.DataFrame) -> pd.DataFrame:
    """Sum daily revenue per year -> EUR per MW per year (shown in thousand EUR)."""
    cols = [f"revenue_{d}h" for d in DURATIONS_H]
    summary = daily.groupby("year")[cols].sum() / 1000
    summary.columns = [f"{d}h_battery_keur_per_mw" for d in DURATIONS_H]
    return summary.round(1).reset_index()


def main() -> None:
    df = pd.read_parquet(PARQUET_PATH)
    print(f"Optimising {df['timestamp_berlin'].dt.date.nunique()} days x {len(DURATIONS_H)} battery sizes ...")

    start = time.time()
    daily = run_backtest(df)
    print(f"Done in {time.time() - start:.0f} seconds.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    daily.to_csv(OUTPUT_DIR / "06_battery_daily_revenue.csv", index=False)
    summary = yearly_summary(daily)
    summary.to_csv(OUTPUT_DIR / "07_battery_yearly_revenue.csv", index=False)

    print("\nDay-ahead arbitrage revenue, perfect foresight, 1 MW, efficiency", EFFICIENCY)
    print("(thousand EUR per MW per year)")
    print(summary.to_string(index=False))
    print("\nSource: Bundesnetzagentur | SMARD.de (CC BY 4.0)")


if __name__ == "__main__":
    main()
