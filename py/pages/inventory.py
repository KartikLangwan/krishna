"""Products and stock: add/edit/delete products, stock-in (purchases)."""
import config
import dom
import store
from util import empty, esc, money as m, num, table


def render(q, arg):
    db = store.db
    products = sorted(db["products"], key=lambda p: p["name"].lower())
    purchases = db["purchases"][::-1][:15]
    names = {p["id"]: p for p in products}

    product_rows = [
        f"""<tr><td><b>{esc(p['name'])}</b><small>{esc(p['unit'])}{' · HSN ' + esc(p['hsn']) if p['hsn'] else ''}</small></td>
        <td>₹{m(p['cost_price'])}</td><td>₹{m(p['sell_price'])}</td><td>{p['gst_rate']:g}%</td>
        <td class="{'bad' if p['stock'] <= p['low_stock'] else ''}">{m(p['stock'])} {esc(p['unit'])}</td><td>{m(p['low_stock'])}</td>
        <td class="row-actions"><button type="button" class="link" data-act="edit-product" data-id="{p['id']}">Edit</button>
        <button type="button" class="delete" data-act="delete-product" data-id="{p['id']}">×</button></td></tr>""" for p in products]
    purchase_rows = []
    for x in purchases:
        p = names.get(x["product_id"])
        purchase_rows.append(
            f"""<tr><td>{x['purchase_date']}</td><td>{esc(p['name']) if p else 'Deleted product'}</td>
            <td>{m(x['qty'])} {esc(p['unit']) if p else ''}</td><td>₹{m(x['cost_price'])}</td><td>{esc(x['supplier'] or '—')}</td></tr>""")
    rate_options = "".join(f'<option value="{r}">{r}%</option>' for r in config.GST_RATES)
    stock_options = "".join(f'<option value="{p["id"]}">{esc(p["name"])} ({m(p["stock"])} {esc(p["unit"])} left)</option>' for p in products)
    stock_value = sum(p["stock"] * p["cost_price"] for p in products)

    return f"""
    <section class="intro"><p class="eyebrow">INVENTORY</p><h1>Products and stock</h1><p class="sub">Add products, set prices and GST, and record stock coming into the store.</p></section>
    <section class="stats three">
      <div class="stat"><span>Products</span><strong>{len(products)}</strong><small>Total product list</small></div>
      <div class="stat"><span>Stock value (at cost)</span><strong>₹ {m(stock_value)}</strong><small>Current stock × cost price</small></div>
      <div class="stat"><span>Low / out of stock</span><strong>{sum(1 for p in products if p['stock'] <= 0)}</strong><small>Stock 0 or below</small></div></section>
    <div class="grid2">
      <section class="panel"><div class="panel-head"><div><h2 id="form-title">Add a product</h2><p>Save a new item, or edit an existing one from the list below.</p></div></div>
        <form class="form-grid compact" id="product-form"><input type="hidden" id="p-id">
          <label class="wide">Product name<input id="p-name" placeholder="e.g. Sugar" required></label>
          <label>Unit<input id="p-unit" value="kg" placeholder="kg / pc / litre"></label>
          <label>HSN code<input id="p-hsn" placeholder="e.g. 1006"><small class="hint" id="hsn-hint">Naam ya HSN likhte hi GST rate suggest hoga (Indian rules).</small></label>
          <label>Cost price ₹<input id="p-cost" type="number" min="0" step="0.01" value="0"></label>
          <label>Selling price ₹<input id="p-sell" type="number" min="0" step="0.01" value="0"></label>
          <label>GST rate<select id="p-rate">{rate_options}</select></label>
          <label>Stock now<input id="p-stock" type="number" step="0.01" value="0"></label>
          <label>Low stock alert<input id="p-low" type="number" min="0" step="0.01" value="5"></label>
          <div class="wide form-action"><button class="button">Save product</button><button type="button" class="button secondary" id="p-reset">New product</button></div></form></section>
      <section class="panel"><div class="panel-head"><div><h2>Stock in</h2><p>Purchases add stock and update the cost price.</p></div></div>
        <form class="form-grid compact" id="buy-form">
          <label class="wide">Product<select id="b-product" required><option value="">Select product…</option>{stock_options}</select></label>
          <label>Quantity<input id="b-qty" type="number" min="0.01" step="0.01" value="1" required></label>
          <label>Cost / unit ₹<input id="b-cost" type="number" min="0" step="0.01" value="0" required></label>
          <label>Supplier<input id="b-supplier" placeholder="optional"></label>
          <label>Date<input id="b-date" type="date" value="{dom.today()}" required></label>
          <div class="wide form-action"><button class="button">Add stock</button></div></form></section></div>
    <section class="panel"><div class="panel-head"><div><h2>Product list</h2><p>Edit a product to change its price, GST rate or stock.</p></div></div>
      {table(['Product', 'Cost', 'Sell', 'GST', 'Stock', 'Low at', ''], product_rows, '')}</section>
    <section class="panel"><div class="panel-head"><div><h2>Recent purchases</h2><p>Last 15 stock entries.</p></div></div>
      {table(['Date', 'Product', 'Qty', 'Cost / unit', 'Supplier'], purchase_rows, empty('No purchases yet', 'Use the Stock in form to add your first stock.'))}</section>"""


