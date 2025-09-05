-- Timeseries: % of Free Tier used (MTD) by service
-- Panel query:
-- SELECT ts as "time", service, pct_mtd as value
-- FROM free_tier_usage
-- WHERE $__timeFilter(ts) AND service IN ($service)
-- ORDER BY ts;

-- Table: At-risk & breached (latest snapshot)
-- SELECT f.service, f.usage_type, f.unit, round(f.pct_mtd,1) as pct_mtd, round(f.pct_forecast,1) as pct_forecast, f.limit_value, f.actual_mtd, f.forecast_m, f.status
-- FROM free_tier_usage f
-- JOIN (SELECT service, usage_type, max(ts) AS ts FROM free_tier_usage GROUP BY service, usage_type) latest
--   ON latest.service=f.service AND latest.usage_type=f.usage_type AND latest.ts=f.ts
-- WHERE f.status IN ('AT_RISK','BREACHED')
-- ORDER BY case f.status when 'BREACHED' then 1 when 'AT_RISK' then 2 else 3 end, f.pct_forecast DESC;

-- Bar: Last 7 days real spend by service
-- SELECT date as "time", service, unblended_cost as value
-- FROM costs_daily
-- WHERE $__timeFilter(date)
-- ORDER BY date;
