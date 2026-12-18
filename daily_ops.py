"""
Daily Command Center for Kaveri Analytics Studio (Zero-Cost Python CLI)
Run: python daily_ops.py --status
     python daily_ops.py --prospects
     python daily_ops.py --invoice "Acme Store" "BI Growth Dashboard" "12000" "INR"
"""
import argparse
import csv
import os
from datetime import date, timedelta
from html import escape

ROOT = os.path.dirname(os.path.abspath(__file__))
TRACKER = os.path.join(ROOT, "04_Client_Acquisition", "first_20_prospect_targets_and_tracker.csv")
INV_DIR = os.path.join(ROOT, "06_Client_Documents", "generated_invoices")


def show_prospects():
    with open(TRACKER, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print(f"=== Prospect Pipeline ({len(rows)} targets) ===")
    for r in rows:
        print(f"{r['prospect_id']} | {r['company_name']} ({r['location']}) | {r['status']} | Pitch: {r['recommended_pitch_service']}")


def show_status():
    with open(TRACKER, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    by_status = {}
    for r in rows:
        st = r["status"] or "To Contact"
        by_status[st] = by_status.get(st, 0) + 1
    print("=== Freelance HQ Status ===")
    print("Prospect Breakdown:", by_status)
    print("Portfolio Site:", os.path.join(ROOT, "index.html"))
    print("Excel Sample Output:", os.path.join(ROOT, "02_Portfolio_Projects", "04_Python_Excel_Automation", "output", "Automated_Executive_Report.xlsx"))


def generate_invoice(client: str, service: str, amount: str, currency: str):
    os.makedirs(INV_DIR, exist_ok=True)
    today = date.today()
    due = today + timedelta(days=7)
    inv_num = f"INV-{today.strftime('%Y%m%d')}-01"
    sym = "₹" if currency.upper() == "INR" else "$"
    safe_client = "".join(c if c.isalnum() else "_" for c in client)[:30].strip("_")
    out_path = os.path.join(INV_DIR, f"{inv_num}_{safe_client}.html")

    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>{inv_num}</title>
<style>body{{font-family:Arial,sans-serif;max-width:760px;margin:40px auto;padding:24px;border:1px solid #e2e8f0;color:#0f172a}}
.hdr{{display:flex;justify-content:space-between;border-bottom:2px solid #1e40af;padding-bottom:14px;margin-bottom:20px}}
table{{width:100%;border-collapse:collapse;margin:20px 0}}th{{background:#1e40af;color:#fff;text-align:left;padding:10px}}
td{{padding:10px;border-bottom:1px solid #e2e8f0}}.r{{text-align:right}}.tot{{font-size:18px;font-weight:bold;color:#1e40af;text-align:right}}</style></head>
<body><div class="hdr"><div><h2 style="margin:0;color:#1e40af">INVOICE</h2><div>Sathishkumar S — Kaveri Analytics Studio</div><div>Chennai, India</div></div>
<div class="r"><div><strong>Invoice:</strong> {inv_num}</div><div><strong>Date:</strong> {today.isoformat()}</div><div><strong>Due:</strong> {due.isoformat()}</div></div></div>
<p><strong>Billed To:</strong> {escape(client)}</p>
<table><thead><tr><th>Service</th><th class="r">Amount ({escape(currency.upper())})</th></tr></thead>
<tbody><tr><td>{escape(service)}</td><td class="r">{sym}{escape(amount)}</td></tr></tbody></table>
<div class="tot">Total Due: {sym}{escape(amount)} {escape(currency.upper())}</div></body></html>"""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Generated invoice: {out_path}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--status", action="store_true")
    p.add_argument("--prospects", action="store_true")
    p.add_argument("--invoice", nargs=4, metavar=("CLIENT", "SERVICE", "AMOUNT", "CURRENCY"))
    args = p.parse_args()
    if args.prospects:
        show_prospects()
    elif args.invoice:
        generate_invoice(*args.invoice)
    else:
        show_status()