def find(product_id):
    return next((p for p in store.db["products"] if str(p["id"]) == str(product_id)), None)


def suggest_gst(event, node):
    """While typing a name / HSN, pick the matching GST rate."""
    name, hsn = dom.val("p-name").lower(), dom.val("p-hsn").strip()
    rule = (next((r for r in config.GST_RULES if any(n in name for n in r["names"])), None)
            or next((r for r in config.GST_RULES if r["hsn"] and hsn.startswith(r["hsn"]) and hsn), None))
    if rule:
        dom.set_val("p-rate", rule["rate"])
        dom.set_text("hsn-hint", f"{rule['note']} · {rule['rate']}% GST auto-set.")
    else:
        dom.set_text("hsn-hint", "Koi rule nahi mila. Rate khud check karein (22 Sep 2025 slabs).")


def save_product(event, node):
    db = store.db
    product_id, name = dom.val("p-id"), dom.val("p-name").strip()
    data = {"name": name, "unit": dom.val("p-unit").strip() or "pc", "hsn": dom.val("p-hsn").strip(),
            "cost_price": num(dom.val("p-cost")), "sell_price": num(dom.val("p-sell")),
            "gst_rate": num(dom.val("p-rate")), "stock": num(dom.val("p-stock")), "low_stock": num(dom.val("p-low"))}
    if not name or min(data["cost_price"], data["sell_price"], data["low_stock"]) < 0 or data["gst_rate"] not in config.GST_RATES:
        return dom.flash("Product details check karein. Negative price nahi, aur GST sirf 0/5/18/40% ho sakta hai.", "error")
    data["gst_rate"] = int(data["gst_rate"])
    if any(p["name"].lower() == name.lower() and str(p["id"]) != product_id for p in db["products"]):
        return dom.flash("Is naam ka product pehle se hai. Edit karke update karein.", "error")
    if product_id:
        find(product_id).update(data)
    else:
        db["products"].append({"id": store.new_id(), **data})
    store.save()
    dom.flash(f"{name} {'update ho gaya.' if product_id else 'product list me add ho gaya.'}")
    dom.refresh_page()


def edit_product(event, node):
    p = find(node.getAttribute("data-id"))
    for field, key in [("p-id", "id"), ("p-name", "name"), ("p-unit", "unit"), ("p-hsn", "hsn"), ("p-cost", "cost_price"),
                       ("p-sell", "sell_price"), ("p-rate", "gst_rate"), ("p-stock", "stock"), ("p-low", "low_stock")]:
        dom.set_val(field, p[key])
    dom.set_text("form-title", "Edit product")
    dom.scroll_top()


def delete_product(event, node):
    db, pid = store.db, node.getAttribute("data-id")
    used = any(str(i["product_id"]) == pid for b in db["bills"] for i in b["items"]) or \
        any(str(x["product_id"]) == pid for x in db["purchases"])
    if used:
        return dom.flash("Yeh product bills/purchases me use hua hai, isliye delete nahi kar sakte.", "error")
    if not dom.confirm("Product delete karein?"):
        return
    db["products"] = [p for p in db["products"] if str(p["id"]) != pid]
    store.save()
    dom.flash("Product delete ho gaya.")
    dom.refresh_page()


def pick_purchase_product(event, node):
    p = find(dom.val("b-product"))
    if p:
        dom.set_val("b-cost", p["cost_price"])


def save_purchase(event, node):
    p, qty, cost = find(dom.val("b-product")), num(dom.val("b-qty")), num(dom.val("b-cost"))
    if not p or qty <= 0 or cost < 0:
        return dom.flash("Purchase details check karein: product, date, quantity aur cost zaroori hai.", "error")
    store.db["purchases"].append({"id": store.new_id(), "purchase_date": dom.val("b-date"), "product_id": p["id"],
                                  "qty": qty, "cost_price": cost, "supplier": dom.val("b-supplier").strip()})
    p["stock"] += qty
    p["cost_price"] = cost
    store.save()
    dom.flash(f"{qty:g} {p['unit']} {p['name']} stock me add ho gaya.")
    dom.refresh_page()


ACTIONS = {
    "input:p-name": suggest_gst, "input:p-hsn": suggest_gst,
    "submit:product-form": save_product, "click:p-reset": lambda e, n: dom.refresh_page(),
    "click:edit-product": edit_product, "click:delete-product": delete_product,
    "change:b-product": pick_purchase_product, "submit:buy-form": save_purchase,
}
