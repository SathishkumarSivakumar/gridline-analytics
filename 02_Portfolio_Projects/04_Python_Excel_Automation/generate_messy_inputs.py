"""
Project 4 - Step 1: Generates realistic messy multi-region sales CSV files
with duplicates, mixed date formats, currency strings, whitespace, and invalid rows.
"""
import csv
import os
import random

random.seed(77)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(BASE_DIR, "raw_inputs")
os.makedirs(RAW_DIR, exist_ok=True)


def make_messy_files():
    regions = {
        "north_america_sales.csv": ["USA ", " canada", "USA", "Canada"],
        "europe_sales.csv": ["UK", "uk ", "Germany", " France"],
        "apac_sales.csv": ["India", "india ", "Singapore", "Australia"],
    }
    products = [
        ("Cloud Analytics Seat", 120.0),
        ("BI Connector Pro", 85.0),
        ("Automation Pack", 240.0),
        ("Executive Support", 350.0),
    ]
    statuses = ["Paid", "paid ", "PAID", "Pending", "Refunded", "cancelled"]
    date_formats = [
        lambda y, m, d: f"{y}-{m:02d}-{d:02d}",
        lambda y, m, d: f"{d:02d}/{m:02d}/{y}",
        lambda y, m, d: f"{m:02d}-{d:02d}-{y}",
    ]

    seq = 1001
    for fname, countries in regions.items():
        rows = []
        for _ in range(120):
            oid = f"INV-{seq}"
            seq += 1
            m = random.randint(1, 11)
            d = random.randint(1, 28)
            dt_str = random.choice(date_formats)(2026, m, d)
            ctry = random.choice(countries)
            prod, base_p = random.choice(products)
            qty = random.choices([1, 2, 3, 5, "", -1], weights=[40, 25, 15, 10, 5, 5])[0]
            # Mix currency formatting intentionally
            if random.random() < 0.30:
                price_str = f"${base_p:,.2f}"
            elif random.random() < 0.25:
                price_str = f"USD {base_p:.2f}"
            else:
                price_str = f"{base_p:.2f}"
            disc = random.choice(["0%", "10%", "0.05", "", "15%"])
            status = random.choice(statuses)
            row = [oid, dt_str, ctry, f"  {prod} ", qty, price_str, disc, status]
            rows.append(row)
            # Inject ~8% duplicate rows
            if random.random() < 0.08:
                rows.append(row[:])

        # Add a bad date row to test exception logging
        rows.append([f"INV-{seq}", "2026-99-99", countries[0], "Automation Pack", 2, "$240.00", "0%", "Paid"])
        seq += 1

        path = os.path.join(RAW_DIR, fname)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Order ID", "Order Date", "Country", "Product", "Qty", "Unit Price", "Discount", "Status"])
            w.writerows(rows)
        print(f"Created messy file: {path} ({len(rows)} rows)")


if __name__ == "__main__":
    make_messy_files()
