"""
Generates interactive, editorial-grade HTML dashboards (dashboard.html) for ALL 5
portfolio projects directly from the verified SQLite databases and Project 4 CSVs.
Includes live client-side slicers (filter by Region / Channel / Department / Tier / Exception),
dynamic KPI recalculation, SVG charts, and sortable breakdown tables.
"""
import csv
import json
import os
import sqlite3
from html import escape

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ_ROOT = os.path.join(ROOT, "02_Portfolio_Projects")


COMMON_CSS = """
  * { box-sizing: border-box; }
  body { margin: 0; font-family: "Inter", "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif; background: #fafaf9; color: #09090b; line-height: 1.55; -webkit-font-smoothing: antialiased; }
  .num { font-variant-numeric: tabular-nums; }
  .topbar { background: #ffffff; border-bottom: 1px solid #e4e4e7; padding: 16px 28px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; position: sticky; top: 0; z-index: 30; }
  .topbar h1 { margin: 0; font-family: Georgia, "Times New Roman", serif; font-size: 1.25rem; font-weight: 600; letter-spacing: -0.015em; }
  .topbar p { margin: 2px 0 0; color: #52525b; font-size: 0.85rem; }
  .nav-actions { display: flex; gap: 14px; align-items: center; font-size: 0.86rem; font-weight: 600; }
  .nav-actions a { text-decoration: none; color: #115e59; }
  .nav-actions a:hover { text-decoration: underline; }
  .container { max-width: 1140px; margin: 24px auto; padding: 0 24px 48px; }
  .slicer-bar { background: #ffffff; border: 1px solid #e4e4e7; border-radius: 8px; padding: 12px 16px; margin-bottom: 18px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }
  .slicer-group { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .slicer-group label { font-size: 0.8rem; font-weight: 600; color: #52525b; text-transform: uppercase; letter-spacing: 0.05em; }
  select, input[type="search"] { padding: 7px 11px; border: 1px solid #d4d4d8; border-radius: 6px; font-size: 0.86rem; background: #fafaf9; color: #09090b; }
  .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 14px; margin-bottom: 18px; }
  .kpi { background: #ffffff; border: 1px solid #e4e4e7; border-radius: 8px; padding: 16px 18px; }
  .kpi-title { font-size: 0.74rem; color: #71717a; text-transform: uppercase; letter-spacing: 0.06em; font-weight: 600; }
  .kpi-val { font-size: 1.55rem; font-weight: 700; color: #09090b; margin: 6px 0 2px; font-variant-numeric: tabular-nums; }
  .kpi-sub { font-size: 0.8rem; color: #52525b; }
  .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(350px, 1fr)); gap: 18px; margin-bottom: 18px; }
  .panel { background: #ffffff; border: 1px solid #e4e4e7; border-radius: 8px; padding: 20px; margin-bottom: 18px; }
  .panel h2 { margin: 0 0 14px; font-size: 0.96rem; font-weight: 600; color: #09090b; border-bottom: 1px solid #f4f4f5; padding-bottom: 8px; }
  .bar-row { margin-bottom: 11px; }
  .bar-label { display: flex; justify-content: space-between; font-size: 0.84rem; margin-bottom: 4px; gap: 8px; }
  .bar-val { font-weight: 600; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .bar-val small { font-weight: 400; color: #71717a; }
  .bar-track { height: 8px; background: #f4f4f5; border-radius: 4px; overflow: hidden; }
  .bar-fill { height: 100%; border-radius: 4px; transition: width 0.25s ease; }
  .trend-svg { width: 100%; height: auto; display: block; }
  table { width: 100%; border-collapse: collapse; font-size: 0.85rem; font-variant-numeric: tabular-nums; }
  th { background: #f4f4f5; text-align: left; padding: 9px 10px; border-bottom: 1px solid #d4d4d8; font-weight: 600; cursor: pointer; user-select: none; }
  th:hover { background: #e4e4e7; }
  td { padding: 8px 10px; border-bottom: 1px solid #f4f4f5; }
  tr:hover td { background: #fafaf9; }
  .note-strip { font-size: 0.82rem; color: #52525b; background: #f4f4f5; border-left: 3px solid #0f766e; padding: 10px 14px; border-radius: 4px; margin-bottom: 18px; }
"""


