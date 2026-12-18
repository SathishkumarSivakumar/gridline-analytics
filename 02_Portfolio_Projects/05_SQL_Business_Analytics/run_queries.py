"""
Runs all 15 SQL queries in queries.sql against business_analytics.db,
prints summary tables, and exports each query result as a CSV in query_outputs/.
"""
import csv
import os
import re
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "business_analytics.db")
SQL_PATH = os.path.join(BASE_DIR, "queries.sql")
OUT_DIR = os.path.join(BASE_DIR, "query_outputs")
os.makedirs(OUT_DIR, exist_ok=True)


def run_all_queries():
    conn = sqlite3.connect(DB_PATH)
    with open(SQL_PATH, "r", encoding="utf-8") as f:
        sql_text = f.read()

    blocks = [b.strip() for b in sql_text.split(";") if b.strip()]
    executed = 0
    for block in blocks:
        lines = block.splitlines()
        title_line = next((ln for ln in lines if ln.strip().startswith("-- Q")), None)
        sql_lines = [ln for ln in lines if not ln.strip().startswith("--")]
        stmt = "\n".join(sql_lines).strip()
        if not stmt:
            continue
        executed += 1
        cur = conn.execute(stmt)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()

        label = title_line.replace("-- ", "") if title_line else f"Q{executed}"
        safe_name = re.sub(r"[^a-zA-Z0-9_]+", "_", label)[:45].strip("_")
        out_csv = os.path.join(OUT_DIR, f"{executed:02d}_{safe_name}.csv")
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)

        print(f"[{executed:02d}] {label} -> {len(rows)} rows")
        for r in rows[:3]:
            print("    ", r)

    conn.close()
    print(f"Successfully executed and exported {executed} SQL queries to {OUT_DIR}")


if __name__ == "__main__":
    run_all_queries()
