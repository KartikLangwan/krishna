"""New bill: pick products, GST + totals + payment are worked out live."""
import calc
import config
import dom
import store
from util import esc, money as m, num

# Kept between visits so a half-made bill is not lost.
state = {"cart": [], "mode": "Cash", "paid": None}  # paid None = "exactly the total"


def amounts():
    total = calc.totals(state["cart"])["total"]
    mode = state["mode"]
    if mode == "Credit":
        paid = 0.0
    elif mode == "Cash":
        paid = total if state["paid"] is None else state["paid"]
    else:  # UPI / Card
        paid = total
    return total, paid


def line_box(item, n, field, minimum):
    return (f'<td><input class="mini" type="number" min="{minimum}" step="0.01" value="{item[field]}" '
            f'data-act="edit-line" data-i="{n}" data-f="{field}"></td>')


def cart_html():
    cart = state["cart"]
    rows = ""
    for n, item in enumerate(cart):
        sub = max(0, calc.taxable(item))
        tax = sub * item["gst_rate"] / 100
        rows += f"""<tr><td><b>{esc(item['name'])}</b><small>{item['gst_rate']:g}% GST · {esc(item['unit'])}</small></td>
            {line_box(item, n, 'qty', 0.01)}{line_box(item, n, 'rate', 0)}{line_box(item, n, 'discount', 0)}
            <td>₹{m(sub)}</td><td>₹{m(tax)}</td><td><b>₹{m(sub + tax)}</b></td>
            <td><button type="button" class="delete" data-act="remove-line" data-i="{n}">×</button></td></tr>"""

    empty_note = "" if cart else '<div class="empty"><strong>Bill khali hai</strong><p>Upar se product choose karke "Add item" dabayein.</p></div>'
    return f"""
    <div class="table-scroll"><table class="cart"><thead><tr><th>Item</th><th>Qty</th><th>Rate</th><th>Discount</th><th>Subtotal</th><th>GST</th><th>Total</th><th></th></tr></thead>
      <tbody>{rows}</tbody></table></div>
    {empty_note}"""


def calc_html():
    cart = state["cart"]
    t = calc.totals(cart)
    slabs = {}
    for item in cart:
        s = slabs.setdefault(item["gst_rate"], [0, 0])
        s[0] += calc.taxable(item)
        s[1] += calc.gst(item)
    breakup = "".join(
        f"<tr><td><b>{r:g}%</b></td><td>₹{m(s[0])}</td><td>₹{m(s[1] / 2)}</td><td>₹{m(s[1] / 2)}</td></tr>"
        for r, s in sorted(slabs.items())) or '<tr><td colspan="4">Add items to see the GST breakup.</td></tr>'
    profit_class = "bad" if t["profit"] < 0 else "good"
    return f"""<h3>GST breakup <span class="pill">auto</span></h3>
      <table class="mini-table"><thead><tr><th>GST</th><th>Taxable</th><th>CGST</th><th>SGST</th></tr></thead><tbody>{breakup}</tbody></table>
      <div class="calc"><div><span>Subtotal</span><b>₹{m(t['taxable'])}</b></div><div><span>GST</span><b>₹{m(t['gst'])}</b></div>
        <div><span>Customer total</span><b>₹{m(t['total'])}</b></div>
        <div><span>Estimated profit</span><b class="{profit_class}">₹{m(t['profit'])}</b></div></div>"""


def pay_html():
    total, paid = amounts()
    mode = state["mode"]
    hints = {"Credit": "Credit bill: poora amount balance due me jayega.",
             "Cash": "Cash me customer se mile amount bharein. Change auto calculate hoga."}
    hint = hints.get(mode, mode + " par poora total received maana jayega.")
    options = "".join(f"<option {'selected' if x == mode else ''}>{x}</option>" for x in config.MODES)
    readonly = "" if mode == "Cash" else "readonly"
    return f"""<h3>Payment</h3>
      <label>Payment mode<select id="payment-mode">{options}</select></label>
      <label>Amount received ₹<input id="amount-paid" type="number" min="0" step="0.01" value="{paid:.2f}" {readonly}></label>
      <div class="pay-line"><span>Change to return</span><b id="change">₹{m(max(0, paid - total))}</b></div>
      <div class="pay-line"><span>Balance due</span><b id="due">₹{m(max(0, total - paid))}</b></div>
      <p class="hint">{hint}</p>
      <button class="button big full">Save bill</button>"""


def refresh():
    dom.set_html("cart-area", cart_html())
    dom.set_html("calc-area", calc_html())
    dom.set_html("pay-area", pay_html())


