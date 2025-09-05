#!/usr/bin/env python3
"""
Generate a weekly usage report from SQLite: Free Tier at-risk items + last 7 days costs.
Outputs a Markdown file.
"""
import os, sqlite3, datetime as dt, json

DB_PATH = os.environ.get("FINOPS_DB","./finops.db")
OUT = os.environ.get("FINOPS_REPORT", f"./weekly_report_{dt.date.today().isoformat()}.md")

con = sqlite3.connect(DB_PATH)
cur = con.cursor()

# Latest snapshot of free tier usage
cur.execute("""
with latest as (
  select service, usage_type, max(ts) as ts
  from free_tier_usage
  group by service, usage_type
)
select f.service, f.usage_type, f.unit, f.pct_mtd, f.pct_forecast, f.limit_value, f.actual_mtd, f.forecast_m, f.status, f.description
from free_tier_usage f
join latest l on l.service=f.service and l.usage_type=f.usage_type and l.ts=f.ts
order by case f.status when 'BREACHED' then 1 when 'AT_RISK' then 2 else 3 end, f.pct_forecast desc nulls last;
""")
free_rows = cur.fetchall()

# Last 7 days cost by service (top 10)
start = (dt.date.today() - dt.timedelta(days=7)).isoformat()
cur.execute("""
select service, round(sum(unblended_cost), 4) as cost_7d
from costs_daily
where date >= ?
group by service
having cost_7d > 0
order by cost_7d desc
limit 10;
""", (start,))
cost_rows = cur.fetchall()

lines = []
lines.append(f"# Weekly AWS Free Tier & Cost Report ({dt.date.today().isoformat()})\n")
lines.append("## Free Tier status (latest)\n")
if not free_rows:
    lines.append("_No data yet. Run pull_aws_free_tier.py first._\n")
else:
    lines.append("| Service | UsageType | Unit | %MTD | %Forecast | Limit | Actual(MTD) | Forecast(M) | Status |\n")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---|\n")
    for r in free_rows:
        svc, ut, unit, pm, pf, lim, act, fc, st, desc = r
        pm_s = f"{pm:.1f}%" if pm is not None else ""
        pf_s = f"{pf:.1f}%" if pf is not None else ""
        lines.append(f"| {svc} | {ut} | {unit or ''} | {pm_s} | {pf_s} | {lim or 0} | {act or 0} | {fc or 0} | {st} |\n")

lines.append("\n## Top 10 services by cost (last 7 days)\n")
if not cost_rows:
    lines.append("_No costs recorded in last 7 days._\n")
else:
    lines.append("| Service | Cost (USD) |\n|---|---:|\n")
    for svc, cost in cost_rows:
        lines.append(f"| {svc} | {cost} |\n")

with open(OUT,"w") as f:
    f.writelines(lines)

print(f"Wrote report to {OUT}")
