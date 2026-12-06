"""One bill as a printable TAX INVOICE. Also: receive udhaar payment, delete bill."""
import calc
import dom
import store
from util import empty, esc, money as m, num


def find_bill(bill_id):
    return next((b for b in store.db["bills"] if str(b["id"]) == str(bill_id)), None)


def render(q, arg):
    bill = find_bill(arg)
    if not bill:
        return empty("Bill nahi mila", '<a class="link" href="#/bills">Bills par wapas jayein</a>')
    s = store.db["settings"]
    t = calc.totals(bill["items"])
    owed = t["total"] - bill["amount_paid"]

    lines = "".join(
        f"""<tr><td>{n}</td><td><b>{esc(i['name'])}</b><small>{esc(i['unit'])}</small></td><td>{esc(i.get('hsn') or '-')}</td>
        <td>{m(i['qty'])}</td><td>₹{m(i['rate'])}</td><td>₹{m(i['discount'])}</td><td>₹{m(calc.taxable(i))}</td>
        <td>{i['gst_rate']:g}%<small>₹{m(calc.gst(i))}</small></td><td><b>₹{m(calc.taxable(i) + calc.gst(i))}</b></td></tr>"""
        for n, i in enumerate(bill["items"], start=1))
    extra = (f"<p>{esc(s['address'])}</p>" if s["address"] else "") + \
            (f"<p>Phone: {esc(s['phone'])}</p>" if s["phone"] else "") + \
            (f"<p>GSTIN: {esc(s['gstin'])}</p>" if s["gstin"] else "")
    gst_line = f"<small>GSTIN: {esc(bill['gst_no'])}</small>" if bill["gst_no"] else ""
    note = f"<p><b>Note:</b> {esc(bill['notes'])}</p>" if bill["notes"] else ""
    change = f"<div><span>Change returned</span><b>₹{m(bill['change_due'])}</b></div>" if bill["change_due"] > 0 else ""
    balance = f'<div><span>Balance due</span><b class="bad">₹{m(owed)}</b></div>' if owed > 0.009 else ""
    pay_form = (f"""<form id="pay" class="actions no-print" style="margin-top:12px">
        <input type="number" id="pay-amt" min="0.01" max="{owed:.2f}" step="0.01" value="{owed:.2f}" required>
        <button class="button">Receive payment</button></form>""" if owed > 0.009 else "")
    store_name = esc(s["store_name"] or "My Store")

    return f"""
    <div class="actions no-print"><a class="button secondary" href="#/billing">+ New bill</a><a class="button secondary" href="#/">Dashboard</a>
      <button class="button" data-act="print">Print bill</button><button class="button danger" id="delete-bill" data-id="{bill['id']}">Delete bill</button></div>
    <section class="invoice">
      <div class="invoice-head"><div><h1>{store_name}</h1>{extra}</div>
        <div class="invoice-title"><span>TAX INVOICE</span><b>#{esc(bill['bill_no'])}</b><small>{bill['bill_date']}</small></div></div>
      <div class="invoice-meta"><div><span>Billed to</span><b>{esc(bill['customer'])}</b>{gst_line}</div>
        <div><span>Bill date</span><b>{bill['bill_date']}</b></div><div><span>Items</span><b>{len(bill['items'])}</b></div></div>
      <div class="table-scroll"><table class="invoice-table"><thead><tr><th>#</th><th>Item</th><th>HSN</th><th>Qty</th><th>Rate</th><th>Disc.</th><th>Taxable</th><th>GST</th><th>Amount</th></tr></thead>
        <tbody>{lines}</tbody></table></div>
      <div class="invoice-foot"><div class="invoice-note">{note}<p>{esc(s['invoice_note'])}</p><small>This is a computer-generated bill.</small></div>
        <div class="invoice-totals"><div><span>Taxable amount</span><b>₹{m(t['taxable'])}</b></div>
          <div><span>CGST</span><b>₹{m(t['gst'] / 2)}</b></div><div><span>SGST</span><b>₹{m(t['gst'] / 2)}</b></div>
          <div class="grand"><span>Total payable</span><b>₹{m(t['total'])}</b></div></div></div>
      <div class="invoice-payment"><div><span>Payment mode</span><b>{bill['payment_mode']}</b></div>
        <div><span>Amount paid</span><b>₹{m(bill['amount_paid'])}</b></div>{change}{balance}</div>
      {pay_form}
      <div class="signature"><span>For {store_name}</span><span>Authorised signatory</span></div>
    </section>"""


def receive_payment(event, node):
    bill = find_bill(dom.current_hash().split("/")[-1])
    amount = min(num(dom.val("pay-amt")), calc.due(bill))
    if amount <= 0:
        return dom.flash("Valid amount daalein.", "error")
    bill["amount_paid"] += amount
    store.save()
    dom.flash(f"₹{m(amount)} payment mil gayi.")
    dom.refresh_page()


def delete_bill(event, node):
    bill = find_bill(node.getAttribute("data-id"))
    if not dom.confirm("Yeh bill delete karein? Stock wapas add ho jayega."):
        return
    for item in bill["items"]:
        product = next((p for p in store.db["products"] if p["id"] == item["product_id"]), None)
        if product:
            product["stock"] += item["qty"]
    store.db["bills"].remove(bill)
    store.save()
    dom.flash(f"Bill #{bill['bill_no']} delete ho gaya aur stock wapas add hua.")
    dom.go("#/")


ACTIONS = {"submit:pay": receive_payment, "click:delete-bill": delete_bill}
