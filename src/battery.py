"""
Module 4 - Battery optimisation (one day, perfect foresight).

Question: if a battery knew the day's prices, when should it charge and
discharge to earn the most money?

Run from the project root:
    python src/battery.py
"""

import pulp


def optimise_day(prices, power_mw=1.0, energy_mwh=2.0, efficiency=0.9):
    """Return (revenue in EUR, schedule) for one day of hourly prices."""
    hours = range(len(prices))
    eta = efficiency ** 0.5  # round-trip 90 % -> ~94.9 % in, ~94.9 % out

    # 1. The problem: we want to MAXIMISE money
    model = pulp.LpProblem("battery", pulp.LpMaximize)

    # 2. Decision variables: what the solver is allowed to choose each hour
    charge = model.add_variable_dict("charge", hours, lowBound=0, upBound=power_mw)        # MW bought
    discharge = model.add_variable_dict("discharge", hours, lowBound=0, upBound=power_mw)  # MW sold
    soc = model.add_variable_dict("soc", hours, lowBound=0, upBound=energy_mwh)            # MWh stored
    # NEW in step 2: an on/off switch per hour (1 = charging mode, 0 = discharging mode)
    is_charging = model.add_variable_dict("is_charging", hours, cat="Binary")

    # 3. Objective: money earned = price x (sold - bought), summed over the day
    model += pulp.lpSum(prices[h] * (discharge[h] - charge[h]) for h in hours)

    # 4. Constraints: the physics of the battery
    for h in hours:
        previous = 0 if h == 0 else soc[h - 1]                      # start the day empty
        model += soc[h] == previous + charge[h] * eta - discharge[h] / eta
        # NEW: charge only in charging mode, discharge only in discharging mode
        model += charge[h] <= power_mw * is_charging[h]
        model += discharge[h] <= power_mw * (1 - is_charging[h])
    model += soc[len(prices) - 1] == 0                              # end the day empty

    # 5. Solve
    model.solve(pulp.HiGHS(msg=False))

    revenue = round(pulp.value(model.objective), 2)
    schedule = [
        (prices[h], round(charge[h].value(), 2), round(discharge[h].value(), 2), round(soc[h].value(), 2))
        for h in hours
    ]
    return revenue, schedule


if __name__ == "__main__":
    # Toy day with 4 hours, where we can work out the answer by hand
    test_prices = [10, 50, 20, 100]
    revenue, schedule = optimise_day(test_prices, power_mw=1, energy_mwh=1, efficiency=1.0)
    print("Normal day - revenue:", revenue)
    for row in schedule:
        print(row)

    # Negative-price day: before step 2 the battery "cheated" here
    revenue, schedule = optimise_day([-50, -50, -50, -50], power_mw=1, energy_mwh=2, efficiency=0.81)
    print("\nNegative day - revenue:", revenue)
    print("price | charge | discharge | soc")
    for row in schedule:
        print(row)
