"""
Unit tests for src/validate.py.
They use a tiny, made-up table (48 hours), so they run in under a second
and never need the internet or the real data files.

Run from the project folder:  pytest
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import validate  # noqa: E402


def make_clean_table(hours: int = 48) -> pd.DataFrame:
    """A small, realistic and fully valid hourly table."""
    index = pd.date_range("2025-06-01", periods=hours, freq="h", tz="UTC", name="timestamp_utc")
    rng = np.random.default_rng(seed=1)
    df = pd.DataFrame(index=index)
    for col in validate.GENERATION_COLS:
        df[col] = rng.uniform(100, 5000, hours)
    hour_berlin = index.tz_convert("Europe/Berlin").hour
    df["solar"] = np.where((hour_berlin >= 6) & (hour_berlin <= 20), rng.uniform(1000, 40000, hours), 0.0)
    df["load"] = rng.uniform(40000, 70000, hours)
    df["residual_load"] = df["load"] - df["wind_onshore"] - df["wind_offshore"] - df["solar"]
    df["pumped_storage_consumption"] = rng.uniform(0, 2000, hours)
    df["price_de_lu"] = rng.uniform(-20, 200, hours)
    df["timestamp_berlin"] = index.tz_convert("Europe/Berlin")
    return df


def status_of(report: pd.DataFrame, check: str) -> str:
    return report.loc[report["check"] == check, "status"].item()


def test_clean_data_passes_everything():
    report, score = validate.run_checks(make_clean_table())
    assert (report["status"] == "PASS").all()
    assert score == 100


def test_missing_hour_is_critical():
    df = make_clean_table().drop(index=pd.Timestamp("2025-06-01 05:00", tz="UTC"))
    report, _ = validate.run_checks(df)
    assert status_of(report, "missing_hours") == "FAIL"


def test_duplicate_timestamp_is_critical():
    df = make_clean_table()
    df = pd.concat([df, df.iloc[[10]]]).sort_index()
    report, _ = validate.run_checks(df)
    assert status_of(report, "duplicate_timestamps") == "FAIL"


def test_negative_generation_is_critical():
    df = make_clean_table()
    df.iloc[3, df.columns.get_loc("wind_onshore")] = -10
    report, _ = validate.run_checks(df)
    assert status_of(report, "negative_generation") == "FAIL"


def test_missing_value_is_critical():
    df = make_clean_table()
    df.iloc[7, df.columns.get_loc("price_de_lu")] = np.nan
    report, _ = validate.run_checks(df)
    assert status_of(report, "missing_values") == "FAIL"


def test_frozen_load_is_only_a_warning():
    df = make_clean_table()
    df.iloc[10:20, df.columns.get_loc("load")] = 50000.0   # 10 identical hours
    report, score = validate.run_checks(df)
    assert status_of(report, "frozen_values") == "WARN"
    assert score < 100