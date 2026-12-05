-- 00_hourly_view.sql
-- Base view that every KPI query reads from.
-- Converts UTC to Berlin local time EXPLICITLY, so results never depend on
-- the timezone of the laptop running the code (e.g. India vs Germany).

CREATE OR REPLACE VIEW hourly AS
SELECT
    timestamp_utc,
    (timestamp_utc AT TIME ZONE 'Europe/Berlin')                  AS ts_local,
    year(timestamp_utc AT TIME ZONE 'Europe/Berlin')              AS year,
    month(timestamp_utc AT TIME ZONE 'Europe/Berlin')             AS month,
    CAST(timestamp_utc AT TIME ZONE 'Europe/Berlin' AS DATE)      AS day,
    hour(timestamp_utc AT TIME ZONE 'Europe/Berlin')              AS hour,
    price_de_lu                                                   AS price,      -- EUR/MWh
    load,                                                                        -- MW (= MWh per hour)
    residual_load,
    solar,
    wind_onshore,
    wind_offshore,
    wind_onshore + wind_offshore                                  AS wind,
    total_generation,
    renewable_generation
FROM read_parquet('{parquet_path}');
