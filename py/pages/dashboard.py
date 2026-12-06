"""Dashboard: today / this month numbers, recent bills, low stock, pending udhaar."""
import calc
import dom
import store
from util import empty, esc, money as m, table

ACTIONS = {}


def render(q, arg):
    db = store.db
    today = dom.today()
    day = calc.summary(calc.month_lines(db["bills"], today))
    month = calc.summary(calc.month_lines(db["bills"], today[:7]))
    recent = db["bills"][::-1][:8]
    low = sorted((p for p in db["products"] if p["stock"] <= p["low_stock"]), key=lambda p: p["stock"])[:6]
    owing = [b for b in db["bills"] if calc.due(b) > 0.009]

    recent_rows = [
        f"""<tr><td><b>{b['bill_date']}</b><small>#{esc(b['bill_no'])}</small></td>
        <td>{esc(b['customer'])}{f"<small>{esc(b['gst_no'])}</small>" if b['gst_no'] else ''}</td>
        <td>{len(b['items'])}</td><td>₹ {m(calc.totals(b['items'])['total'])}</td>
        <td><a class="link" href="#/bill/{b['id']}">View</a></td></tr>""" for b in recent]
    low_items = "".join(
        f"""<li><div><b>{esc(p['name'])}</b><small>{esc(p['unit'])} · limit {m(p['low_stock'])}</small></div>
        <span class="pill {'bad' if p['stock'] <= 0 else ''}">{m(p['stock'])} left</span></li>""" for p in low)
    udhaar = (f"""<div class="notice error">Pending udhaar: ₹{m(sum(calc.due(b) for b in owing))} across {len(owing)} bill(s).
        <a class="link" href="#/bills?due=1">View due bills →</a></div>""" if owing else "")

    return f"""
    <section class="intro"><p class="eyebrow">STORE OVERVIEW</p><h1>Your daily numbers, made simple.</h1>
      <p class="sub">Today is {today}. Bills, GST and profit update as soon as you save a sale.</p></section>
    <section class="stats four">
      <div class="stat"><span>Today's sales</span><strong>₹ {m(day['sales'])}</strong><small>{day['bills']} bill(s) · GST ₹ {m(day['gst'])}</small></div>
      <div class="stat"><span>Today's gross profit</span><strong class="{'good' if day['profit'] >= 0 else 'bad'}">₹ {m(day['profit'])}</strong><small>Sales minus cost price</small></div>
      <div class="stat"><span>This month's sales</span><strong>₹ {m(month['sales'])}</strong><small>{month['bills']} bill(s) this month</small></div>
      <div class="stat"><span>GST this month</span><strong>₹ {m(month['gst'])}</strong><small>Collected on all bills</small></div>
    </section>
    <div class="actions"><a class="button" href="#/billing">+ Create a new bill</a><a class="button secondary" href="#/inventory">Add stock</a></div>
    {udhaar}
    <div class="grid2">
      <section class="panel"><div class="panel-head"><div><h2>Recent bills</h2><p>Last 8 bills. Open any bill to print it.</p></div><a class="link" href="#/bills">All bills →</a></div>
        {table(['Date / bill', 'Customer', 'Items', 'Total', ''], recent_rows, empty('No bills yet', 'Create your first bill and it will appear here.'))}
      </section>
      <section class="panel"><div class="panel-head"><div><h2>Low stock</h2><p>Items at or below their low-stock limit.</p></div><a class="link" href="#/inventory">Inventory →</a></div>
        {f'<ul class="stock-list">{low_items}</ul><p class="hint">Stock add karne ke liye Inventory me "Stock in" form use karein.</p>' if low else empty('Stock looks fine', 'No product is below its low-stock limit.')}
      </section>
    </div>"""
