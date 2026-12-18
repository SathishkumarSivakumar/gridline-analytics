"""
Project 1: Retail Sales Analytics - Synthetic Dataset Generator (2025-2026)
Generates star-schema CSV files (dim_stores, dim_products, dim_customers, fact_sales)
and loads them into retail_sales.db (SQLite) for verified SQL analytics & Power BI import.
"""
import csv
import os
import random
import sqlite3
from datetime import date, timedelta

random.seed(42)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)


def generate_stores():
    stores = [
        ("ST01", "London Flagship", "UK", "Europe", "Flagship"),
        ("ST02", "Manchester Retail Park", "UK", "Europe", "Standard"),
        ("ST03", "New York Midtown", "USA", "North America", "Flagship"),
        ("ST04", "Austin Outlet", "USA", "North America", "Outlet"),
        ("ST05", "Dubai Mall Kiosk", "UAE", "MENA", "Express"),
        ("ST06", "Chennai Express Hub", "India", "APAC", "Standard"),
        ("ST07", "Bengaluru High Street", "India", "APAC", "Flagship"),
        ("ST08", "Singapore Marina", "Singapore", "APAC", "Express"),
    ]
    path = os.path.join(DATA_DIR, "dim_stores.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["store_id", "store_name", "country", "region", "store_format"])
        w.writerows(stores)
    return stores


def generate_products():
    products = [
        ("PR001", "Wireless Noise-Canceling Headphones", "Electronics", "Audio", 149.00, 72.00),
        ("PR002", "USB-C Multiport Dock", "Electronics", "Accessories", 59.00, 21.00),
        ("PR003", "Ergonomic Laptop Stand", "Office", "Workspace", 45.00, 15.00),
        ("PR004", "Mechanical Keyboard TKL", "Electronics", "Peripherals", 119.00, 52.00),
        ("PR005", "Smart Fitness Band", "Wearables", "Health", 89.00, 36.00),
        ("PR006", "Insulated Steel Bottle 1L", "Lifestyle", "Travel", 29.00, 9.00),
        ("PR007", "Leather Commuter Backpack", "Lifestyle", "Bags", 135.00, 54.00),
        ("PR008", "4K Webcam Pro", "Electronics", "Peripherals", 129.00, 58.00),
        ("PR009", "Desk LED Light Bar", "Office", "Lighting", 54.00, 19.00),
        ("PR010", "Portable SSD 1TB", "Electronics", "Storage", 109.00, 61.00),
        ("PR011", "Bamboo Desk Organizer", "Office", "Workspace", 34.00, 11.00),
        ("PR012", "Fast GaN Charger 65W", "Electronics", "Accessories", 49.00, 17.00),
    ]
    path = os.path.join(DATA_DIR, "dim_products.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["product_id", "product_name", "category", "sub_category", "unit_price_usd", "unit_cost_usd"])
        w.writerows(products)
    return products


def generate_customers(n=250):
    segments = ["Consumer", "Corporate", "Small Business"]
    channels = ["In-Store", "Omnichannel", "Loyalty App"]
    customers = []
    start = date(2024, 1, 1)
    for i in range(1, n + 1):
        cid = f"CU{i:04d}"
        seg = random.choices(segments, weights=[0.60, 0.22, 0.18])[0]
        ch = random.choices(channels, weights=[0.50, 0.30, 0.20])[0]
        signup = (start + timedelta(days=random.randint(0, 680))).isoformat()
        customers.append((cid, f"Customer {i:04d}", seg, ch, signup))
    path = os.path.join(DATA_DIR, "dim_customers.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "customer_name", "segment", "preferred_channel", "signup_date"])
        w.writerows(customers)
    return customers


def generate_sales(stores, products, customers, n_orders=3000):
    start_dt = date(2025, 1, 1)
    end_dt = date(2026, 11, 30)
    total_days = (end_dt - start_dt).days
    rows = []
    prod_weights = [12, 18, 15, 9, 11, 20, 8, 7, 13, 10, 14, 19]
    store_weights = [18, 11, 20, 10, 12, 11, 10, 8]

    for i in range(1, n_orders + 1):
        order_id = f"RS-{20250000 + i}"
        d = start_dt + timedelta(days=random.randint(0, total_days))
        # Q4 seasonal boost (Oct-Dec)
        if d.month in (11, 12) and random.random() < 0.35:
            pass
        store = random.choices(stores, weights=store_weights)[0]
        prod = random.choices(products, weights=prod_weights)[0]
        cust = random.choice(customers)
        qty = random.choices([1, 2, 3, 4, 5], weights=[0.55, 0.24, 0.11, 0.06, 0.04])[0]
        discount_pct = random.choices([0.0, 0.05, 0.10, 0.15, 0.20], weights=[0.52, 0.18, 0.16, 0.09, 0.05])[0]
        unit_price = prod[4]
        unit_cost = prod[5]
        gross_sales = round(qty * unit_price, 2)
        net_sales = round(gross_sales * (1 - discount_pct), 2)
        total_cost = round(qty * unit_cost, 2)
        profit = round(net_sales - total_cost, 2)
        is_returned = 1 if random.random() < 0.045 else 0
        rows.append((
            order_id,
            d.isoformat(),
            store[0],
            prod[0],
            cust[0],
            qty,
            unit_price,
            discount_pct,
            gross_sales,
            net_sales,
            total_cost,
            profit,
            is_returned,
        ))

    path = os.path.join(DATA_DIR, "fact_sales.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "order_id", "order_date", "store_id", "product_id", "customer_id",
            "quantity", "unit_price_usd", "discount_pct", "gross_sales_usd",
            "net_sales_usd", "total_cost_usd", "profit_usd", "is_returned"
        ])
        w.writerows(rows)
    return rows


def build_sqlite():
    db_path = os.path.join(DATA_DIR, "retail_sales.db")
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE dim_stores (
            store_id TEXT PRIMARY KEY,
            store_name TEXT,
            country TEXT,
            region TEXT,
            store_format TEXT
        );
        CREATE TABLE dim_products (
            product_id TEXT PRIMARY KEY,
            product_name TEXT,
            category TEXT,
            sub_category TEXT,
            unit_price_usd REAL,
            unit_cost_usd REAL
        );
        CREATE TABLE dim_customers (
            customer_id TEXT PRIMARY KEY,
            customer_name TEXT,
            segment TEXT,
            preferred_channel TEXT,
            signup_date TEXT
        );
        CREATE TABLE fact_sales (
            order_id TEXT PRIMARY KEY,
            order_date TEXT,
            store_id TEXT,
            product_id TEXT,
            customer_id TEXT,
            quantity INTEGER,
            unit_price_usd REAL,
            discount_pct REAL,
            gross_sales_usd REAL,
            net_sales_usd REAL,
            total_cost_usd REAL,
            profit_usd REAL,
            is_returned INTEGER
        );
    """)
    for table, fname in [
        ("dim_stores", "dim_stores.csv"),
        ("dim_products", "dim_products.csv"),
        ("dim_customers", "dim_customers.csv"),
        ("fact_sales", "fact_sales.csv"),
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
    stores = generate_stores()
    products = generate_products()
    customers = generate_customers()
    sales = generate_sales(stores, products, customers)
    db_path = build_sqlite()
    total_rev = sum(r[9] for r in sales if r[12] == 0)
    total_prof = sum(r[11] for r in sales if r[12] == 0)
    print(f"Generated {len(sales)} retail orders into {DATA_DIR} and {db_path}")
    print(f"Completed (non-returned) Net Sales: ${total_rev:,.2f} | Profit: ${total_prof:,.2f}")
