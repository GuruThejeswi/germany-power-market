"""
validate.py - Module 2 of the Germany power market project (v2)

Runs data-quality checks on the clean hourly table from load_smard.py.
CRITICAL problems stop the pipeline (exit code 1), so wrong numbers are
never published. WARNINGS are reported but do not stop it.

Input : data/processed/germany_hourly.parquet
Output: data/processed/quality_report.csv   (one row per check)
        printed summary + data-quality score

Run from the project folder:  python src/validate.py
"""

import sys
from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_FILE = PROJECT_DIR / "data" / "processed" / "germany_hourly.parquet"
REPORT_FILE = PROJECT_DIR / "data" / "processed" / "quality_report.csv"

GENERATION_COLS = [
    "biomass", "hydro", "wind_offshore", "wind_onshore", "solar", "other_renewables",
    "nuclear", "lignite", "hard_coal", "gas", "pumped_storage", "other_conventional",
]

# Plausibility limits (German market, hourly values)
PRICE_MIN, PRICE_MAX = -500.0, 5000.0   # EUR/MWh, wider than any 2021-2025 hourly price
LOAD_MIN, LOAD_MAX = 25_000.0, 90_000.0   # MWh per hour (German grid load)
FROZEN_HOURS = 6                          # same value this many hours in a row = suspicious
RESIDUAL_TOLERANCE = 0.02                 # 2 % tolerance for the residual-load identity


# ---------------------------------------------------------------------------
# Each check returns (number_of_problem_rows, boolean_mask_or_None, detail_text)
# ---------------------------------------------------------------------------
def check_missing_hours(df: pd.DataFrame):
    """Every UTC hour between first and last timestamp must exist exactly once."""
    expected = pd.date_range(df.index.min(), df.index.max(), freq="h", tz="UTC")
    missing = expected.difference(df.index)
    detail = f"first missing: {missing[:3].tolist()}" if len(missing) else "complete hourly series"
    return len(missing), None, detail


def check_duplicates(df: pd.DataFrame):
    mask = pd.Series(df.index.duplicated(keep=False), index=df.index)
    return int(mask.sum()), mask, "duplicate UTC timestamps"


def check_missing_values(df: pd.DataFrame):
    mask = df.drop(columns=["timestamp_berlin"], errors="ignore").isna().any(axis=1)
    cols = df.columns[df.isna().any()].tolist()
    return int(mask.sum()), mask, f"columns with gaps: {cols}" if cols else "no missing values"


def check_negative_generation(df: pd.DataFrame):
    mask = (df[GENERATION_COLS] < 0).any(axis=1)
    return int(mask.sum()), mask, "generation must be >= 0 MWh"


def check_price_range(df: pd.DataFrame):
    mask = (df["price_de_lu"] < PRICE_MIN) | (df["price_de_lu"] > PRICE_MAX)
    return int(mask.sum()), mask, f"price outside {PRICE_MIN}..{PRICE_MAX} EUR/MWh"


def check_load_range(df: pd.DataFrame):
    mask = (df["load"] < LOAD_MIN) | (df["load"] > LOAD_MAX)
    return int(mask.sum()), mask, f"load outside {LOAD_MIN:,.0f}..{LOAD_MAX:,.0f} MWh"


def check_frozen_values(df: pd.DataFrame, columns=("load", "wind_onshore", "price_de_lu")):
    """A sensor or feed that stops updating repeats the same value for hours."""
    mask = pd.Series(False, index=df.index)
    for col in columns:
        s = df[col]
        run_id = (s != s.shift()).cumsum()                 # new id whenever the value changes
        run_len = s.groupby(run_id).transform("size")      # length of each run of equal values
        mask |= run_len >= FROZEN_HOURS
    return int(mask.sum()), mask, f"same value >= {FROZEN_HOURS} h in a row ({', '.join(columns)})"


def check_residual_load(df: pd.DataFrame):
    """SMARD defines residual load = grid load - wind onshore - wind offshore - solar."""
    expected = df["load"] - df["wind_onshore"] - df["wind_offshore"] - df["solar"]
    rel_error = (df["residual_load"] - expected).abs() / df["load"]
    mask = rel_error > RESIDUAL_TOLERANCE
    return int(mask.sum()), mask, f"residual load differs > {RESIDUAL_TOLERANCE:.0%} from load - wind - solar"


def check_solar_at_night(df: pd.DataFrame):
    """Solar should be near zero between 23:00 and 03:00 German time."""
    hour = df["timestamp_berlin"].dt.hour
    night = hour.isin([23, 0, 1, 2])
    mask = night & (df["solar"] > 500)
    return int(mask.sum()), mask, "solar > 500 MWh between 23:00 and 03:00"


# (name, function, severity)
CHECKS = [
    ("missing_hours", check_missing_hours, "CRITICAL"),
    ("duplicate_timestamps", check_duplicates, "CRITICAL"),
    ("missing_values", check_missing_values, "CRITICAL"),
    ("negative_generation", check_negative_generation, "CRITICAL"),
    ("price_out_of_range", check_price_range, "CRITICAL"),
    ("load_out_of_range", check_load_range, "WARNING"),
    ("frozen_values", check_frozen_values, "WARNING"),
    ("residual_load_mismatch", check_residual_load, "WARNING"),
    ("solar_at_night", check_solar_at_night, "WARNING"),
]


def run_checks(df: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Run all checks. Returns the report table and the data-quality score (0-100 %)."""
    rows = []
    any_problem = pd.Series(False, index=df.index)
    for name, func, severity in CHECKS:
        n, mask, detail = func(df)
        if mask is not None:
            any_problem |= mask.reindex(df.index, fill_value=False)
        rows.append({
            "check": name,
            "severity": severity,
            "problem_rows": n,
            "status": "PASS" if n == 0 else ("FAIL" if severity == "CRITICAL" else "WARN"),
            "detail": detail,
        })
    report = pd.DataFrame(rows)
    score = 100 * (1 - any_problem.mean())
    return report, score


if __name__ == "__main__":
    if not DATA_FILE.exists():
        sys.exit(f"{DATA_FILE} not found. Run  python src/load_smard.py  first.")

    data = pd.read_parquet(DATA_FILE)
    report, score = run_checks(data)

    print(report.to_string(index=False))
    print(f"\nData-quality score: {score:.2f} % of hours pass all row-level checks")
    report.to_csv(REPORT_FILE, index=False)
    print(f"Report saved: {REPORT_FILE}")

    if (report["status"] == "FAIL").any():
        print("\nCRITICAL problems found - pipeline stopped. Fix the data before continuing.")
        sys.exit(1)
    print("\nNo critical problems - data can be used.")