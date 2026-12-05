-- 05_hourly_profile.sql
-- Average price and solar output by hour of day for each year.
-- Plotting price by hour shows the "duck curve": the midday price dip
-- deepening year after year as more solar is installed.

SELECT
    year,
    hour,
    ROUND(AVG(price), 2)                              AS avg_price,
    ROUND(AVG(solar), 0)                              AS avg_solar_mw,
    ROUND(AVG(residual_load), 0)                      AS avg_residual_load_mw,
    ROUND(AVG(CASE WHEN price < 0 THEN 1 ELSE 0 END) * 100, 1) AS pct_hours_negative
FROM hourly
GROUP BY year, hour
ORDER BY year, hour;
