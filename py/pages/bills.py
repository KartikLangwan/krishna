"""All bills: search by bill no / customer / GSTIN / product, or show only unpaid ones."""
from urllib.parse import quote

import calc
import dom
import store
from util import empty, esc, money as m, table


def search(event, node):
    query = dom.val("q").strip()
    dom.go("#/bills?q=" + quote(query) if query else "#/bills")


ACTIONS = {"submit:search": search}


def render(q, arg):
    query = q.get("q", [""])[0].strip().lower()
    only_due = q.get("due", [""])[0] == "1"
    rows = []
    for b in store.db["bills"][::-1]:
        text = [str(b["bill_no"]), b["customer"], b["gst_no"]] + [i["name"] for i in b["items"]]
        if query and not any(query in t.lower() for t in text):
            continue
        if only_due and calc.due(b) <= 0.009:
            continue
        rows.append(b)
    rows = rows[:100]

    def row(b):
        t, owed = calc.totals(b["items"]), calc.due(b)
        return f"""<tr><td><b>{b['bill_date']}</b><small>#{esc(b['bill_no'])}</small></td>
        <td>{esc(b['customer'])}{f"<small>{esc(b['gst_no'])}</small>" if b['gst_no'] else ''}</td><td>{len(b['items'])}</td>
        <td>{b['payment_mode']}{'<small class="bad">Udhaar</small>' if b['payment_mode'] == 'Credit' else ''}</td>
        <td>₹{m(t['taxable'])}</td><td>₹{m(t['gst'])}</td><td><b>₹{m(t['total'])}</b></td>
        <td>{f'<b class="bad">₹{m(owed)}</b>' if owed > 0.009 else '—'}</td>
        <td class="{'good' if t['profit'] >= 0 else 'bad'}">₹{m(t['profit'])}</td>
        <td><a class="link" href="#/bill/{b['id']}">View</a></td></tr>"""

    none = (empty("No matching bill", "Try another bill number, customer or product name.") if query or only_due
            else empty("No bills yet", "Create your first bill to see it here."))
    clear = '<a class="clear" href="#/bills">Clear</a>' if query or only_due else ""
    due_link = "" if only_due else '<a class="clear" href="#/bills?due=1">Due only</a>'
    return f"""
    <section class="intro"><p class="eyebrow">BILLS</p><h1>All bills</h1><p class="sub">Search by bill number, customer, GSTIN or product. Latest bills first.</p></section>
    <section class="panel"><div class="panel-head list-head"><div><h2>{len(rows)} bill(s)</h2><p>Open any bill to view or print it.</p></div>
      <form class="search" id="search"><input id="q" value="{esc(query)}" placeholder="Bill no, customer, product…">
        <button class="button secondary">Search</button>{clear}{due_link}</form></div>
      {table(['Date / bill', 'Customer', 'Items', 'Payment', 'Sales', 'GST', 'Total', 'Due', 'Profit', ''], [row(b) for b in rows], none)}
    </section>"""