def svg_trend_chart(points, color="#0f766e", val_prefix="$"):
    if not points:
        return ""
    w, h = 760, 200
    pad_l, pad_r, pad_t, pad_b = 54, 18, 18, 30
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    max_v = max(v for _, v in points) or 1
    coords = []
    for i, (lbl, v) in enumerate(points):
        x = pad_l + (i / max(1, len(points) - 1)) * plot_w
        y = pad_t + plot_h - (v / max_v) * plot_h
        coords.append((x, y, lbl, v))
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y, _, _ in coords)
    area = f"{pad_l:.1f},{pad_t + plot_h:.1f} " + poly + f" {coords[-1][0]:.1f},{pad_t + plot_h:.1f}"
    circles = [
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{color}"><title>{escape(lbl)}: {val_prefix}{v:,.2f}</title></circle>'
        for x, y, lbl, v in coords
    ]
    step = max(1, len(coords) // 8)
    x_labels = [
        f'<text x="{x:.1f}" y="{h - 8}" text-anchor="middle" font-size="10" fill="#71717a">{escape(lbl)}</text>'
        for i, (x, _, lbl, _) in enumerate(coords) if i % step == 0 or i == len(coords) - 1
    ]
    return (
        f'<svg viewBox="0 0 {w} {h}" class="trend-svg">'
        f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t+plot_h}" stroke="#e4e4e7"/>'
        f'<line x1="{pad_l}" y1="{pad_t+plot_h}" x2="{w-pad_r}" y2="{pad_t+plot_h}" stroke="#e4e4e7"/>'
        f'<text x="{pad_l-6}" y="{pad_t+8}" text-anchor="end" font-size="10" fill="#71717a">{val_prefix}{max_v:,.0f}</text>'
        f'<text x="{pad_l-6}" y="{pad_t+plot_h}" text-anchor="end" font-size="10" fill="#71717a">{val_prefix}0</text>'
        f'<polygon points="{area}" fill="{color}" fill-opacity="0.10"/>'
        f'<polyline points="{poly}" fill="none" stroke="{color}" stroke-width="2.2"/>'
        + "".join(circles) + "".join(x_labels) + "</svg>"
    )


