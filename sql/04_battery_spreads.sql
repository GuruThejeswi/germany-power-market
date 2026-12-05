-- 04_battery_spreads.sql
-- Daily price spreads = the raw material of battery arbitrage revenue.
-- For each day: average of the N most expensive hours minus average of the
-- N cheapest hours, for N = 1, 2, 4 (a 1h, 2h and 4h battery, one cycle/day).
--
-- This is an UPPER-BOUND PROXY: it ignores that charging must happen before
-- discharging, and ignores efficiency losses. Module 4 (PuLP optimisation)
-- replaces it with an exact schedule.

WITH ranked AS (
    SELECT
        day,
        year,
        price,
        ROW_NUMBER() OVER (PARTITION BY day ORDER BY price DESC) AS rank_high,
        ROW_NUMBER() OVER (PARTITION BY day ORDER BY price ASC)  AS rank_low
    FROM hourly
),
daily AS (
    SELECT
        day,
        year,
        MAX(price) - MIN(price)                                              AS spread_1h,
        AVG(price) FILTER (WHERE rank_high <= 2) - AVG(price) FILTER (WHERE rank_low <= 2) AS spread_2h,
        AVG(price) FILTER (WHERE rank_high <= 4) - AVG(price) FILTER (WHERE rank_low <= 4) AS spread_4h
    FROM ranked
    GROUP BY day, year
)
SELECT
    year,
    COUNT(*)                                  AS days,
    ROUND(AVG(spread_1h), 2)                  AS avg_spread_1h,
    ROUND(AVG(spread_2h), 2)                  AS avg_spread_2h,
    ROUND(AVG(spread_4h), 2)                  AS avg_spread_4h,
    ROUND(MEDIAN(spread_4h), 2)               AS median_spread_4h,
    COUNT(*) FILTER (WHERE spread_4h > 100)   AS days_spread_4h_over_100,
    -- rough gross revenue per MW of a 2h battery: 2 MWh/day * spread * days
    ROUND(SUM(spread_2h) * 2 / 1000, 1)       AS proxy_revenue_2h_keur_per_mw
FROM daily
GROUP BY year
ORDER BY year;
