-- 02_capture_rates_monthly.sql
-- Monthly capture rates: shows the seasonal pattern (solar is hit hardest
-- in spring/summer, when sunny weekends push prices below zero).

SELECT
    year,
    month,
    make_date(year, month, 1)                                       AS month_start,
    ROUND(AVG(price), 2)                                            AS baseload_price,
    ROUND(SUM(solar * price) / NULLIF(SUM(solar), 0), 2)            AS solar_capture_price,
    ROUND(SUM(solar * price) / NULLIF(SUM(solar), 0) / NULLIF(AVG(price), 0), 3)               AS solar_capture_rate,
    ROUND(SUM(wind * price) / NULLIF(SUM(wind), 0) / NULLIF(AVG(price), 0), 3)                 AS wind_capture_rate,
    COUNT(*) FILTER (WHERE price < 0)                               AS negative_hours,
    ROUND(SUM(solar) / 1e6, 2)                                      AS solar_twh
FROM hourly
GROUP BY year, month
ORDER BY year, month;
