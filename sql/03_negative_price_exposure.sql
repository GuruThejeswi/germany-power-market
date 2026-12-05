-- 03_negative_price_exposure.sql
-- "Section 51 EEG exposure": how much solar and wind energy was produced in
-- hours with a negative day-ahead price.
-- Since 25 Feb 2025, NEW PV systems (>= 2 kWp, with smart meter) receive no
-- EEG feed-in payment in negative-price periods. This query shows how big
-- that exposure would have been in each year, using the national fleet as a proxy.
-- Note: SMARD hourly data; since Oct 2025 the market settles in 15-minute
-- intervals, so hourly figures slightly understate negative periods.

SELECT
    year,
    COUNT(*) FILTER (WHERE price < 0)                                       AS negative_hours,
    COUNT(*) FILTER (WHERE price < 0 AND hour BETWEEN 10 AND 16)            AS negative_hours_midday,
    ROUND(SUM(solar) FILTER (WHERE price < 0) / 1e6, 2)                     AS solar_twh_in_negative,
    ROUND(SUM(solar) FILTER (WHERE price < 0) / SUM(solar) * 100, 1)        AS solar_share_in_negative_pct,
    ROUND(SUM(wind)  FILTER (WHERE price < 0) / SUM(wind)  * 100, 1)        AS wind_share_in_negative_pct,
    ROUND(AVG(price) FILTER (WHERE price < 0), 2)                           AS avg_negative_price,
    -- longest run of consecutive negative hours in the year
    (SELECT MAX(run_len) FROM (
        SELECT COUNT(*) AS run_len
        FROM (
            SELECT year AS y, price,
                   SUM(CASE WHEN price < 0 THEN 0 ELSE 1 END)
                       OVER (ORDER BY timestamp_utc) AS grp
            FROM hourly
        ) r
        WHERE r.price < 0 AND r.y = h.year
        GROUP BY grp
    ))                                                                      AS longest_negative_run_h
FROM hourly h
GROUP BY year
ORDER BY year;
