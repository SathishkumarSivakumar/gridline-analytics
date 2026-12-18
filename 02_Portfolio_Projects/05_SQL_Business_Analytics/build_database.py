"""
Project 5: SQL Business Analytics (SaaS + Subscription + B2B Commerce)
Builds business_analytics.db (SQLite) with customers, subscriptions, invoices,
and support_tickets, then runs 15 analytical SQL queries and saves CSV outputs.
"""
import csv
import os
import random
import sqlite3
from datetime import date, timedelta

random.seed(909)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_DIR = os.path.join(BASE_DIR, "query_outputs")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)


def build_database():
    db_path = os.path.join(DATA_DIR, "business_analytics.db")
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE accounts (
            account_id TEXT PRIMARY KEY,
            company_name TEXT,
            industry TEXT,
            country TEXT,
            signup_date TEXT,
            acquisition_channel TEXT
        );
        CREATE TABLE subscriptions (
            sub_id TEXT PRIMARY KEY,
            account_id TEXT,
            plan_tier TEXT,
            billing_cycle TEXT,
            mrr_usd REAL,
            start_date TEXT,
            end_date TEXT,
            status TEXT
        );
        CREATE TABLE invoices (
            invoice_id TEXT PRIMARY KEY,
            account_id TEXT,
            invoice_date TEXT,
            amount_usd REAL,
            payment_status TEXT
        );
        CREATE TABLE support_tickets (
            ticket_id TEXT PRIMARY KEY,
            account_id TEXT,
            created_date TEXT,
            category TEXT,
            resolution_hours REAL,
            csat_score INTEGER
        );
    """)

    industries = ["Retail", "E-Commerce", "Logistics", "SaaS", "Healthcare", "Manufacturing"]
    countries = ["USA", "UK", "UAE", "India", "Germany", "Singapore"]
    channels = ["Inbound Search", "LinkedIn", "Partner Referral", "Outbound Cold"]
    plans = [("Starter", 49.0), ("Growth", 149.0), ("Scale", 399.0)]

    accounts = []
    subs = []
    invoices = []
    tickets = []

    inv_seq = 1
    tkt_seq = 1
    ref_end = date(2026, 11, 30)

    for i in range(1, 201):
        aid = f"ACC-{i:04d}"
        ind = random.choice(industries)
        ctry = random.choices(countries, weights=[0.32, 0.22, 0.14, 0.14, 0.10, 0.08])[0]
        signup = date(2025, 1, 1) + timedelta(days=random.randint(0, 620))
        ch = random.choices(channels, weights=[0.35, 0.30, 0.20, 0.15])[0]
        accounts.append((aid, f"{ind} Corp {i:03d}", ind, ctry, signup.isoformat(), ch))

        plan, mrr = random.choices(plans, weights=[0.45, 0.38, 0.17])[0]
        cycle = random.choices(["Monthly", "Annual"], weights=[0.70, 0.30])[0]
        churned = random.random() < (0.24 if plan == "Starter" else 0.14 if plan == "Growth" else 0.08)
        if churned:
            max_days = max(35, (ref_end - signup).days)
            end_dt = signup + timedelta(days=random.randint(30, max_days))
            sub_status = "Churned"
            end_str = end_dt.isoformat()
        else:
            end_dt = ref_end
            sub_status = "Active"
            end_str = ""
        subs.append((f"SUB-{i:04d}", aid, plan, cycle, mrr, signup.isoformat(), end_str, sub_status))

        # Monthly invoices between signup and end_dt
        cur_dt = signup
        while cur_dt <= end_dt and cur_dt <= ref_end:
            p_status = random.choices(["Paid", "Failed", "Pending"], weights=[0.93, 0.04, 0.03])[0]
            invoices.append((f"INV-{inv_seq:05d}", aid, cur_dt.isoformat(), mrr, p_status))
            inv_seq += 1
            # Advance ~30 days
            cur_dt = cur_dt + timedelta(days=30)

        # Support tickets
        n_tkts = random.choices([0, 1, 2, 3, 4], weights=[0.25, 0.35, 0.22, 0.12, 0.06])[0]
        for _ in range(n_tkts):
            span = max(1, (end_dt - signup).days)
            tdt = signup + timedelta(days=random.randint(0, span))
            cat = random.choice(["Data Sync", "Billing", "Dashboard Bug", "Feature Request"])
            res_hrs = round(random.uniform(1.5, 48.0), 1)
            csat = random.choices([1, 2, 3, 4, 5], weights=[0.05, 0.08, 0.17, 0.38, 0.32])[0]
            tickets.append((f"TKT-{tkt_seq:05d}", aid, tdt.isoformat(), cat, res_hrs, csat))
            tkt_seq += 1

    cur.executemany("INSERT INTO accounts VALUES (?,?,?,?,?,?)", accounts)
    cur.executemany("INSERT INTO subscriptions VALUES (?,?,?,?,?,?,?,?)", subs)
    cur.executemany("INSERT INTO invoices VALUES (?,?,?,?,?)", invoices)
    cur.executemany("INSERT INTO support_tickets VALUES (?,?,?,?,?,?)", tickets)
    conn.commit()
    conn.close()
    print(f"Built {db_path}: {len(accounts)} accounts, {len(subs)} subs, {len(invoices)} invoices, {len(tickets)} tickets.")


if __name__ == "__main__":
    build_database()