def render(q, arg):
    bills = store.db["bills"]
    next_no = max([int(b["bill_no"]) for b in bills if str(b["bill_no"]).isdigit()] + [0]) + 1
    products = sorted(store.db["products"], key=lambda p: p["name"].lower())
    options = "".join(
        f'<option value="{p["id"]}">{esc(p["name"])} — ₹{m(p["sell_price"])}/{esc(p["unit"])} · {p["gst_rate"]:g}% GST</option>'
        for p in products)
    return f"""
    <section class="intro"><p class="eyebrow">BILLING</p><h1>Create a bill</h1><p class="sub">Choose a product, set quantity and add it. GST, payment and totals calculate automatically.</p></section>
    <form id="bill-form" class="panel">
      <div class="form-grid">
        <label>Bill date<input type="date" id="bill-date" value="{dom.today()}" required></label>
        <label>Bill number<input id="bill-no" value="{next_no}" required></label>
        <label>Customer<input id="customer" placeholder="Walk-in"></label>
        <label>Customer GSTIN <span class="optional">optional</span><input id="gst-no" placeholder="27ABCDE1234F1Z5" maxlength="15"></label>
        <label class="wide">Notes <span class="optional">optional</span><input id="notes" placeholder="Short note"></label>
      </div>
      <div class="panel-sub"><h2>Add items</h2><div class="add-row">
        <label class="grow">Product<select id="product"><option value="">Select a product…</option>{options}</select></label>
        <label>Quantity<input id="qty" type="number" min="0.01" step="0.01" value="1"></label>
        <label>Rate / unit ₹<input id="rate" type="number" min="0" step="0.01" value="0"></label>
        <label>Discount ₹<input id="discount" type="number" min="0" step="0.01" value="0"></label>
        <button type="button" class="button" id="add-item">Add item</button></div>
        <p class="hint">Rate ko bill ke time badal sakte hain. Product ka GST rate aur cost price Inventory se aata hai.</p></div>
      <div id="cart-area">{cart_html()}</div>
      <div class="checkout-grid">
        <div class="pay-card" id="calc-area">{calc_html()}</div>
        <div class="pay-card" id="pay-area">{pay_html()}</div>
      </div>
    </form>"""


# ---- actions ----
def find_product(value):
    return next((p for p in store.db["products"] if str(p["id"]) == str(value)), None)


def pick_product(event, node):
    product = find_product(dom.val("product"))
    if product:
        dom.set_val("rate", product["sell_price"])


def add_item(event, node):
    product = find_product(dom.val("product"))
    qty, rate, discount = num(dom.val("qty")), num(dom.val("rate")), num(dom.val("discount"))
    if not product:
        return dom.alert("Pehle product select karein.")
    if qty <= 0:
        return dom.alert("Quantity 0 se zyada honi chahiye.")
    if discount > qty * rate:
        return dom.alert("Discount line total se zyada nahi ho sakta.")
    state["cart"].append({
        "product_id": product["id"], "name": product["name"], "unit": product["unit"], "hsn": product["hsn"],
        "qty": qty, "rate": rate, "discount": discount,
        "gst_rate": product["gst_rate"], "cost_price": product["cost_price"]})
    dom.set_val("qty", 1)
    dom.set_val("discount", 0)
    dom.set_val("product", "")
    refresh()


def edit_line(event, node):
    state["cart"][int(node.getAttribute("data-i"))][node.getAttribute("data-f")] = num(node.value)
    refresh()


def remove_line(event, node):
    del state["cart"][int(node.getAttribute("data-i"))]
    refresh()


def change_mode(event, node):
    state["mode"], state["paid"] = node.value, None
    dom.set_html("pay-area", pay_html())


def paid_typed(event, node):
    state["paid"] = num(node.value)
    total, paid = amounts()
    dom.set_text("change", "₹" + m(max(0, paid - total)))
    dom.set_text("due", "₹" + m(max(0, total - paid)))


def save_bill(event, node):
    db, cart = store.db, state["cart"]
    bill_no, bill_date = dom.val("bill-no").strip(), dom.val("bill-date")
    gst_no = dom.val("gst-no").strip().upper()
    if not cart:
        return dom.alert("Bill me kam se kam ek item add karein.")
    problem = None
    if not bill_no or not bill_date:
        problem = "Bill number aur date zaroori hai."
    elif gst_no and not config.GSTIN_RE.match(gst_no):
        problem = "Customer GSTIN galat hai. 15 character ka format chahiye, jaise 27ABCDE1234F1Z5."
    elif any(b["bill_no"] == bill_no for b in db["bills"]):
        problem = f"Bill number {bill_no} pehle se hai. Naya number use karein."
    elif any(i["qty"] <= 0 or i["rate"] < 0 or i["discount"] < 0 or i["discount"] > i["qty"] * i["rate"] for i in cart):
        problem = "Item details galat hain. Quantity 0 se zyada aur discount line total se kam hona chahiye."
    if problem:
        return dom.flash(problem, "error")

    total, paid = amounts()
    minus = []
    for item in cart:
        product = find_product(item["product_id"])
        if product:
            product["stock"] -= item["qty"]
            if product["stock"] < 0:
                minus.append(product["name"])
    bill = {"id": store.new_id(), "bill_no": bill_no, "bill_date": bill_date,
            "customer": dom.val("customer").strip() or "Walk-in", "gst_no": gst_no, "notes": dom.val("notes").strip(),
            "payment_mode": state["mode"], "amount_paid": paid, "change_due": max(0, paid - total),
            "items": [dict(i) for i in cart]}
    db["bills"].append(bill)
    state.update(cart=[], mode="Cash", paid=None)
    store.save()
    message = f"Bill #{bill_no} save ho gaya."
    if minus:
        dom.flash(message + " Stock minus ho gaya: " + ", ".join(minus) + ".", "error")
    else:
        dom.flash(message)
    dom.go(f"#/bill/{bill['id']}")


ACTIONS = {
    "change:product": pick_product,
    "click:add-item": add_item,
    "change:edit-line": edit_line,
    "click:remove-line": remove_line,
    "change:payment-mode": change_mode,
    "input:amount-paid": paid_typed,
    "submit:bill-form": save_bill,
}
