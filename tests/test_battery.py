"""Tests for Module 4 (src/battery.py): small days where the answer is known."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from battery import optimise_day  # noqa: E402


def test_toy_day_revenue():
    # buy 10 -> sell 50 (+40), buy 20 -> sell 100 (+80) = 120
    revenue, _ = optimise_day([10, 50, 20, 100], power_mw=1, energy_mwh=1, efficiency=1.0)
    assert revenue == pytest.approx(120.0)


def test_losses_reduce_revenue():
    perfect, _ = optimise_day([10, 50, 20, 100], power_mw=1, energy_mwh=1, efficiency=1.0)
    lossy, _ = optimise_day([10, 50, 20, 100], power_mw=1, energy_mwh=1, efficiency=0.9)
    assert lossy < perfect


def test_cannot_sell_before_buying():
    # most expensive hour first: battery is empty, so it cannot use it
    revenue, schedule = optimise_day([100, 20, 50, 10], power_mw=1, energy_mwh=1, efficiency=1.0)
    assert schedule[0][2] == 0          # no discharge in hour 1
    assert revenue == pytest.approx(30.0)


def test_no_charge_and_discharge_in_same_hour():
    _, schedule = optimise_day([-50, -50, -50, -50], power_mw=1, energy_mwh=2, efficiency=0.81)
    for price, charge, discharge, soc in schedule:
        assert charge == 0 or discharge == 0


def test_battery_ends_empty():
    _, schedule = optimise_day([30, 5, 80, 60, 10, 90], power_mw=1, energy_mwh=2, efficiency=0.9)
    assert schedule[-1][3] == pytest.approx(0, abs=1e-6)


def test_perfect_forecast_earns_the_maximum():
    # if the "forecast" equals the real prices, realised revenue = optimal revenue
    from battery_backtest import realised_revenue
    prices = [30, 5, 80, 60, 10, 90]
    best, plan = optimise_day(prices, power_mw=1, energy_mwh=2, efficiency=0.9)
    assert realised_revenue(plan, prices) == pytest.approx(best, abs=0.05)


def test_wrong_forecast_earns_less():
    from battery_backtest import realised_revenue
    real = [10, 50, 20, 100]
    wrong_forecast = [100, 20, 50, 10]      # pattern completely reversed
    best, _ = optimise_day(real, power_mw=1, energy_mwh=1, efficiency=1.0)
    _, plan = optimise_day(wrong_forecast, power_mw=1, energy_mwh=1, efficiency=1.0)
    assert realised_revenue(plan, real) < best
