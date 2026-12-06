"""Monthly report: totals, GST by slab, top products, daily and payment-mode tables, CSV."""
import re

import calc
import dom
import store
from util import empty, esc, money as m, table

MONTH_RE = re.compile(r"^\d{4}-\d{2}$")
UDHAAR = '<small class="bad">Udhaar / due</small>'


def month_of(q):
    month = q.get("month", [""])[0]
    return month if MONTH_RE.match(month) else dom.today()[:7]


def sign(value):
    return "good" if value >= 0 else "bad"


def render(q, arg):
    month = month_of(q)
    lines = calc.month_lines(store.db["bills"], month)
    t = calc.summary(lines)

    def bills_in(pairs):
        return len({b["id"] for b, _ in pairs})

    def sales(pairs):
        return sum(calc.taxable(i) for _, i in pairs)

    def tax(pairs):
        return sum(calc.gst(i) for _, i in pairs)

    def gain(pairs):
        return sum(calc.profit(i) for _, i in pairs)

    slabs = sorted(calc.group(lines, lambda x: x[1]["gst_rate"]).items())
    days = sorted(calc.group(lines, lambda x: x[0]["bill_date"]).items(), reverse=True)
    modes = sorted(calc.group(lines, lambda x: x[0]["payment_mode"]).items(), key=lambda kv: -sales(kv[1]))
    products = sorted(calc.group(lines, lambda x: x[1]["name"]).items(), key=lambda kv: -sales(kv[1]))[:10]

    slab_rows = [f"<tr><td><b>{rate:g}%</b></td><td>₹{m(sales(p))}</td><td>₹{m(tax(p) / 2)}</td><td>₹{m(tax(p) / 2)}</td><td><b>₹{m(tax(p))}</b></td></tr>"
                 for rate, p in slabs]
    top_rows = [f"<tr><td>{esc(name)}</td><td>{m(sum(i['qty'] for _, i in p))}</td><td>₹{m(sales(p))}</td><td class=\"{sign(gain(p))}\">₹{m(gain(p))}</td></tr>"
                for name, p in products]
    day_rows = [f"<tr><td><b>{d}</b></td><td>{bills_in(p)}</td><td>₹{m(sales(p))}</td><td>₹{m(tax(p))}</td><td class=\"{sign(gain(p))}\">₹{m(gain(p))}</td></tr>"
                for d, p in days]
    mode_rows = [f"<tr><td><b>{mode}</b>{UDHAAR if mode == 'Credit' else ''}</td><td>{bills_in(p)}</td>"
                 f"<td>₹{m(sales(p))}</td><td>₹{m(tax(p))}</td><td><b>₹{m(sales(p) + tax(p))}</b></td></tr>" for mode, p in modes]

    return f"""
    <section class="intro"><p class="eyebrow">REPORTS</p><h1>Monthly report</h1><p class="sub">Sales, GST and profit for one month. Pick a month to see its numbers.</p></section>
    <div class="actions"><form class="month-form" id="month-form"><label>Month<input type="month" id="month" value="{month}"></label><button class="button secondary">Show report</button></form>
      <button class="button secondary" id="csv">Download CSV</button><button class="button" data-act="print">Print report</button></div>
    <section class="stats four">
      <div class="stat"><span>Bills</span><strong>{t['bills']}</strong><small>In {month}</small></div>
      <div class="stat"><span>Sales before GST</span><strong>₹ {m(t['sales'])}</strong><small>Taxable amount</small></div>
      <div class="stat"><span>GST collected</span><strong>₹ {m(t['gst'])}</strong><small>CGST + SGST</small></div>
      <div class="stat"><span>Gross profit</span><strong class="{sign(t['profit'])}">₹ {m(t['profit'])}</strong><small>Before rent and other costs</small></div></section>
    <div class="grid2">
      <section class="panel"><div class="panel-head"><div><h2>GST by rate</h2><p>Taxable value and tax for each GST slab.</p></div></div>
        {table(['GST rate', 'Taxable value', 'CGST', 'SGST', 'Total GST'], slab_rows, empty('No sales this month', 'GST details will appear after the first bill.'))}</section>
      <section class="panel"><div class="panel-head"><div><h2>Top products</h2><p>Best sellers by sales value this month.</p></div></div>
        {table(['Product', 'Qty', 'Sales', 'Profit'], top_rows, empty('Nothing sold yet', 'Top products will show after billing.'))}</section></div>
    <section class="panel"><div class="panel-head"><div><h2>Day by day</h2><p>Daily totals for {month}.</p></div></div>
      {table(['Date', 'Bills', 'Sales', 'GST', 'Profit'], day_rows, empty('No bills in ' + month, 'Choose another month or create a bill first.'))}</section>
    <section class="panel"><div class="panel-head"><div><h2>Payment modes</h2><p>Cash, UPI, card and credit totals for {month}.</p></div></div>
      {table(['Mode', 'Bills', 'Sales', 'GST', 'Total billed'], mode_rows, empty('No payments this month', 'Payment totals will appear after the first bill.'))}</section>"""


def show_month(event, node):
    dom.go("#/reports?month=" + dom.val("month"))


def download_csv(event, node):
    month = dom.val("month")
    rows = [["Date", "Bill no", "Customer", "GSTIN", "Product", "Qty", "Rate", "Discount", "GST %", "GST amount", "Line total", "Profit"]]
    for b, i in calc.month_lines(store.db["bills"], month):
        rows.append([b["bill_date"], b["bill_no"], b["customer"], b["gst_no"], i["name"], f"{i['qty']:g}", f"{i['rate']:.2f}",
                     f"{i['discount']:.2f}", f"{i['gst_rate']:g}", f"{calc.gst(i):.2f}", f"{calc.taxable(i) + calc.gst(i):.2f}",
                     f"{calc.profit(i):.2f}"])
    text = "\n".join(",".join('"' + str(c).replace('"', '""') + '"' for c in row) for row in rows)
    dom.download(f"gst-register-{month}.csv", "﻿" + text, "text/csv")


ACTIONS = {"submit:month-form": show_month, "click:csv": download_csv}