def interactive_dashboard_shell(title, subtitle, filter_label, filter_options, note_text, body_html, data_json, js_render_fn):
    opts_html = '<option value="ALL">All</option>' + "".join(
        f'<option value="{escape(o)}">{escape(o)}</option>' for o in filter_options
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{escape(title)}</title>
  <style>{COMMON_CSS}</style>
</head>
<body>
  <header class="topbar">
    <div>
      <h1>{escape(title)}</h1>
      <p>{escape(subtitle)}</p>
    </div>
    <div class="nav-actions">
      <a href="../../index.html">&larr; Portfolio Home</a>
      <a href="./README.md">Documentation &amp; Methodology</a>
    </div>
  </header>

  <main class="container">
    <div class="note-strip">{escape(note_text)}</div>

    <div class="slicer-bar">
      <div class="slicer-group">
        <label for="dimFilter">{escape(filter_label)}</label>
        <select id="dimFilter" onchange="renderAll()">{opts_html}</select>
      </div>
      <div class="slicer-group">
        <label for="tblSearch">Search</label>
        <input type="search" id="tblSearch" placeholder="Filter table..." oninput="renderTableOnly()" />
      </div>
    </div>

    <div class="kpis" id="kpiStrip"></div>
    {body_html}
    <div class="panel">
      <h2>Detailed Breakdown (Click any column header to sort)</h2>
      <div style="overflow-x:auto;">
        <table id="dataTbl">
          <thead id="tblHead"></thead>
          <tbody id="tblBody"></tbody>
        </table>
      </div>
    </div>
  </main>

  <script>
    const DATA = {data_json};
    let sortCol = -1;
    let sortAsc = true;

    function esc(s) {{
      return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
    }}

    function drawBars(elId, items, fmtFn, color) {{
      const el = document.getElementById(elId);
      if (!items.length) {{ el.innerHTML = '<p style="color:#71717a;font-size:0.86rem;">No rows in selection.</p>'; return; }}
      const mx = Math.max(...items.map(x => x.val)) || 1;
      el.innerHTML = items.map(it => {{
        const pct = Math.max(2, (it.val / mx) * 100).toFixed(1);
        return `<div class="bar-row">
          <div class="bar-label"><span>${{esc(it.label)}}</span><span class="bar-val">${{esc(fmtFn(it.val))}} <small>${{esc(it.sub || '')}}</small></span></div>
          <div class="bar-track"><div class="bar-fill" style="width:${{pct}}%;background:${{color}};"></div></div>
        </div>`;
      }}).join('');
    }}

    function sortBy(idx) {{
      if (sortCol === idx) sortAsc = !sortAsc;
      else {{ sortCol = idx; sortAsc = false; }}
      renderTableOnly();
    }}

    {js_render_fn}

    renderAll();
  </script>
</body>
</html>"""


def build_p1():
    pdir = os.path.join(PROJ_ROOT, "01_Retail_Sales_Analytics")
    conn = sqlite3.connect(os.path.join(pdir, "data", "retail_sales.db"))
    rows = conn.execute("""
        SELECT s.region, s.country, s.store_name, s.store_format, p.category, p.product_name,
               COUNT(f.order_id) AS orders, SUM(f.quantity) AS units,
               ROUND(SUM(f.net_sales_usd),2) AS net_sales, ROUND(SUM(f.profit_usd),2) AS profit
        FROM fact_sales f
        JOIN dim_stores s ON f.store_id = s.store_id
        JOIN dim_products p ON f.product_id = p.product_id
        WHERE f.is_returned = 0
        GROUP BY s.region, s.country, s.store_name, s.store_format, p.category, p.product_name
    """).fetchall()
    monthly = conn.execute("""
        SELECT SUBSTR(order_date,1,7) ym, ROUND(SUM(net_sales_usd),2)
        FROM fact_sales WHERE is_returned=0 GROUP BY ym ORDER BY ym
    """).fetchall()
    regions = sorted({r[0] for r in rows})
    conn.close()

    payload = json.dumps([
        {"region": r[0], "country": r[1], "store": r[2], "format": r[3], "category": r[4],
         "product": r[5], "orders": r[6], "units": r[7], "sales": r[8], "profit": r[9]}
        for r in rows
    ])
    body = f"""
    <div class="panel"><h2>Overall Monthly Net Sales Trend (2025–2026)</h2>{svg_trend_chart(monthly, "#0f766e")}</div>
    <div class="grid-2">
      <div class="panel"><h2>Net Sales by Store</h2><div id="chartStores"></div></div>
      <div class="panel"><h2>Top Products by Profit</h2><div id="chartProds"></div></div>
    </div>"""

    js = """
    let currentRows = [];
    function renderAll() {
      const reg = document.getElementById('dimFilter').value;
      const sub = reg === 'ALL' ? DATA : DATA.filter(d => d.region === reg);
      const sales = sub.reduce((a,b) => a + b.sales, 0);
      const prof = sub.reduce((a,b) => a + b.profit, 0);
      const ords = sub.reduce((a,b) => a + b.orders, 0);
      const units = sub.reduce((a,b) => a + b.units, 0);
      const margin = sales ? (prof / sales * 100).toFixed(2) : '0.00';
      const aov = ords ? (sales / ords).toFixed(2) : '0.00';

      document.getElementById('kpiStrip').innerHTML = [
        ['Net Sales (Completed)', '$' + sales.toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2}), reg === 'ALL' ? 'All 4 regions' : reg],
        ['Total Profit', '$' + prof.toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2}), margin + '% profit margin'],
        ['Completed Orders', ords.toLocaleString(), units.toLocaleString() + ' units sold'],
        ['Average Order Value', '$' + aov, 'Per completed order']
      ].map(([t,v,s]) => `<div class="kpi"><div class="kpi-title">${t}</div><div class="kpi-val">${v}</div><div class="kpi-sub">${s}</div></div>`).join('');

      const byStore = {};
      sub.forEach(d => {
        if (!byStore[d.store]) byStore[d.store] = {s:0, p:0};
        byStore[d.store].s += d.sales; byStore[d.store].p += d.profit;
      });
      drawBars('chartStores', Object.entries(byStore).map(([k,v]) => ({
        label: k, val: v.s, sub: `(${(v.p/v.s*100).toFixed(1)}% margin)`
      })).sort((a,b) => b.val - a.val), v => '$' + v.toLocaleString(undefined,{maximumFractionDigits:0}), '#18181b');

      const byProd = {};
      sub.forEach(d => {
        if (!byProd[d.product]) byProd[d.product] = {s:0, p:0};
        byProd[d.product].s += d.sales; byProd[d.product].p += d.profit;
      });
      drawBars('chartProds', Object.entries(byProd).map(([k,v]) => ({
        label: k, val: v.p, sub: `(${(v.p/v.s*100).toFixed(1)}% margin)`
      })).sort((a,b) => b.val - a.val).slice(0,8), v => '$' + v.toLocaleString(undefined,{maximumFractionDigits:0}), '#0f766e');

      // Store summary table rows
      const tblMap = {};
      sub.forEach(d => {
        const key = d.region + '|' + d.country + '|' + d.store + '|' + d.category;
        if (!tblMap[key]) tblMap[key] = [d.region, d.country, d.store, d.category, 0, 0, 0];
        tblMap[key][4] += d.orders; tblMap[key][5] += d.sales; tblMap[key][6] += d.profit;
      });
      currentRows = Object.values(tblMap).map(r => [r[0], r[1], r[2], r[3], r[4], Number(r[5].toFixed(2)), Number(r[6].toFixed(2)), Number((r[6]/r[5]*100).toFixed(2))]);
      renderTableOnly();
    }

    function renderTableOnly() {
      const headers = ['Region','Country','Store','Category','Orders','Net Sales ($)','Profit ($)','Margin %'];
      document.getElementById('tblHead').innerHTML = '<tr>' + headers.map((h,i) => `<th onclick="sortBy(${i})">${h}</th>`).join('') + '</tr>';
      const q = document.getElementById('tblSearch').value.toLowerCase();
      let rows = currentRows.filter(r => r.join(' ').toLowerCase().includes(q));
      if (sortCol >= 0) {
        rows = [...rows].sort((a,b) => typeof a[sortCol]==='number' ? (sortAsc ? a[sortCol]-b[sortCol] : b[sortCol]-a[sortCol]) : (sortAsc ? String(a[sortCol]).localeCompare(b[sortCol]) : String(b[sortCol]).localeCompare(a[sortCol])));
      }
      document.getElementById('tblBody').innerHTML = rows.map(r => '<tr>' + r.map((c,i) => `<td>${i===5||i===6 ? '$'+c.toLocaleString(undefined,{minimumFractionDigits:2}) : i===7 ? c+'%' : esc(c)}</td>`).join('') + '</tr>').join('');
    }"""
    html = interactive_dashboard_shell(
        "Retail Sales & Margin Analytics",
        "Project 01 · Interactive Star-Schema View (Synthetic Dataset)",
        "Region", regions,
        "Filter by Region above or click any column header to sort. All metrics exclude returned orders (is_returned = 0).",
        body, payload, js
    )
    with open(os.path.join(pdir, "dashboard.html"), "w", encoding="utf-8") as f:
        f.write(html)


def build_p2():
    pdir = os.path.join(PROJ_ROOT, "02_Ecommerce_BI_Dashboard")
    conn = sqlite3.connect(os.path.join(pdir, "data", "ecommerce_bi.db"))
    rows = conn.execute("""
        SELECT c.acquisition_channel, c.country, p.category,
               COUNT(o.order_id) AS orders,
               ROUND(SUM(o.net_revenue_usd),2) AS revenue,
               ROUND(SUM(o.contribution_margin_usd),2) AS cm
        FROM fact_orders o
        JOIN dim_customers c ON o.customer_id = c.customer_id
        JOIN dim_products p ON o.product_id = p.product_id
        WHERE o.order_status = 'Delivered'
        GROUP BY c.acquisition_channel, c.country, p.category
    """).fetchall()
    spend = dict(conn.execute("SELECT acquisition_channel, ROUND(SUM(ad_spend_usd),2) FROM fact_marketing_spend GROUP BY acquisition_channel").fetchall())
    monthly = conn.execute("SELECT SUBSTR(order_date,1,7) ym, ROUND(SUM(net_revenue_usd),2) FROM fact_orders WHERE order_status='Delivered' GROUP BY ym ORDER BY ym").fetchall()
    channels = sorted({r[0] for r in rows})
    conn.close()

    payload = json.dumps({
        "rows": [{"channel": r[0], "country": r[1], "category": r[2], "orders": r[3], "rev": r[4], "cm": r[5]} for r in rows],
        "spend": spend
    })
    body = f"""
    <div class="panel"><h2>Monthly Delivered Revenue Trend</h2>{svg_trend_chart(monthly, "#0f766e")}</div>
    <div class="grid-2">
      <div class="panel"><h2>Revenue by Country</h2><div id="chartCountry"></div></div>
      <div class="panel"><h2>Contribution Margin by Category</h2><div id="chartCat"></div></div>
    </div>"""
    js = """
    let currentRows = [];
    function renderAll() {
      const ch = document.getElementById('dimFilter').value;
      const sub = ch === 'ALL' ? DATA.rows : DATA.rows.filter(d => d.channel === ch);
      const rev = sub.reduce((a,b) => a + b.rev, 0);
      const cm = sub.reduce((a,b) => a + b.cm, 0);
      const ords = sub.reduce((a,b) => a + b.orders, 0);
      const adSpend = ch === 'ALL' ? Object.values(DATA.spend).reduce((a,b)=>a+b,0) : (DATA.spend[ch] || 0);
      const roas = adSpend ? (rev / adSpend).toFixed(2) : '0.00';

      document.getElementById('kpiStrip').innerHTML = [
        ['Delivered Revenue', '$' + rev.toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2}), ords.toLocaleString() + ' delivered orders'],
        ['Contribution Margin', '$' + cm.toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2}), (rev ? (cm/rev*100).toFixed(1) : '0') + '% of revenue'],
        ['Ad Spend', '$' + adSpend.toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2}), ch === 'ALL' ? 'All 5 channels' : ch],
        ['Channel ROAS', roas + 'x', 'Delivered rev / ad spend']
      ].map(([t,v,s]) => `<div class="kpi"><div class="kpi-title">${t}</div><div class="kpi-val">${v}</div><div class="kpi-sub">${s}</div></div>`).join('');

      const byCtry = {};
      sub.forEach(d => { byCtry[d.country] = (byCtry[d.country]||0) + d.rev; });
      drawBars('chartCountry', Object.entries(byCtry).map(([k,v]) => ({label:k, val:v})).sort((a,b)=>b.val-a.val), v => '$'+v.toLocaleString(undefined,{maximumFractionDigits:0}), '#18181b');

      const byCat = {};
      sub.forEach(d => { byCat[d.category] = (byCat[d.category]||0) + d.cm; });
      drawBars('chartCat', Object.entries(byCat).map(([k,v]) => ({label:k, val:v})).sort((a,b)=>b.val-a.val), v => '$'+v.toLocaleString(undefined,{maximumFractionDigits:0}), '#0f766e');

      currentRows = sub.map(d => [d.channel, d.country, d.category, d.orders, d.rev, d.cm, Number((d.cm/d.rev*100).toFixed(1))]);
      renderTableOnly();
    }
    function renderTableOnly() {
      const headers = ['Channel','Country','Category','Delivered Orders','Net Revenue ($)','Contribution Margin ($)','Margin %'];
      document.getElementById('tblHead').innerHTML = '<tr>' + headers.map((h,i) => `<th onclick="sortBy(${i})">${h}</th>`).join('') + '</tr>';
      const q = document.getElementById('tblSearch').value.toLowerCase();
      let rows = currentRows.filter(r => r.join(' ').toLowerCase().includes(q));
      if (sortCol >= 0) {
        rows = [...rows].sort((a,b) => typeof a[sortCol]==='number' ? (sortAsc ? a[sortCol]-b[sortCol] : b[sortCol]-a[sortCol]) : (sortAsc ? String(a[sortCol]).localeCompare(b[sortCol]) : String(b[sortCol]).localeCompare(a[sortCol])));
      }
      document.getElementById('tblBody').innerHTML = rows.map(r => '<tr>' + r.map((c,i) => `<td>${i===4||i===5 ? '$'+c.toLocaleString(undefined,{minimumFractionDigits:2}) : i===6 ? c+'%' : esc(c)}</td>`).join('') + '</tr>').join('');
    }"""
    html = interactive_dashboard_shell(
        "E-Commerce Unit Economics & ROAS",
        "Project 02 · Orders, COGS, Shipping & Ad Spend Attribution (Synthetic Dataset)",
        "Acquisition Channel", channels,
        "Slice by Acquisition Channel to compare ad spend against actual delivered contribution margin.",
        body, payload, js
    )
    with open(os.path.join(pdir, "dashboard.html"), "w", encoding="utf-8") as f:
        f.write(html)


def build_p3():
    pdir = os.path.join(PROJ_ROOT, "03_HR_Analytics_Dashboard")
    conn = sqlite3.connect(os.path.join(pdir, "data", "hr_analytics.db"))
    rows = conn.execute("""
        SELECT e.department, e.location, e.job_role, e.attrition_flag, e.annual_salary_usd,
               e.tenure_years, e.avg_overtime_hrs_month, p.engagement_score, e.attrition_reason
        FROM hr_employees e JOIN hr_performance_surveys p ON e.employee_id = p.employee_id
    """).fetchall()
    depts = sorted({r[0] for r in rows})
    conn.close()

    payload = json.dumps([
        {"dept": r[0], "loc": r[1], "role": r[2], "left": r[3], "sal": r[4], "ten": r[5], "ot": r[6], "eng": r[7], "reason": r[8]}
        for r in rows
    ])
    body = """
    <div class="grid-2">
      <div class="panel"><h2>Attrition Rate % by Overtime Band</h2><div id="chartOT"></div></div>
      <div class="panel"><h2>Attrition Rate % by Location</h2><div id="chartLoc"></div></div>
    </div>"""
    js = """
    let currentRows = [];
    function renderAll() {
      const dept = document.getElementById('dimFilter').value;
      const sub = dept === 'ALL' ? DATA : DATA.filter(d => d.dept === dept);
      const tot = sub.length;
      const leavers = sub.filter(d => d.left === 1).length;
      const active = tot - leavers;
      const attr = tot ? (leavers / tot * 100).toFixed(1) : '0.0';
      const avgSal = tot ? Math.round(sub.reduce((a,b)=>a+b.sal,0) / tot) : 0;
      const avgEng = tot ? (sub.reduce((a,b)=>a+b.eng,0) / tot).toFixed(2) : '0.00';

      document.getElementById('kpiStrip').innerHTML = [
        ['Active Headcount', active.toLocaleString(), 'Out of ' + tot + ' tracked'],
        ['Attrition Rate', attr + '%', leavers + ' leavers'],
        ['Average Salary', '$' + avgSal.toLocaleString(), 'Annualized USD'],
        ['Avg Engagement', avgEng + ' / 5', 'Employee survey score']
      ].map(([t,v,s]) => `<div class="kpi"><div class="kpi-title">${t}</div><div class="kpi-val">${v}</div><div class="kpi-sub">${s}</div></div>`).join('');

      const bands = {'0 hrs (None)': [0,0], '1-12 hrs (Moderate)': [0,0], '20+ hrs (High Burnout)': [0,0]};
      sub.forEach(d => {
        const b = d.ot === 0 ? '0 hrs (None)' : d.ot <= 12 ? '1-12 hrs (Moderate)' : '20+ hrs (High Burnout)';
        bands[b][0] += 1; bands[b][1] += d.left;
      });
      drawBars('chartOT', Object.entries(bands).map(([k,[t,l]]) => ({
        label: k, val: t ? Number((l/t*100).toFixed(1)) : 0, sub: `(${l}/${t} left)`
      })).sort((a,b)=>b.val-a.val), v => v.toFixed(1)+'%', '#b91c1c');

      const byLoc = {};
      sub.forEach(d => { if(!byLoc[d.loc]) byLoc[d.loc]=[0,0]; byLoc[d.loc][0]+=1; byLoc[d.loc][1]+=d.left; });
      drawBars('chartLoc', Object.entries(byLoc).map(([k,[t,l]]) => ({
        label: k, val: t ? Number((l/t*100).toFixed(1)) : 0, sub: `(${l}/${t} left)`
      })).sort((a,b)=>b.val-a.val), v => v.toFixed(1)+'%', '#0f766e');

      const roleMap = {};
      sub.forEach(d => {
        const k = d.dept + '|' + d.role;
        if (!roleMap[k]) roleMap[k] = [d.dept, d.role, 0, 0, 0, 0];
        roleMap[k][2]+=1; roleMap[k][3]+=d.left; roleMap[k][4]+=d.sal; roleMap[k][5]+=d.eng;
      });
      currentRows = Object.values(roleMap).map(r => [r[0], r[1], r[2], r[3], Number((r[3]/r[2]*100).toFixed(1)), Math.round(r[4]/r[2]), Number((r[5]/r[2]).toFixed(2))]);
      renderTableOnly();
    }
    function renderTableOnly() {
      const headers = ['Department','Job Role','Staff','Leavers','Attrition %','Avg Salary ($)','Avg Engagement'];
      document.getElementById('tblHead').innerHTML = '<tr>' + headers.map((h,i) => `<th onclick="sortBy(${i})">${h}</th>`).join('') + '</tr>';
      const q = document.getElementById('tblSearch').value.toLowerCase();
      let rows = currentRows.filter(r => r.join(' ').toLowerCase().includes(q));
      if (sortCol >= 0) {
        rows = [...rows].sort((a,b) => typeof a[sortCol]==='number' ? (sortAsc ? a[sortCol]-b[sortCol] : b[sortCol]-a[sortCol]) : (sortAsc ? String(a[sortCol]).localeCompare(b[sortCol]) : String(b[sortCol]).localeCompare(a[sortCol])));
      }
      document.getElementById('tblBody').innerHTML = rows.map(r => '<tr>' + r.map((c,i) => `<td>${i===4 ? c+'%' : i===5 ? '$'+c.toLocaleString() : esc(c)}</td>`).join('') + '</tr>').join('');
    }"""
    html = interactive_dashboard_shell(
        "Workforce & Attrition Analytics",
        "Project 03 · People Ops, Engagement & Overtime Risk (Synthetic Dataset)",
        "Department", depts,
        "Filter by Department to inspect whether high overtime (20+ hrs/mo) correlates with elevated exits.",
        body, payload, js
    )
    with open(os.path.join(pdir, "dashboard.html"), "w", encoding="utf-8") as f:
        f.write(html)


def build_p4():
    pdir = os.path.join(PROJ_ROOT, "04_Python_Excel_Automation")
    clean_path = os.path.join(pdir, "output", "clean_orders.csv")
    exc_path = os.path.join(pdir, "output", "exceptions_log.csv")
    with open(clean_path, "r", encoding="utf-8") as f:
        clean_rows = list(csv.DictReader(f))
    with open(exc_path, "r", encoding="utf-8") as f:
        exc_rows = list(csv.DictReader(f))

    reasons = sorted({r["exception_reason"] for r in exc_rows})
    payload = json.dumps({
        "clean_count": len(clean_rows),
        "paid_orders": sum(1 for r in clean_rows if r["status"] == "Paid"),
        "paid_rev": round(sum(float(r["net_amount"]) for r in clean_rows if r["status"] == "Paid"), 2),
        "clean_sample": [[r["order_id"], r["order_date"], r["country"], r["product"], int(r["quantity"]), float(r["net_amount"]), r["status"]] for r in clean_rows[:40]],
        "exceptions": [[r["order_id"], r["raw_date"], r["country"], r["raw_qty"], r["raw_price"], r["source_file"], r["exception_reason"]] for r in exc_rows]
    })
    body = """
    <div class="grid-2">
      <div class="panel"><h2>Exceptions Caught by Validation Rule</h2><div id="chartExc"></div></div>
      <div class="panel"><h2>Sample Clean Standardized Output (First 12 Rows)</h2>
        <div style="overflow-x:auto;"><table><thead><tr><th>Order ID</th><th>ISO Date</th><th>Country</th><th>Qty</th><th>Net ($)</th><th>Status</th></tr></thead>
        <tbody id="cleanSampleBody"></tbody></table></div>
      </div>
    </div>"""
    js = """
    let currentRows = [];
    function renderAll() {
      const reason = document.getElementById('dimFilter').value;
      const excAll = DATA.exceptions;
      const excSub = reason === 'ALL' ? excAll : excAll.filter(r => r[6] === reason);
      const rawTotal = DATA.clean_count + excAll.length;

      document.getElementById('kpiStrip').innerHTML = [
        ['Raw Rows Ingested', rawTotal.toLocaleString(), '3 regional CSV files'],
        ['Clean Standardized Rows', DATA.clean_count.toLocaleString(), 'ISO dates & numeric prices'],
        ['Exceptions Isolated', excAll.length.toLocaleString(), 'Logged instead of silent drop'],
        ['Paid Net Revenue', '$' + DATA.paid_rev.toLocaleString(undefined,{minimumFractionDigits:2}), DATA.paid_orders + ' paid orders']
      ].map(([t,v,s]) => `<div class="kpi"><div class="kpi-title">${t}</div><div class="kpi-val">${v}</div><div class="kpi-sub">${s}</div></div>`).join('');

      const byR = {};
      excAll.forEach(r => { byR[r[6]] = (byR[r[6]]||0) + 1; });
      drawBars('chartExc', Object.entries(byR).map(([k,v]) => ({label:k, val:v})).sort((a,b)=>b.val-a.val), v => v + ' rows', '#b45309');

      document.getElementById('cleanSampleBody').innerHTML = DATA.clean_sample.slice(0,10).map(r =>
        `<tr><td>${esc(r[0])}</td><td>${esc(r[1])}</td><td>${esc(r[2])}</td><td>${r[4]}</td><td>$${r[5].toFixed(2)}</td><td>${esc(r[6])}</td></tr>`
      ).join('');

      currentRows = excSub;
      renderTableOnly();
    }
    function renderTableOnly() {
      const headers = ['Order ID','Raw Date','Country','Raw Qty','Raw Price','Source File','Exception Reason'];
      document.getElementById('tblHead').innerHTML = '<tr>' + headers.map((h,i) => `<th onclick="sortBy(${i})">${h}</th>`).join('') + '</tr>';
      const q = document.getElementById('tblSearch').value.toLowerCase();
      let rows = currentRows.filter(r => r.join(' ').toLowerCase().includes(q));
      if (sortCol >= 0) {
        rows = [...rows].sort((a,b) => sortAsc ? String(a[sortCol]).localeCompare(b[sortCol]) : String(b[sortCol]).localeCompare(a[sortCol]));
      }
      document.getElementById('tblBody').innerHTML = rows.map(r => '<tr>' + r.map(c => `<td>${esc(c)}</td>`).join('') + '</tr>').join('');
    }"""
    html = interactive_dashboard_shell(
        "Python & Excel Automation Inspector",
        "Project 04 · Automated Data Cleaning, Hygiene Audit & Excel Workbook Generator",
        "Exception Reason", reasons,
        "Inspect how the Python pipeline isolates duplicate IDs, bad dates, and invalid quantities into Exceptions_Log while preserving clean output.",
        body, payload, js
    )
    with open(os.path.join(pdir, "dashboard.html"), "w", encoding="utf-8") as f:
        f.write(html)


def build_p5():
    pdir = os.path.join(PROJ_ROOT, "05_SQL_Business_Analytics")
    conn = sqlite3.connect(os.path.join(pdir, "data", "business_analytics.db"))
    subs = conn.execute("""
        SELECT a.account_id, a.company_name, a.industry, a.country, s.plan_tier, s.mrr_usd, s.status,
               ROUND(COALESCE((SELECT AVG(t.csat_score) FROM support_tickets t WHERE t.account_id=a.account_id), 5.0), 2) AS avg_csat,
               (SELECT COUNT(*) FROM invoices i WHERE i.account_id=a.account_id AND i.payment_status='Failed') AS failed_cnt
        FROM accounts a JOIN subscriptions s ON a.account_id = s.account_id
    """).fetchall()
    leak = conn.execute("SELECT ROUND(SUM(amount_usd),2) FROM invoices WHERE payment_status IN ('Failed','Pending')").fetchone()[0]
    monthly = conn.execute("SELECT SUBSTR(invoice_date,1,7) ym, ROUND(SUM(amount_usd),2) FROM invoices WHERE payment_status='Paid' GROUP BY ym ORDER BY ym").fetchall()
    tiers = sorted({r[4] for r in subs})
    conn.close()

    payload = json.dumps({
        "subs": [{"id": r[0], "co": r[1], "ind": r[2], "ctry": r[3], "tier": r[4], "mrr": r[5], "status": r[6], "csat": r[7], "failed": r[8]} for r in subs],
        "leak": leak
    })
    body = f"""
    <div class="panel"><h2>Monthly Collected SaaS Revenue</h2>{svg_trend_chart(monthly, "#0f766e")}</div>
    <div class="grid-2">
      <div class="panel"><h2>Active MRR by Country</h2><div id="chartCtry"></div></div>
      <div class="panel"><h2>Active MRR by Industry</h2><div id="chartInd"></div></div>
    </div>"""
    js = """
    let currentRows = [];
    function renderAll() {
      const tier = document.getElementById('dimFilter').value;
      const sub = tier === 'ALL' ? DATA.subs : DATA.subs.filter(d => d.tier === tier);
      const act = sub.filter(d => d.status === 'Active');
      const mrr = act.reduce((a,b) => a + b.mrr, 0);
      const churnPct = sub.length ? ((sub.length - act.length) / sub.length * 100).toFixed(1) : '0.0';
      const watch = act.filter(d => d.csat < 3.5 || d.failed > 0);

      document.getElementById('kpiStrip').innerHTML = [
        ['Active MRR', '$' + mrr.toLocaleString(undefined,{minimumFractionDigits:2}), 'ARR: $' + (mrr*12).toLocaleString()],
        ['Active Accounts', act.length.toLocaleString(), churnPct + '% logo churn'],
        ['Total Uncollected Leakage', '$' + DATA.leak.toLocaleString(undefined,{minimumFractionDigits:2}), 'Failed & pending invoices'],
        ['At-Risk Active Accounts', watch.length.toLocaleString(), 'Low CSAT (<3.5) or failed invoice']
      ].map(([t,v,s]) => `<div class="kpi"><div class="kpi-title">${t}</div><div class="kpi-val">${v}</div><div class="kpi-sub">${s}</div></div>`).join('');

      const byC = {};
      act.forEach(d => { byC[d.ctry] = (byC[d.ctry]||0) + d.mrr; });
      drawBars('chartCtry', Object.entries(byC).map(([k,v]) => ({label:k, val:v})).sort((a,b)=>b.val-a.val), v => '$'+v.toLocaleString(), '#18181b');

      const byI = {};
      act.forEach(d => { byI[d.ind] = (byI[d.ind]||0) + d.mrr; });
      drawBars('chartInd', Object.entries(byI).map(([k,v]) => ({label:k, val:v})).sort((a,b)=>b.val-a.val), v => '$'+v.toLocaleString(), '#0f766e');

      currentRows = sub.map(d => [d.id, d.co, d.ind, d.ctry, d.tier, d.mrr, d.status, d.csat, d.failed]);
      renderTableOnly();
    }
    function renderTableOnly() {
      const headers = ['Account','Company','Industry','Country','Plan','MRR ($)','Status','Avg CSAT','Failed Inv'];
      document.getElementById('tblHead').innerHTML = '<tr>' + headers.map((h,i) => `<th onclick="sortBy(${i})">${h}</th>`).join('') + '</tr>';
      const q = document.getElementById('tblSearch').value.toLowerCase();
      let rows = currentRows.filter(r => r.join(' ').toLowerCase().includes(q));
      if (sortCol >= 0) {
        rows = [...rows].sort((a,b) => typeof a[sortCol]==='number' ? (sortAsc ? a[sortCol]-b[sortCol] : b[sortCol]-a[sortCol]) : (sortAsc ? String(a[sortCol]).localeCompare(b[sortCol]) : String(b[sortCol]).localeCompare(a[sortCol])));
      }
      document.getElementById('tblBody').innerHTML = rows.slice(0,80).map(r => '<tr>' + r.map((c,i) => `<td>${i===5 ? '$'+c.toLocaleString() : esc(c)}</td>`).join('') + '</tr>').join('');
    }"""
    html = interactive_dashboard_shell(
        "SaaS SQL Revenue & Churn Watchlist",
        "Project 05 · 15 Analytical SQL Queries & Account Health (Synthetic Dataset)",
        "Plan Tier", tiers,
        "Filter by Plan Tier (Starter / Growth / Scale) to inspect churn differences and failed-invoice risk.",
        body, payload, js
    )
    with open(os.path.join(pdir, "dashboard.html"), "w", encoding="utf-8") as f:
        f.write(html)


if __name__ == "__main__":
    build_p1()
    build_p2()
    build_p3()
    build_p4()
    build_p5()
    print("Built all 5 interactive dashboards successfully.")
