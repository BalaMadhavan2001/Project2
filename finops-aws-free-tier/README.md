# FinOps Dashboard – AWS Free Tier Usage Tracker (Python + SQLite + Grafana)

This repo gives you ready-to-run scripts and a simple Grafana dashboard to watch your AWS Free Tier usage _before_ you get billed.

## 0) Prereqs
- Enable **Cost Explorer** in the Billing console (populates in ~24h).
- Create an IAM user/role with the policy in `policy/aws-finops-readonly.json` and attach it.
- Configure AWS credentials locally (`aws configure`) or on the host running the scripts.
- Python 3.10+, `pip install -r requirements.txt`.

## 1) Initialize the SQLite DB
```
export FINOPS_DB=$(pwd)/finops.db
python3 init_db.py
```

## 2) Pull data (Free Tier + Cost Explorer)
```
export FINOPS_DB=$(pwd)/finops.db
python3 pull_aws_free_tier.py
```

This will:
- Call **GetFreeTierUsage** and store a snapshot of your free-tier usage and forecast.
- Call **Cost Explorer GetCostAndUsage** for the last 14 days (daily, by service) to detect any real spend.
- Insert results into tables: `free_tier_usage` and `costs_daily`.

### Suggested schedule (cron)
```
# Every morning 06:15 IST
15 6 * * * FINOPS_DB=/opt/finops/finops.db /usr/bin/python3 /opt/finops/pull_aws_free_tier.py >> /var/log/finops.log 2>&1
```

## 3) Grafana
- Optional: use docker compose to run Grafana with the **SQLite** plugin.
```
docker compose up -d
```
- In Grafana: Add **Data source** = SQLite and point the path to `/var/lib/grafana/finops.db` (as mounted in compose).
- Import `grafana/dashboard.json`.

## 4) Weekly report
```
export FINOPS_DB=$(pwd)/finops.db
python3 weekly_report.py
```
It writes `weekly_report_YYYY-MM-DD.md` in the current directory.

## 5) Alert logic (used in `pull_aws_free_tier.py`)
- **AT_RISK**: forecasted usage ≥ 95% _or_ month-to-date usage ≥ 85% of the free-tier limit.
- **BREACHED**: forecasted usage ≥ 105% _or_ month-to-date usage ≥ 100% of the limit.
- Any **non-zero cost** in `costs_daily` indicates you have started incurring spend; build a Grafana alert on a panel that sums `unblended_cost` > 0.

## Handy queries (see `grafana/queries.sql`)
- Time series: % of Free Tier used by service
- Table: Latest at-risk/breached
- Time series: Daily spend by service

---
Tip: you can also create a **zero-spend budget** in AWS Budgets to get email alerts as a safety net.
