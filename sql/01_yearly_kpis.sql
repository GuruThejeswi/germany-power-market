-- 01_yearly_kpis.sql
-- One row per year: prices, renewable share and capture rates.
--
-- Capture price  = volume-weighted price a technology actually earned
--                = SUM(generation * price) / SUM(generation)
-- Capture rate   = capture price / baseload (simple average) price
--                  1.00 = earns the average price, 0.60 = earns 40% less ("cannibalisation")
-- All MW values are hourly averages, so SUM(MW) over hours = MWh.

SELECT
    year,
    COUNT(*)                                                        AS hours,
    ROUND(SUM(total_generation) / 1e6, 1)                           AS generation_twh,
    ROUND(SUM(renewable_generation) / SUM(total_generation) * 100, 1) AS renewable_share_pct,

    ROUND(AVG(price), 2)                                            AS baseload_price,
    ROUND(SUM(load * price) / SUM(load), 2)                         AS load_weighted_price,

    ROUND(SUM(solar * price) / SUM(solar), 2)                       AS solar_capture_price,
    ROUND(SUM(wind_onshore * price) / SUM(wind_onshore), 2)         AS wind_on_capture_price,
    ROUND(SUM(wind_offshore * price) / SUM(wind_offshore), 2)       AS wind_off_capture_price,

    ROUND(SUM(solar * price) / SUM(solar) / AVG(price), 3)          AS solar_capture_rate,
    ROUND(SUM(wind_onshore * price) / SUM(wind_onshore) / AVG(price), 3)   AS wind_on_capture_rate,
    ROUND(SUM(wind_offshore * price) / SUM(wind_offshore) / AVG(price), 3) AS wind_off_capture_rate,

    COUNT(*) FILTER (WHERE price < 0)                               AS negative_hours,
    COUNT(*) FILTER (WHERE price = 0)                               AS zero_price_hours,
    ROUND(MIN(price), 2)                                            AS min_price,
    ROUND(MAX(price), 2)                                            AS max_price,
    ROUND(STDDEV_SAMP(price), 2)                                    AS price_volatility
FROM hourly
GROUP BY year
ORDER BY year;
