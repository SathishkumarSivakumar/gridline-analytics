"""
Project 2: E-Commerce Business Intelligence - Synthetic Dataset Generator (2025-2026)
Generates dim_customers, dim_products, fact_orders, fact_marketing_spend + ecommerce_bi.db.
"""
import csv
import os
import random
import sqlite3
from datetime import date, timedelta

random.seed(108)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)


def generate_customers(n=600):
    channels = ["Meta Ads", "Google Search", "Organic SEO", "Email / CRM", "Influencer"]
    countries = ["USA", "UK", "Canada", "UAE", "India", "Australia"]
    start = date(2025, 1, 1)
    rows = []
    for i in range(1, n + 1):
        cid = f"EC-{i:04d}"
        acq_date = start + timedelta(days=random.randint(0, 620))
        ch = random.choices(channels, weights=[0.32, 0.28, 0.20, 0.10, 0.10])[0]
        ctry = random.choices(countries, weights=[0.34, 0.22, 0.12, 0.10, 0.14, 0.08])[0]
        rows.append((cid, acq_date.isoformat(), acq_date.strftime("%Y-%m"), ch, ctry))
    with open(os.path.join(DATA_DIR, "dim_customers.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "acquisition_date", "cohort_month", "acquisition_channel", "country"])
        w.writerows(rows)
    return rows


def generate_products():
    products = [
        ("SKU-101", "HydraGlow Vitamin C Serum", "Skincare", 38.00, 9.50),
        ("SKU-102", "Barrier Repair Moisturizer", "Skincare", 44.00, 11.20),
        ("SKU-103", "Mineral SPF 50 Drops", "Skincare", 32.00, 8.40),
        ("SKU-201", "Silk Sleep Eye Mask", "Wellness", 28.00, 6.80),
        ("SKU-202", "Aromatherapy Diffuser Mini", "Wellness", 56.00, 19.00),
        ("SKU-301", "Matcha Ceremonial Tin 50g", "Nutrition", 34.00, 11.50),
        ("SKU-302", "Electrolyte Hydration Pack", "Nutrition", 29.00, 8.20),
        ("SKU-401", "Complete Morning Glow Kit", "Bundles", 98.00, 26.50),
    ]
    with open(os.path.join(DATA_DIR, "dim_products.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["product_id", "product_name", "category", "unit_price_usd", "cogs_usd"])
        w.writerows(products)
    return products


def generate_orders(customers, products, n_orders=2800):
    end_dt = date(2026, 11, 30)
    statuses = ["Delivered", "Delivered", "Delivered", "Delivered", "Returned", "Cancelled"]
    devices = ["Mobile", "Desktop", "Tablet"]
    rows = []
    for i in range(1, n_orders + 1):
        cust = random.choice(customers)
        acq = date.fromisoformat(cust[1])
        max_span = max(1, (end_dt - acq).days)
        # Repeat orders skew closer to acquisition + occasional long-term repeat
        offset = int(random.betavariate(0.8, 2.2) * max_span)
        order_dt = acq + timedelta(days=offset)
        prod = random.choices(products, weights=[20, 18, 16, 10, 8, 12, 11, 9])[0]
        qty = random.choices([1, 2, 3], weights=[0.70, 0.22, 0.08])[0]
        promo_disc = random.choices([0.0, 0.10, 0.15, 0.20], weights=[0.55, 0.20, 0.15, 0.10])[0]
        gross = round(prod[3] * qty, 2)
        net = round(gross * (1 - promo_disc), 2)
        shipping_cost = 6.50 if net < 60 else 0.00
        cogs = round(prod[4] * qty, 2)
        status = random.choices(statuses, weights=[0.88, 0.0, 0.0, 0.0, 0.07, 0.05])[0]
        # Above weighted list has 0s for readability; fix clean explicit weights:
        status = random.choices(["Delivered", "Returned", "Cancelled"], weights=[0.88, 0.07, 0.05])[0]
        dev = random.choices(devices, weights=[0.66, 0.29, 0.05])[0]
        contrib_margin = round(net - cogs - shipping_cost, 2) if status == "Delivered" else round(-shipping_cost, 2)
        rows.append((
            f"ORD-{50000 + i}",
            order_dt.isoformat(),
            cust[0],
            prod[0],
            qty,
            gross,
            round(gross * promo_disc, 2),
            net,
            shipping_cost,
            cogs,
            contrib_margin,
            status,
            dev,
        ))
    with open(os.path.join(DATA_DIR, "fact_orders.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "order_id", "order_date", "customer_id", "product_id", "quantity",
            "gross_revenue_usd", "discount_usd", "net_revenue_usd",
            "shipping_cost_usd", "cogs_usd", "contribution_margin_usd",
            "order_status", "device_type"
        ])
        w.writerows(rows)
    return rows


def generate_marketing_spend():
    channels = ["Meta Ads", "Google Search", "Organic SEO", "Email / CRM", "Influencer"]
    base_spend = {"Meta Ads": 3200, "Google Search": 2400, "Organic SEO": 700, "Email / CRM": 350, "Influencer": 1400}
    rows = []
    cur = date(2025, 1, 1)
    while cur <= date(2026, 11, 1):
        ym = cur.strftime("%Y-%m")
        for ch in channels:
            spend = round(base_spend[ch] * random.uniform(0.85, 1.25), 2)
            clicks = int(spend * random.uniform(1.4, 3.2))
            impressions = clicks * random.randint(25, 60)
            rows.append((ym, ch, spend, impressions, clicks))
        # Advance one month
        if cur.month == 12:
            cur = date(cur.year + 1, 1, 1)
        else:
            cur = date(cur.year, cur.month + 1, 1)
    with open(os.path.join(DATA_DIR, "fact_marketing_spend.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["year_month", "acquisition_channel", "ad_spend_usd", "impressions", "clicks"])
        w.writerows(rows)
    return rows


def build_sqlite():
    db_path = os.path.join(DATA_DIR, "ecommerce_bi.db")
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE dim_customers (
            customer_id TEXT PRIMARY KEY,
            acquisition_date TEXT,
            cohort_month TEXT,
            acquisition_channel TEXT,
            country TEXT
        );
        CREATE TABLE dim_products (
            product_id TEXT PRIMARY KEY,
            product_name TEXT,
            category TEXT,
            unit_price_usd REAL,
            cogs_usd REAL
        );
        CREATE TABLE fact_orders (
            order_id TEXT PRIMARY KEY,
            order_date TEXT,
            customer_id TEXT,
            product_id TEXT,
            quantity INTEGER,
            gross_revenue_usd REAL,
            discount_usd REAL,
            net_revenue_usd REAL,
            shipping_cost_usd REAL,
            cogs_usd REAL,
            contribution_margin_usd REAL,
            order_status TEXT,
            device_type TEXT
        );
        CREATE TABLE fact_marketing_spend (
            year_month TEXT,
            acquisition_channel TEXT,
            ad_spend_usd REAL,
            impressions INTEGER,
            clicks INTEGER
        );
    """)
    for table, fname in [
        ("dim_customers", "dim_customers.csv"),
        ("dim_products", "dim_products.csv"),
        ("fact_orders", "fact_orders.csv"),
        ("fact_marketing_spend", "fact_marketing_spend.csv"),
    ]:
        with open(os.path.join(DATA_DIR, fname), "r", encoding="utf-8") as f:
            r = csv.reader(f)
            headers = next(r)
            placeholders = ",".join(["?"] * len(headers))
            cur.executemany(f"INSERT INTO {table} VALUES ({placeholders})", list(r))
    conn.commit()
    conn.close()
    return db_path


if __name__ == "__main__":
    c = generate_customers()
    p = generate_products()
    o = generate_orders(c, p)
    m = generate_marketing_spend()
    db = build_sqlite()
    deliv = [r for r in o if r[11] == "Delivered"]
    print(f"Generated {len(o)} e-commerce orders, {len(c)} customers, {len(m)} spend rows into {db}")
    print(f"Delivered Net Revenue: ${sum(r[7] for r in deliv):,.2f} | Contribution Margin: ${sum(r[10] for r in deliv):,.2f}")
