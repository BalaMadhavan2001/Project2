#!/usr/bin/env python3
import sqlite3, os

DB_PATH = os.environ.get("FINOPS_DB","./finops.db")
con = sqlite3.connect(DB_PATH)
cur = con.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS free_tier_usage (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL,
  service TEXT NOT NULL,
  usage_type TEXT NOT NULL,
  operation TEXT,
  region TEXT,
  unit TEXT,
  free_tier_type TEXT,
  description TEXT,
  actual_mtd REAL,
  forecast_m REAL,
  limit_value REAL,
  pct_mtd REAL,
  pct_forecast REAL,
  status TEXT
);
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS costs_daily (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  date TEXT NOT NULL,
  service TEXT NOT NULL,
  unblended_cost REAL DEFAULT 0,
  UNIQUE(date, service)
);
""")

con.commit()
con.close()
print(f"Initialized SQLite at {DB_PATH}")
