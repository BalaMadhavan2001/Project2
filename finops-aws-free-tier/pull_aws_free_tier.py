#!/usr/bin/env python3
"""
Pulls AWS Free Tier usage via the Free Tier API and recent daily costs via Cost Explorer.
Stores results into SQLite for Grafana.
"""
import os, sys, time, math, json, datetime as dt, sqlite3
import boto3
from botocore.config import Config

DB_PATH = os.environ.get("FINOPS_DB","./finops.db")
AWS_REGION = os.environ.get("AWS_REGION","us-east-1")  # CE is us-east-1; FreeTier is global

def ensure_db():
    con = sqlite3.connect(DB_PATH)
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA synchronous=NORMAL;")
    con.execute("PRAGMA foreign_keys=ON;")
    return con

def upsert_cost(con, date, service, cost):
    con.execute(
        "INSERT INTO costs_daily(date, service, unblended_cost) VALUES(?,?,?) "
        "ON CONFLICT(date, service) DO UPDATE SET unblended_cost=excluded.unblended_cost",
        (date, service, float(cost))
    )

def insert_free_tier(con, row):
    cols = ("ts","service","usage_type","operation","region","unit","free_tier_type","description",
            "actual_mtd","forecast_m","limit_value","pct_mtd","pct_forecast","status")
    con.execute(
        "INSERT INTO free_tier_usage(" + ",".join(cols) + ") VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        tuple(row[c] for c in cols)
    )

def fetch_free_tier(con):
    session = boto3.Session()
    ft = session.client("freetier", config=Config(retries={"max_attempts": 10}))
    ts = dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    next_token = None
    total = 0
    while True:
        kwargs = {}
        if next_token:
            kwargs["nextToken"] = next_token
        resp = ft.get_free_tier_usage(**kwargs)
        usages = resp.get("freeTierUsages", [])
        for u in usages:
            limit_val = float(u.get("limit", 0) or 0)
            actual = float(u.get("actualUsageAmount", 0) or 0)
            forecast = float(u.get("forecastedUsageAmount", 0) or 0)
            pct_mtd = (actual / limit_val * 100.0) if limit_val > 0 else None
            pct_forecast = (forecast / limit_val * 100.0) if limit_val > 0 else None

            # Alert logic
            status = "OK"
            if limit_val > 0:
                if (pct_forecast and pct_forecast >= 95) or (pct_mtd and pct_mtd >= 85):
                    status = "AT_RISK"
                if (pct_forecast and pct_forecast >= 105) or (pct_mtd and pct_mtd >= 100):
                    status = "BREACHED"

            row = {
                "ts": ts,
                "service": u.get("service",""),
                "usage_type": u.get("usageType",""),
                "operation": u.get("operation",""),
                "region": u.get("region",""),
                "unit": u.get("unit",""),
                "free_tier_type": u.get("freeTierType",""),
                "description": u.get("description",""),
                "actual_mtd": actual,
                "forecast_m": forecast,
                "limit_value": limit_val,
                "pct_mtd": pct_mtd,
                "pct_forecast": pct_forecast,
                "status": status,
            }
            insert_free_tier(con, row)
            total += 1

        next_token = resp.get("nextToken")
        if not next_token:
            break
    return total

def fetch_costs(con, days=14):
    end = dt.date.today()
    start = end - dt.timedelta(days=days)
    session = boto3.Session(region_name=AWS_REGION)
    ce = session.client("ce", region_name="us-east-1", config=Config(retries={"max_attempts": 10}))
    resp = ce.get_cost_and_usage(
        TimePeriod={"Start": start.isoformat(), "End": end.isoformat()},
        Granularity="DAILY",
        Metrics=["UnblendedCost"],
        GroupBy=[{"Type":"DIMENSION","Key":"SERVICE"}],
    )
    for day in resp.get("ResultsByTime", []):
        date = day["TimePeriod"]["Start"]
        for group in day.get("Groups", []):
            service = group["Keys"][0]
            amount = group["Metrics"]["UnblendedCost"]["Amount"]
            try:
                val = float(amount)
            except:
                val = 0.0
            upsert_cost(con, date, service, val)

def main():
    con = ensure_db()
    created = fetch_free_tier(con)
    fetch_costs(con, days=14)
    con.commit()
    con.close()
    print(f"Inserted {created} free tier rows and updated cost data. DB={DB_PATH}")

if __name__ == "__main__":
    main()
