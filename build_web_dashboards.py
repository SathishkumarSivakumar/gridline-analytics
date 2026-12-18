"""
Generates self-contained interactive HTML dashboards (dashboard.html) for
Projects 1, 2, 3, and 5 directly from the verified SQLite databases.
Zero external CDN dependencies (pure HTML/CSS/SVG + vanilla JS) so they work offline
and on GitHub Pages with 100% real data from the project databases.
"""
import json
import os
import sqlite3
from html import escape

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ_ROOT = os.path.join(ROOT, "02_Portfolio_Projects")


def svg_bar_chart(items, value_fmt=lambda v: f"${v:,.0f}", bar_color="#1e40af"):
    """items: list of (label, value, sublabel)"""
    if not items:
        return "<p>No data</p>"
    max_val = max(v for _, v, _ in items) or 1
    rows_html = []
    for label, val, sub in items:
        pct = max(2, round(val / max_val * 100, 1))
        rows_html.append(
            f'<div class="bar-row">'
            f'  <div class="bar-label"><span>{escape(str(label))}</span><span class="bar-val">{escape(value_fmt(val))} <small>{escape(str(sub))}</small></span></div>'
            f'  <div class="bar-track"><div class="bar-fill" style="width:{pct}%;background:{bar_color};"></div></div>'
            f'</div>'
        )
    return "\n".join(rows_html)


def svg_trend_chart(points, color="#0d9488", val_prefix="$"):
    """points: list of (label, value)"""
    if not points:
        return ""
    w, h = 760, 220
    pad_l, pad_r, pad_t, pad_b = 52, 20, 20, 34
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    vals = [v for _, v in points]
    max_v = max(vals) or 1
    min_v = 0
    coords = []
    for i, (lbl, v) in enumerate(points):
        x = pad_l + (i / max(1, len(points) - 1)) * plot_w
        y = pad_t + plot_h - ((v - min_v) / (max_v - min_v)) * plot_h
        coords.append((x, y, lbl, v))
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y, _, _ in coords)
    area = f"{pad_l:.1f},{pad_t + plot_h:.1f} " + poly + f" {coords[-1][0]:.1f},{pad_t + plot_h:.1f}"

    circles = []
    x_labels = []
    step = max(1, len(coords) // 8)
    for i, (x, y, lbl, v) in enumerate(coords):
        circles.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{color}"><title>{escape(lbl)}: {val_prefix}{v:,.2f}</title></circle>')
        if i % step == 0 or i == len(coords) - 1:
            x_labels.append(f'<text x="{x:.1f}" y="{h - 10}" text-anchor="middle" font-size="10" fill="#64748b">{escape(lbl)}</text>')

    return (
        f'<svg viewBox="0 0 {w} {h}" class="trend-svg">'
        f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t+plot_h}" stroke="#cbd5e1"/>'
        f'<line x1="{pad_l}" y1="{pad_t+plot_h}" x2="{w-pad_r}" y2="{pad_t+plot_h}" stroke="#cbd5e1"/>'
        f'<text x="{pad_l-6}" y="{pad_t+8}" text-anchor="end" font-size="10" fill="#64748b">{val_prefix}{max_v:,.0f}</text>'
        f'<text x="{pad_l-6}" y="{pad_t+plot_h}" text-anchor="end" font-size="10" fill="#64748b">{val_prefix}0</text>'
        f'<polygon points="{area}" fill="{color}" fill-opacity="0.12"/>'
        f'<polyline points="{poly}" fill="none" stroke="{color}" stroke-width="2.5"/>'
        + "".join(circles) + "".join(x_labels) + "</svg>"
    )


