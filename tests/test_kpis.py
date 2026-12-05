"""
Tests for Module 3 (src/kpis.py).

Builds a tiny fake dataset where the correct answers are known by hand,
writes it to a temporary parquet file and checks the SQL results.
"""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import kpis  # noqa: E402


def make_two_days(tmp_path: Path) -> Path:
    """48 hours (2 days, Berlin time) with simple, hand-checkable numbers."""
    idx_berlin = pd.date_range("2025-06-01 00:00", periods=48, freq="h", tz="Europe/Berlin")
    hour = idx_berlin.hour

    # price: 100 EUR at night, -10 EUR between 11:00 and 14:59
    price = [-10.0 if 11 <= h <= 14 else 100.0 for h in hour]
    # solar: 1000 MW between 08:00 and 17:59, else 0
    solar = [1000.0 if 8 <= h <= 17 else 0.0 for h in hour]

    df = pd.DataFrame(
        {
            "price_de_lu": price,
            "load": 50000.0,
            "residual_load": 40000.0,
            "solar": solar,
            "wind_onshore": 5000.0,
            "wind_offshore": 1000.0,
            "total_generation": 45000.0,
            "renewable_generation": 20000.0,
        },
        index=idx_berlin.tz_convert("UTC").rename("timestamp_utc"),
    )
    path = tmp_path / "fake.parquet"
    df.to_parquet(path)
    return path


@pytest.fixture
def con(tmp_path):
    return kpis.connect(make_two_days(tmp_path))


def test_local_time_is_berlin(con):
    # first row must be midnight Berlin time, whatever timezone this PC uses
    first = con.execute("SELECT hour, day FROM hourly ORDER BY timestamp_utc LIMIT 1").fetchone()
    assert first[0] == 0
    assert str(first[1]) == "2025-06-01"


def test_negative_hours(con):
    yearly = kpis.run_query(con, "01_yearly_kpis")
    assert yearly.loc[0, "negative_hours"] == 8  # 4 hours x 2 days


def test_solar_capture_rate(con):
    yearly = kpis.run_query(con, "01_yearly_kpis")
    # baseload: (20 h * 100 + 4 h * -10) / 24 = 81.667
    # solar capture: (6 h * 100 + 4 h * -10) / 10 = 56.0
    assert yearly.loc[0, "baseload_price"] == pytest.approx(81.67, abs=0.01)
    assert yearly.loc[0, "solar_capture_price"] == pytest.approx(56.0, abs=0.01)
    assert yearly.loc[0, "solar_capture_rate"] == pytest.approx(56.0 / 81.667, abs=0.001)


def test_solar_share_in_negative(con):
    exposure = kpis.run_query(con, "03_negative_price_exposure")
    # 4 of 10 solar hours are negative -> 40 %
    assert exposure.loc[0, "solar_share_in_negative_pct"] == pytest.approx(40.0)
    assert exposure.loc[0, "longest_negative_run_h"] == 4


def test_battery_spread(con):
    spreads = kpis.run_query(con, "04_battery_spreads")
    # every day: max 100, min -10 -> 1h spread 110
    assert spreads.loc[0, "avg_spread_1h"] == pytest.approx(110.0)
    assert spreads.loc[0, "days"] == 2

def test_zero_price_is_not_negative(tmp_path):
    # one hour at exactly 0 EUR: must count as zero-price, NOT as negative
    path = make_two_days(tmp_path)
    df = pd.read_parquet(path)
    df.iloc[20, df.columns.get_loc("price_de_lu")] = 0.0
    df.to_parquet(path)

    yearly = kpis.run_query(kpis.connect(path), "01_yearly_kpis")
    assert yearly.loc[0, "negative_hours"] == 8
    assert yearly.loc[0, "zero_price_hours"] == 1