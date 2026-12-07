"""
Module 4 - Battery backtest on real German prices, 2021-2025.

For every day and for a 1-hour, 2-hour and 4-hour battery (all 1 MW), two cases:

1. Perfect foresight: the battery plans with the day's REAL prices.
   -> the MAXIMUM it could have earned (upper bound).
2. Naive forecast: the battery plans with YESTERDAY's prices (it cannot see
   the future), then that plan is paid at TODAY's real prices.
   -> a realistic, simple baseline.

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


def forecast_from_yesterday(yesterday: pd.DataFrame, today: pd.DataFrame) -> list:
    """Naive forecast: today's price at hour H = yesterday's price at hour H.
    Handles clock-change days (23 or 25 hours) by matching on the local hour."""
    by_hour = yesterday.groupby("hour")["price_de_lu"].mean()
    return [float(by_hour.get(h, by_hour.mean())) for h in today["hour"]]


def realised_revenue(schedule, actual_prices) -> float:
    """Money a schedule actually earns when paid at the real prices."""
    return round(sum(p * (discharge - charge) for p, (_, charge, discharge, _) in zip(actual_prices, schedule)), 2)


def run_backtest(df: pd.DataFrame) -> pd.DataFrame:
    """Return one row per day: perfect-foresight and naive-forecast revenue per battery size."""
    df = df.copy()
    df["day"] = df["timestamp_berlin"].dt.date
    df["hour"] = df["timestamp_berlin"].dt.hour

    rows = []
    yesterday = None
    for day, today in df.groupby("day"):
        prices = today["price_de_lu"].tolist()   # 24 values (23/25 on clock-change days)
        row = {"day": day, "year": day.year}
        for duration in DURATIONS_H:
            energy = POWER_MW * duration
            # 1. perfect foresight
            revenue, _ = optimise_day(prices, POWER_MW, energy, EFFICIENCY)
            row[f"perfect_{duration}h"] = revenue
            # 2. naive forecast (no forecast exists for the very first day)
            if yesterday is not None:
                forecast = forecast_from_yesterday(yesterday, today)
                _, plan = optimise_day(forecast, POWER_MW, energy, EFFICIENCY)
                row[f"forecast_{duration}h"] = realised_revenue(plan, prices)
        rows.append(row)
        yesterday = today
    return pd.DataFrame(rows)


def yearly_summary(daily: pd.DataFrame) -> pd.DataFrame:
    """Sum daily revenue per year -> thousand EUR per MW per year, plus capture share."""
    yearly = daily.groupby("year").sum(numeric_only=True) / 1000
    summary = pd.DataFrame(index=yearly.index)
    for d in DURATIONS_H:
        summary[f"perfect_{d}h"] = yearly[f"perfect_{d}h"].round(1)
        summary[f"forecast_{d}h"] = yearly[f"forecast_{d}h"].round(1)
        summary[f"captured_{d}h_pct"] = (yearly[f"forecast_{d}h"] / yearly[f"perfect_{d}h"] * 100).round(0)
    return summary.reset_index()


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

    print("\nDay-ahead arbitrage revenue, 1 MW, efficiency", EFFICIENCY, "(thousand EUR per MW per year)")
    print("perfect  = battery knows the real prices (maximum possible)")
    print("forecast = battery plans with yesterday's prices (realistic baseline)")
    print("captured = forecast / perfect\n")
    print(summary.to_string(index=False))
    print("\nSource: Bundesnetzagentur | SMARD.de (CC BY 4.0)")


if __name__ == "__main__":
    main()