def wrap_page(title, subtitle, badges, kpis, sections_html, table_headers, table_rows, back_href="../../index.html"):
    kpi_html = "\n".join(
        f'<div class="kpi"><div class="kpi-title">{escape(k)}</div><div class="kpi-val">{escape(v)}</div><div class="kpi-sub">{escape(s)}</div></div>'
        for k, v, s in kpis
    )
    badge_html = " ".join(f'<span class="badge">{escape(b)}</span>' for b in badges)
    th = "".join(f"<th>{escape(h)}</th>" for h in table_headers)
    trs = "\n".join(
        "<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in row) + "</tr>"
        for row in table_rows
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{escape(title)}</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f8fafc; color: #0f172a; }}
    .topbar {{ background: #0f172a; color: #fff; padding: 18px 28px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }}
    .topbar h1 {{ margin: 0; font-size: 1.25rem; }}
    .topbar p {{ margin: 4px 0 0; color: #cbd5e1; font-size: 0.88rem; }}
    .topbar a {{ color: #5eead4; text-decoration: none; font-weight: 600; font-size: 0.9rem; }}
    .badges {{ display: flex; gap: 6px; flex-wrap: wrap; margin-top: 8px; }}
    .badge {{ background: rgba(255,255,255,0.12); padding: 2px 10px; border-radius: 999px; font-size: 0.75rem; }}
    .container {{ max-width: 1120px; margin: 24px auto; padding: 0 20px 40px; }}
    .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin-bottom: 22px; }}
    .kpi {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 16px; }}
    .kpi-title {{ font-size: 0.78rem; color: #64748b; text-transform: uppercase; letter-spacing: 0.04em; }}
    .kpi-val {{ font-size: 1.5rem; font-weight: 700; color: #1e40af; margin: 6px 0 2px; }}
    .kpi-sub {{ font-size: 0.8rem; color: #475569; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 18px; margin-bottom: 22px; }}
    .panel {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 18px; margin-bottom: 18px; }}
    .panel h2 {{ margin: 0 0 14px; font-size: 1.02rem; color: #0f172a; border-bottom: 1px solid #f1f5f9; padding-bottom: 8px; }}
    .bar-row {{ margin-bottom: 11px; }}
    .bar-label {{ display: flex; justify-content: space-between; font-size: 0.84rem; margin-bottom: 4px; }}
    .bar-val {{ font-weight: 600; }}
    .bar-val small {{ font-weight: 400; color: #64748b; }}
    .bar-track {{ height: 9px; background: #e2e8f0; border-radius: 999px; overflow: hidden; }}
    .bar-fill {{ height: 100%; border-radius: 999px; }}
    .trend-svg {{ width: 100%; height: auto; display: block; }}
    .filter-bar {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; gap: 12px; flex-wrap: wrap; }}
    input[type="search"] {{ padding: 7px 12px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 0.88rem; min-width: 240px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.86rem; }}
    th {{ background: #f1f5f9; text-align: left; padding: 9px 10px; border-bottom: 2px solid #cbd5e1; }}
    td {{ padding: 8px 10px; border-bottom: 1px solid #e2e8f0; }}
    tr:hover td {{ background: #f8fafc; }}
  </style>
</head>
<body>
  <div class="topbar">
    <div>
      <h1>{escape(title)}</h1>
      <p>{escape(subtitle)}</p>
      <div class="badges">{badge_html}</div>
    </div>
    <div>
      <a href="{escape(back_href)}">← Back to Portfolio</a> &nbsp;|&nbsp; <a href="./README.md">README &amp; DAX</a>
    </div>
  </div>

  <div class="container">
    <div class="kpis">{kpi_html}</div>
    {sections_html}
    <div class="panel">
      <div class="filter-bar">
        <h2 style="margin:0;border:0;padding:0;">Detailed Breakdown Table</h2>
        <input type="search" id="tblSearch" placeholder="Filter table rows..." oninput="filterRows()" />
      </div>
      <div style="overflow-x:auto;">
        <table id="dataTbl">
          <thead><tr>{th}</tr></thead>
          <tbody>{trs}</tbody>
        </table>
      </div>
    </div>
  </div>

  <script>
    function filterRows() {{
      const q = document.getElementById('tblSearch').value.toLowerCase();
      const rows = document.querySelectorAll('#dataTbl tbody tr');
      rows.forEach(r => {{
        r.style.display = r.innerText.toLowerCase().includes(q) ? '' : 'none';
      }});
    }}
  </script>
</body>
</html>"""


def build_p1():
    pdir = os.path.join(PROJ_ROOT, "01_Retail_Sales_Analytics")
    conn = sqlite3.connect(os.path.join(pdir, "data", "retail_sales.db"))
    orders, units, gross, net, prof, margin, aov = conn.execute("""
        SELECT COUNT(DISTINCT order_id), SUM(quantity), ROUND(SUM(gross_sales_usd),2),
               ROUND(SUM(net_sales_usd),2), ROUND(SUM(profit_usd),2),
               ROUND(SUM(profit_usd)*100.0/SUM(net_sales_usd),2),
               ROUND(SUM(net_sales_usd)/COUNT(DISTINCT order_id),2)
        FROM fact_sales WHERE is_returned=0
    """).fetchone()
    ret_rate = conn.execute("SELECT ROUND(SUM(is_returned)*100.0/COUNT(*),2) FROM fact_sales").fetchone()[0]

    stores = conn.execute("""
        SELECT s.store_name, ROUND(SUM(f.net_sales_usd),2) AS sales,
               ROUND(SUM(f.profit_usd)*100.0/SUM(f.net_sales_usd),1) AS m
        FROM fact_sales f JOIN dim_stores s ON f.store_id=s.store_id
        WHERE f.is_returned=0 GROUP BY s.store_name ORDER BY sales DESC
    """).fetchall()

    prods = conn.execute("""
        SELECT p.product_name, ROUND(SUM(f.profit_usd),2) AS prof,
               ROUND(SUM(f.profit_usd)*100.0/SUM(f.net_sales_usd),1) AS m
        FROM fact_sales f JOIN dim_products p ON f.product_id=p.product_id
        WHERE f.is_returned=0 GROUP BY p.product_name ORDER BY prof DESC LIMIT 8
    """).fetchall()

    monthly = conn.execute("""
        SELECT SUBSTR(order_date,1,7) ym, ROUND(SUM(net_sales_usd),2)
        FROM fact_sales WHERE is_returned=0 GROUP BY ym ORDER BY ym
    """).fetchall()

    tbl = conn.execute("""
        SELECT s.region, s.country, s.store_name, s.store_format, COUNT(f.order_id),
               ROUND(SUM(f.net_sales_usd),2), ROUND(SUM(f.profit_usd),2),
               ROUND(SUM(f.profit_usd)*100.0/SUM(f.net_sales_usd),2)
        FROM fact_sales f JOIN dim_stores s ON f.store_id=s.store_id
        WHERE f.is_returned=0 GROUP BY s.region, s.country, s.store_name, s.store_format ORDER BY 6 DESC
    """).fetchall()
    conn.close()

    kpis = [
        ("Net Sales (Completed)", f"${net:,.2f}", f"Gross: ${gross:,.0f}"),
        ("Total Profit", f"${prof:,.2f}", f"Margin: {margin}%"),
        ("Completed Orders", f"{orders:,}", f"{units:,} units sold"),
        ("Avg Order Value", f"${aov:,.2f}", "Per completed order"),
        ("Return Rate", f"{ret_rate}%", "Across 3,000 total orders"),
    ]
    sec = f"""
    <div class="panel"><h2>Monthly Net Sales Trend (Jan 2025 – Nov 2026)</h2>{svg_trend_chart(monthly, "#1e40af")}</div>
    <div class="grid-2">
      <div class="panel"><h2>Net Sales by Store Location</h2>{svg_bar_chart([(r[0], r[1], f"({r[2]}% margin)") for r in stores], bar_color="#1e40af")}</div>
      <div class="panel"><h2>Top 8 Products by Total Profit</h2>{svg_bar_chart([(r[0], r[1], f"({r[2]}% margin)") for r in prods], bar_color="#059669")}</div>
    </div>"""
    html = wrap_page(
        "Project 1: Retail Sales Analytics Dashboard",
        "Interactive web preview generated from verified SQLite retail_sales.db (3,000 synthetic orders)",
        ["Power BI Star Schema", "DAX Measures", "SQLite Verified"],
        kpis, sec,
        ["Region", "Country", "Store", "Format", "Orders", "Net Sales ($)", "Profit ($)", "Margin %"],
        tbl
    )
    out = os.path.join(pdir, "dashboard.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("Wrote", out)


def build_p2():
    pdir = os.path.join(PROJ_ROOT, "02_Ecommerce_BI_Dashboard")
    conn = sqlite3.connect(os.path.join(pdir, "data", "ecommerce_bi.db"))
    deliv, net, cm, aov = conn.execute("""
        SELECT COUNT(*), ROUND(SUM(net_revenue_usd),2), ROUND(SUM(contribution_margin_usd),2), ROUND(AVG(net_revenue_usd),2)
        FROM fact_orders WHERE order_status='Delivered'
    """).fetchone()
    ad_spend = conn.execute("SELECT ROUND(SUM(ad_spend_usd),2) FROM fact_marketing_spend").fetchone()[0]
    roas = round(net / ad_spend, 2) if ad_spend else 0

    ch_rows = conn.execute("""
        WITH co AS (
            SELECT c.acquisition_channel ch, COUNT(DISTINCT c.customer_id) custs, ROUND(SUM(o.net_revenue_usd),2) rev
            FROM dim_customers c LEFT JOIN fact_orders o ON c.customer_id=o.customer_id AND o.order_status='Delivered'
            GROUP BY ch
        ), cs AS (
            SELECT acquisition_channel ch, ROUND(SUM(ad_spend_usd),2) sp FROM fact_marketing_spend GROUP BY ch
        )
        SELECT co.ch, ROUND(co.rev/cs.sp,2) roas, ROUND(cs.sp/co.custs,2) cac, co.rev, cs.sp, co.custs
        FROM co JOIN cs ON co.ch=cs.ch ORDER BY roas DESC
    """).fetchall()

    rfm = conn.execute("""
        WITH rfm AS (
            SELECT customer_id, CAST(julianday('2026-12-01')-julianday(MAX(order_date)) AS INT) rec,
                   COUNT(order_id) freq, ROUND(SUM(net_revenue_usd),2) mon
            FROM fact_orders WHERE order_status='Delivered' GROUP BY customer_id
        )
        SELECT CASE
            WHEN freq >= 5 AND rec <= 90 THEN 'Champions'
            WHEN freq >= 3 AND rec <= 150 THEN 'Loyal Customers'
            WHEN rec <= 60 THEN 'Recent Buyers'
            WHEN rec > 240 THEN 'At Risk / Dormant'
            ELSE 'Potential Loyalists' END seg,
            COUNT(*) cnt, ROUND(SUM(mon),2) rev
        FROM rfm GROUP BY seg ORDER BY rev DESC
    """).fetchall()

    monthly = conn.execute("""
        SELECT SUBSTR(order_date,1,7) ym, ROUND(SUM(net_revenue_usd),2)
        FROM fact_orders WHERE order_status='Delivered' GROUP BY ym ORDER BY ym
    """).fetchall()
    conn.close()

    kpis = [
        ("Delivered Revenue", f"${net:,.2f}", f"{deliv:,} delivered orders"),
        ("Contribution Margin", f"${cm:,.2f}", f"{round(cm/net*100,1)}% of delivered rev"),
        ("Total Ad Spend", f"${ad_spend:,.2f}", f"Blended ROAS: {roas}x"),
        ("Avg Order Value", f"${aov:,.2f}", "Delivered orders"),
    ]
    sec = f"""
    <div class="panel"><h2>Monthly Delivered Revenue Trend</h2>{svg_trend_chart(monthly, "#0d9488")}</div>
    <div class="grid-2">
      <div class="panel"><h2>Channel ROAS (Revenue / Spend)</h2>{svg_bar_chart([(r[0], r[1], f"(CAC ${r[2]:,.0f})") for r in ch_rows], lambda v: f"{v:.2f}x", "#0d9488")}</div>
      <div class="panel"><h2>RFM Segment Revenue</h2>{svg_bar_chart([(r[0], r[2], f"({r[1]} buyers)") for r in rfm], bar_color="#d97706")}</div>
    </div>"""
    html = wrap_page(
        "Project 2: E-Commerce BI & Unit Economics Dashboard",
        "Interactive web preview generated from verified SQLite ecommerce_bi.db (2,800 orders, 600 customers)",
        ["Unit Economics", "ROAS & CAC", "RFM Segmentation"],
        kpis, sec,
        ["Acquisition Channel", "ROAS", "CAC ($)", "Delivered Revenue ($)", "Ad Spend ($)", "Customers Acquired"],
        ch_rows
    )
    out = os.path.join(pdir, "dashboard.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("Wrote", out)


def build_p3():
    pdir = os.path.join(PROJ_ROOT, "03_HR_Analytics_Dashboard")
    conn = sqlite3.connect(os.path.join(pdir, "data", "hr_analytics.db"))
    tot, act, leav, attr, sal, ten = conn.execute("""
        SELECT COUNT(*), SUM(CASE WHEN attrition_flag=0 THEN 1 ELSE 0 END), SUM(attrition_flag),
               ROUND(SUM(attrition_flag)*100.0/COUNT(*),2), ROUND(AVG(annual_salary_usd),0), ROUND(AVG(tenure_years),2)
        FROM hr_employees
    """).fetchone()
    depts = conn.execute("""
        SELECT e.department, COUNT(*), SUM(e.attrition_flag),
               ROUND(SUM(e.attrition_flag)*100.0/COUNT(*),2) rate,
               ROUND(AVG(e.annual_salary_usd),0), ROUND(AVG(p.engagement_score),2)
        FROM hr_employees e JOIN hr_performance_surveys p ON e.employee_id=p.employee_id
        GROUP BY e.department ORDER BY rate DESC
    """).fetchall()
    ot = conn.execute("""
        SELECT CASE WHEN avg_overtime_hrs_month=0 THEN '0 hrs (None)'
                    WHEN avg_overtime_hrs_month<=12 THEN '1-12 hrs (Moderate)'
                    ELSE '20+ hrs (Burnout Risk)' END band,
               ROUND(SUM(attrition_flag)*100.0/COUNT(*),2) rate, COUNT(*) cnt
        FROM hr_employees GROUP BY band ORDER BY rate DESC
    """).fetchall()
    reasons = conn.execute("""
        SELECT attrition_reason, COUNT(*), ROUND(COUNT(*)*100.0/SUM(COUNT(*)) OVER(),1)
        FROM hr_employees WHERE attrition_flag=1 GROUP BY attrition_reason ORDER BY 2 DESC
    """).fetchall()
    conn.close()

    kpis = [
        ("Active Headcount", f"{act:,}", f"Out of {tot:,} tracked"),
        ("Attrition Rate", f"{attr}%", f"{leav} leavers total"),
        ("Avg Annual Salary", f"${sal:,.0f}", "Across all departments"),
        ("Avg Tenure", f"{ten} yrs", "Workforce average"),
    ]
    sec = f"""
    <div class="grid-2">
      <div class="panel"><h2>Attrition Rate % by Department</h2>{svg_bar_chart([(r[0], r[3], f"({r[2]}/{r[1]} left)") for r in depts], lambda v: f"{v:.1f}%", "#dc2626")}</div>
      <div class="panel"><h2>Overtime Burnout vs. Attrition Rate %</h2>{svg_bar_chart([(r[0], r[1], f"({r[2]} staff)") for r in ot], lambda v: f"{v:.1f}%", "#0ea5e9")}</div>
    </div>
    <div class="panel"><h2>Top Exit Reasons (Leavers)</h2>{svg_bar_chart([(r[0], r[1], f"({r[2]}%)") for r in reasons], lambda v: f"{int(v)} exits", "#475569")}</div>"""
    html = wrap_page(
        "Project 3: People & HR Attrition Dashboard",
        "Interactive web preview generated from verified SQLite hr_analytics.db (500 synthetic employees)",
        ["People Analytics", "Burnout Risk", "SQLite Verified"],
        kpis, sec,
        ["Department", "Headcount", "Leavers", "Attrition %", "Avg Salary ($)", "Avg Engagement (1-5)"],
        depts
    )
    out = os.path.join(pdir, "dashboard.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("Wrote", out)


def build_p5():
    pdir = os.path.join(PROJ_ROOT, "05_SQL_Business_Analytics")
    conn = sqlite3.connect(os.path.join(pdir, "data", "business_analytics.db"))
    tot, act, churned, mrr, arr = conn.execute("""
        SELECT COUNT(*), SUM(CASE WHEN status='Active' THEN 1 ELSE 0 END),
               SUM(CASE WHEN status='Churned' THEN 1 ELSE 0 END),
               ROUND(SUM(CASE WHEN status='Active' THEN mrr_usd ELSE 0 END),2),
               ROUND(SUM(CASE WHEN status='Active' THEN mrr_usd ELSE 0 END)*12,2)
        FROM subscriptions
    """).fetchone()
    leak = conn.execute("SELECT ROUND(SUM(amount_usd),2) FROM invoices WHERE payment_status IN ('Failed','Pending')").fetchone()[0]
    tiers = conn.execute("""
        SELECT plan_tier, ROUND(SUM(CASE WHEN status='Active' THEN mrr_usd ELSE 0 END),2) amrr,
               ROUND(SUM(CASE WHEN status='Churned' THEN 1 ELSE 0 END)*100.0/COUNT(*),1) ch
        FROM subscriptions GROUP BY plan_tier ORDER BY amrr DESC
    """).fetchall()
    countries = conn.execute("""
        SELECT a.country, ROUND(SUM(i.amount_usd),2) rev, COUNT(DISTINCT a.account_id) accs
        FROM accounts a JOIN invoices i ON a.account_id=i.account_id WHERE i.payment_status='Paid'
        GROUP BY a.country ORDER BY rev DESC
    """).fetchall()
    monthly = conn.execute("""
        SELECT SUBSTR(invoice_date,1,7) ym, ROUND(SUM(amount_usd),2)
        FROM invoices WHERE payment_status='Paid' GROUP BY ym ORDER BY ym
    """).fetchall()
    watchlist = conn.execute("""
        SELECT a.account_id, a.company_name, s.plan_tier, s.mrr_usd,
               ROUND(COALESCE(AVG(t.csat_score),5.0),2) avg_csat,
               SUM(CASE WHEN i.payment_status='Failed' THEN 1 ELSE 0 END) failed_inv
        FROM accounts a JOIN subscriptions s ON a.account_id=s.account_id
        LEFT JOIN support_tickets t ON a.account_id=t.account_id
        LEFT JOIN invoices i ON a.account_id=i.account_id
        WHERE s.status='Active' AND s.plan_tier IN ('Growth','Scale')
        GROUP BY a.account_id, a.company_name, s.plan_tier, s.mrr_usd
        HAVING avg_csat < 3.5 OR failed_inv > 0 ORDER BY s.mrr_usd DESC LIMIT 20
    """).fetchall()
    conn.close()

    kpis = [
        ("Active MRR", f"${mrr:,.2f}", f"ARR: ${arr:,.0f}"),
        ("Active Accounts", f"{act}", f"{churned} churned of {tot}"),
        ("Invoice Leakage", f"${leak:,.2f}", "Failed & Pending invoices"),
        ("Watchlist Accounts", f"{len(watchlist)}+", "Growth/Scale at risk"),
    ]
    sec = f"""
    <div class="panel"><h2>Monthly Collected SaaS Revenue</h2>{svg_trend_chart(monthly, "#1e40af")}</div>
    <div class="grid-2">
      <div class="panel"><h2>Active MRR by Plan Tier</h2>{svg_bar_chart([(r[0], r[1], f"({r[2]}% churn)") for r in tiers], bar_color="#1e40af")}</div>
      <div class="panel"><h2>Paid Revenue by Country</h2>{svg_bar_chart([(r[0], r[1], f"({r[2]} accounts)") for r in countries], bar_color="#0d9488")}</div>
    </div>"""
    html = wrap_page(
        "Project 5: SQL Business Analytics & SaaS Revenue Dashboard",
        "Interactive web preview generated from verified SQLite business_analytics.db (15 SQL queries)",
        ["15 SQL Queries", "CTEs & Window Functions", "Churn Watchlist"],
        kpis, sec,
        ["Account ID", "Company", "Plan Tier", "MRR ($)", "Avg CSAT", "Failed Invoices"],
        watchlist
    )
    out = os.path.join(pdir, "dashboard.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("Wrote", out)


if __name__ == "__main__":
    build_p1()
    build_p2()
    build_p3()
    build_p5()
