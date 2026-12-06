from contextlib import contextmanager
from datetime import date, datetime
import csv
import io
import json
import re
import sqlite3
from pathlib import Path

from flask import (Flask, Response, abort, flash, redirect, render_template,
                   request, send_file, url_for)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "register.db"
app = Flask(__name__)
app.secret_key = "local-register-key"

# Indian GST slabs effective 22 Sep 2025 (Notification 9 & 10/2025-CT-Rate).
# Old bills may still carry 12/28% - those values are kept in bill_items, not offered here.
GST_RATES = [0, 5, 18, 40]
PAYMENT_MODES = ["Cash", "UPI", "Card", "Credit"]
# 15-char GSTIN: 2 digit state, 10 char PAN, entity no., Z, check char.
GSTIN_RE = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
# Outstanding amount per bill (total with GST minus paid), only bills still owing.
DUE_SQL = """SELECT b.id, ROUND(SUM((i.qty*i.rate - i.discount) * (1 + i.gst_rate/100)) - b.amount_paid, 2) AS due
             FROM bills b JOIN bill_items i ON i.bill_id = b.id GROUP BY b.id"""

# Name/HSN based rate hints for the Inventory form. Loose staples are 0%,
# pre-packaged and labelled versions of the same item are 5%.
GST_RULES = [
    {"names": ["wheat", "atta", "maida", "sooji", "rava", "besan"], "hsn": "1101", "rate": 0, "note": "Loose 0%, packed 5%"},
    {"names": ["rice", "basmati"], "hsn": "1006", "rate": 0, "note": "Loose 0%, packed 5%"},
    {"names": ["dal", "pulses", "chana", "moong", "masoor", "urad", "rajma"], "hsn": "0713", "rate": 0, "note": "Loose 0%, packed 5%"},
    {"names": ["millet", "bajra", "jowar", "ragi"], "hsn": "1008", "rate": 0, "note": "Loose 0%, packed 5%"},
    {"names": ["poha", "murmura"], "hsn": "1904", "rate": 0, "note": "Loose 0%, packed 5%"},
    {"names": ["jaggery", "gur", "honey"], "hsn": "1701", "rate": 0, "note": "Loose 0%, packed 5%"},
    {"names": ["milk", "paneer", "curd", "bread", "papad", "salt"], "hsn": "2501", "rate": 0, "note": "0%"},
    {"names": ["sugar"], "hsn": "1701", "rate": 5, "note": "Sugar 5%"},
    {"names": ["oil", "ghee", "butter"], "hsn": "1507", "rate": 5, "note": "5%"},
    {"names": ["tea"], "hsn": "0902", "rate": 5, "note": "Tea 5%"},
    {"names": ["coffee"], "hsn": "0901", "rate": 5, "note": "Coffee 5%"},
    {"names": ["spice", "haldi", "turmeric", "chilli", "masala", "jeera"], "hsn": "0910", "rate": 5, "note": "Spices 5%"},
    {"names": ["dry fruit", "almond", "cashew", "pista", "kishmish"], "hsn": "0802", "rate": 5, "note": "Dry fruits 5%"},
    {"names": ["oats"], "hsn": "1104", "rate": 5, "note": "Oats 5%"},
    {"names": ["biscuit", "namkeen", "chocolate", "water", "soap", "shampoo", "toothpaste"], "hsn": "1905", "rate": 5, "note": "5%"},
    {"names": ["detergent"], "hsn": "3402", "rate": 18, "note": "Detergent 18%"},
    {"names": ["cold drink", "aerated", "energy drink"], "hsn": "2202", "rate": 40, "note": "Aerated drinks 40%"},
]

# Sample products. Prices are only starting values - change them in Inventory.
DEFAULT_PRODUCTS = [
    ("Wheat (Gehun)", "kg", 32, 40, 0, "1001"),
    ("Wheat flour (Atta)", "kg", 34, 45, 0, "1101"),
    ("Rice (Chawal)", "kg", 45, 60, 0, "1006"),
    ("Basmati rice", "kg", 90, 120, 0, "1006"),
    ("Toor dal", "kg", 120, 150, 0, "0713"),
    ("Moong dal", "kg", 110, 140, 0, "0713"),
    ("Masoor dal", "kg", 90, 115, 0, "0713"),
    ("Chana dal", "kg", 80, 100, 0, "0713"),
    ("Urad dal", "kg", 110, 140, 0, "0713"),
    ("Besan", "kg", 70, 90, 0, "1106"),
    ("Maida", "kg", 40, 50, 0, "1101"),
    ("Sooji / Rava", "kg", 40, 50, 0, "1103"),
    ("Sugar", "kg", 40, 48, 5, "1701"),
    ("Jaggery (Gur)", "kg", 45, 60, 0, "1701"),
    ("Poha", "kg", 45, 60, 0, "1904"),
    ("Millet (Bajra)", "kg", 35, 45, 0, "1008"),
    ("Millet (Jowar)", "kg", 40, 50, 0, "1008"),
    ("Ragi", "kg", 50, 65, 0, "1008"),
    ("Oats", "kg", 90, 120, 5, "1104"),
    ("Salt", "kg", 15, 20, 0, "2501"),
    ("Cooking oil", "litre", 120, 150, 5, "1507"),
    ("Tea", "kg", 300, 380, 5, "0902"),
    ("Coffee", "kg", 500, 650, 5, "0901"),
    ("Spices", "kg", 250, 350, 5, "0910"),
    ("Dry fruits", "kg", 700, 900, 5, "0802"),
    ("Other product", "pc", 0, 0, 0, ""),
]

DEFAULT_SETTINGS = {
    "store_name": "My Store",
    "address": "",
    "phone": "",
    "gstin": "",
    "invoice_note": "Thank you for shopping with us!",
}


@contextmanager
def database():
    """Open the SQLite file, commit on success, close every time."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def setup_db():
    """Create tables and fill sample products on the first run."""
    with database() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            unit TEXT NOT NULL DEFAULT 'pc',
            cost_price REAL NOT NULL DEFAULT 0,
            sell_price REAL NOT NULL DEFAULT 0,
            gst_rate REAL NOT NULL DEFAULT 0,
            stock REAL NOT NULL DEFAULT 0,
            low_stock REAL NOT NULL DEFAULT 5,
            hsn TEXT NOT NULL DEFAULT ''
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS bills(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_no TEXT NOT NULL,
            bill_date TEXT NOT NULL,
            customer TEXT NOT NULL DEFAULT 'Walk-in',
            gst_no TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            payment_mode TEXT NOT NULL DEFAULT 'Cash',
            amount_paid REAL NOT NULL DEFAULT 0,
            change_due REAL NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT ''
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS bill_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_id INTEGER NOT NULL,
            product_id INTEGER,
            name TEXT NOT NULL,
            unit TEXT NOT NULL DEFAULT 'pc',
            qty REAL NOT NULL,
            rate REAL NOT NULL,
            cost_price REAL NOT NULL DEFAULT 0,
            gst_rate REAL NOT NULL DEFAULT 0,
            discount REAL NOT NULL DEFAULT 0
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS purchases(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_date TEXT NOT NULL,
            product_id INTEGER NOT NULL,
            qty REAL NOT NULL,
            cost_price REAL NOT NULL,
            supplier TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT ''
        )""")
        conn.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL DEFAULT '')")

        # Older databases only had name/cost/sell/gst on products.
        columns = {row[1] for row in conn.execute("PRAGMA table_info(products)")}
        extra = {
            "unit": "TEXT NOT NULL DEFAULT 'pc'",
            "stock": "REAL NOT NULL DEFAULT 0",
            "low_stock": "REAL NOT NULL DEFAULT 5",
            "hsn": "TEXT NOT NULL DEFAULT ''",
        }
        for column, definition in extra.items():
            if column not in columns:
                conn.execute(f"ALTER TABLE products ADD COLUMN {column} {definition}")

        bill_columns = {row[1] for row in conn.execute("PRAGMA table_info(bills)")}
        for column, definition in {
            "payment_mode": "TEXT NOT NULL DEFAULT 'Cash'",
            "amount_paid": "REAL NOT NULL DEFAULT 0",
            "change_due": "REAL NOT NULL DEFAULT 0",
        }.items():
            if column not in bill_columns:
                conn.execute(f"ALTER TABLE bills ADD COLUMN {column} {definition}")

        for name, unit, cost, sell, rate, hsn in DEFAULT_PRODUCTS:
            conn.execute(
                "INSERT OR IGNORE INTO products(name,unit,cost_price,sell_price,gst_rate,hsn) VALUES(?,?,?,?,?,?)",
                (name, unit, cost, sell, rate, hsn))
            # Fill sample prices only when the old row was left at zero.
            conn.execute(
                "UPDATE products SET unit=?, cost_price=?, sell_price=?, gst_rate=?, hsn=? "
                "WHERE name=? AND cost_price=0 AND sell_price=0",
                (unit, cost, sell, rate, hsn, name))

        for key, value in DEFAULT_SETTINGS.items():
            conn.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (key, value))

        migrate_old_records(conn)

        # Purane bills me payment details nahi thi. Unhe ek baar fully paid maan lo.
        if not conn.execute("SELECT 1 FROM settings WHERE key='payment_backfill'").fetchone():
            conn.execute("""UPDATE bills SET amount_paid = COALESCE((
                SELECT SUM((i.qty*i.rate - i.discount) * (1 + i.gst_rate/100))
                FROM bill_items i WHERE i.bill_id = bills.id), 0)
                WHERE amount_paid = 0 AND payment_mode != 'Credit'""")
            conn.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('payment_backfill','1')")

        # Purane sample products ke rates 22 Sep 2025 wale rules se update karein.
        # Sirf wahi badlein jinka rate abhi bhi purana default hai - user ki edit safe.
        if not conn.execute("SELECT 1 FROM settings WHERE key='gst_rules_2025'").fetchone():
            for name, old_rate, new_rate in [("Rice (Chawal)", 5, 0),
                                             ("Basmati rice", 5, 0),
                                             ("Dry fruits", 12, 5)]:
                conn.execute("UPDATE products SET gst_rate=? WHERE name=? AND gst_rate=?",
                             (new_rate, name, old_rate))
            conn.execute("UPDATE products SET hsn='1904' WHERE name='Poha' AND hsn='1104'")
            conn.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('gst_rules_2025','1')")


def migrate_old_records(conn):
    """Copy rows from the old single-table register into bills + bill_items."""
    done = conn.execute("SELECT value FROM settings WHERE key='migrated_records'").fetchone()
    if done:
        return
    old_table = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='records'").fetchone()
    if old_table:
        groups = {}
        for row in conn.execute("SELECT * FROM records ORDER BY id"):
            key = (row["bill_date"], row["bill_no"], row["customer"], row["gst_no"] or "")
            groups.setdefault(key, []).append(row)
        for (bill_date, bill_no, customer, gst_no), lines in groups.items():
            cursor = conn.execute(
                "INSERT INTO bills(bill_no,bill_date,customer,gst_no,notes,created_at) VALUES(?,?,?,?,?,?)",
                (bill_no, bill_date, customer, gst_no, lines[0]["notes"] or "",
                 datetime.now().isoformat(timespec="seconds")))
            for line in lines:
                product = conn.execute(
                    "SELECT id FROM products WHERE name=?", (line["item"],)).fetchone()
                conn.execute(
                    "INSERT INTO bill_items(bill_id,product_id,name,unit,qty,rate,cost_price,gst_rate,discount) "
                    "VALUES(?,?,?,?,?,?,?,?,?)",
                    (cursor.lastrowid, product["id"] if product else None, line["item"], "pc",
                     line["quantity"], line["amount"], line["cost_price"], line["gst_rate"],
                     line["discount"]))
    conn.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('migrated_records','1')")


def get_settings(conn):
    data = dict(DEFAULT_SETTINGS)
    for row in conn.execute("SELECT key, value FROM settings"):
        data[row["key"]] = row["value"]
    return data


def line_subtotal(item):
    return item["qty"] * item["rate"] - item["discount"]


def bill_totals(items):
    subtotal = sum(line_subtotal(item) for item in items)
    gst = sum(line_subtotal(item) * item["gst_rate"] / 100 for item in items)
    cost = sum(item["cost_price"] * item["qty"] for item in items)
    return {"subtotal": subtotal, "gst": gst, "total": subtotal + gst, "profit": subtotal - cost}


def period_totals(conn, start, end):
    return conn.execute("""
        SELECT COUNT(DISTINCT b.id) AS bills,
               COALESCE(SUM(i.qty*i.rate - i.discount), 0) AS sales,
               COALESCE(SUM((i.qty*i.rate - i.discount) * i.gst_rate / 100), 0) AS gst,
               COALESCE(SUM(i.qty*i.rate - i.discount - i.cost_price*i.qty), 0) AS profit
        FROM bill_items i JOIN bills b ON b.id = i.bill_id
        WHERE b.bill_date BETWEEN ? AND ?""", (start, end)).fetchone()


def next_bill_no(conn):
    row = conn.execute("SELECT MAX(CAST(bill_no AS INTEGER)) AS n FROM bills").fetchone()
    return str((row["n"] or 0) + 1)


def valid_month(value):
    value = (value or "")[:7]
    try:
        datetime.strptime(value, "%Y-%m")
        return value
    except ValueError:
        return date.today().isoformat()[:7]


@app.template_filter("money")
def money(value):
    return f"{float(value or 0):,.2f}"


@app.context_processor
def inject_store():
    with database() as conn:
        return {"store": get_settings(conn)}


@app.get("/")
def dashboard():
    today = date.today().isoformat()
    month = today[:7]
    with database() as conn:
        today_totals = period_totals(conn, today, today)
        month_totals = period_totals(conn, f"{month}-01", f"{month}-31")
        recent = conn.execute("""
            SELECT b.id, b.bill_no, b.bill_date, b.customer, b.gst_no,
                   COUNT(i.id) AS items,
                   COALESCE(SUM(i.qty*i.rate - i.discount), 0) AS subtotal,
                   COALESCE(SUM((i.qty*i.rate - i.discount) * i.gst_rate / 100), 0) AS gst
            FROM bills b LEFT JOIN bill_items i ON i.bill_id = b.id
            GROUP BY b.id ORDER BY b.id DESC LIMIT 8""").fetchall()
        low_stock = conn.execute(
            "SELECT * FROM products WHERE stock <= low_stock ORDER BY stock LIMIT 6").fetchall()
        dues = conn.execute(f"SELECT COUNT(*) AS n, COALESCE(SUM(due), 0) AS amount FROM ({DUE_SQL}) WHERE due > 0.009").fetchone()
    return render_template("dashboard.html", today=today, today_totals=today_totals,
                           month_totals=month_totals, recent=recent, low_stock=low_stock, dues=dues)


@app.get("/bills")
def bills():
    query = request.args.get("q", "").strip()
    sql = """
        SELECT b.id, b.bill_no, b.bill_date, b.customer, b.gst_no, b.payment_mode, b.amount_paid,
               COUNT(i.id) AS items,
               COALESCE(SUM(i.qty*i.rate - i.discount), 0) AS subtotal,
               COALESCE(SUM((i.qty*i.rate - i.discount) * i.gst_rate / 100), 0) AS gst,
               COALESCE(SUM(i.qty*i.rate - i.discount - i.cost_price*i.qty), 0) AS profit
        FROM bills b LEFT JOIN bill_items i ON i.bill_id = b.id"""
    params = ()
    if query:
        like = f"%{query}%"
        sql += """ WHERE b.bill_no LIKE ? OR b.customer LIKE ? OR b.gst_no LIKE ?
            OR b.id IN (SELECT bill_id FROM bill_items WHERE name LIKE ?)"""
        params = (like, like, like, like)
    only_due = request.args.get("due") == "1"
    sql += " GROUP BY b.id ORDER BY b.id DESC"
    with database() as conn:
        rows = conn.execute(sql, params).fetchall()
    if only_due:
        rows = [r for r in rows if r["subtotal"] + r["gst"] - r["amount_paid"] > 0.009]
    return render_template("bills.html", bills=rows[:100], query=query, only_due=only_due)


@app.route("/billing", methods=["GET", "POST"])
def billing():
    if request.method == "POST":
        return save_bill()
    with database() as conn:
        products = conn.execute("SELECT * FROM products ORDER BY name").fetchall()
        return render_template("billing.html", products=products, today=date.today().isoformat(),
                               next_no=next_bill_no(conn), modes=PAYMENT_MODES)


def save_bill():
    bill_no = request.form.get("bill_no", "").strip()
    bill_date = request.form.get("bill_date", "").strip()
    customer = request.form.get("customer", "").strip() or "Walk-in"
    gst_no = request.form.get("gst_no", "").strip().upper()
    notes = request.form.get("notes", "").strip()
    payment_mode = request.form.get("payment_mode", "Cash")
    if payment_mode not in PAYMENT_MODES:
        payment_mode = "Cash"

    if gst_no and not GSTIN_RE.match(gst_no):
        flash("Customer GSTIN galat hai. 15 character ka format chahiye, jaise 27ABCDE1234F1Z5.", "error")
        return redirect(url_for("billing"))

    try:
        if not bill_no or len(bill_date) != 10:
            raise ValueError
        datetime.strptime(bill_date, "%Y-%m-%d")
        lines = json.loads(request.form.get("items", "[]"))
        if not isinstance(lines, list) or not lines:
            raise ValueError
    except (ValueError, TypeError):
        flash("Bill number, date aur kam se kam ek item zaroori hai.", "error")
        return redirect(url_for("billing"))

    warnings = []
    try:
        with database() as conn:
            if conn.execute("SELECT 1 FROM bills WHERE bill_no=?", (bill_no,)).fetchone():
                flash(f"Bill number {bill_no} pehle se hai. Naya number use karein.", "error")
                return redirect(url_for("billing"))
            clean = []
            for line in lines:
                if not isinstance(line, dict):
                    raise ValueError
                product = conn.execute(
                    "SELECT * FROM products WHERE id=?", (line.get("product_id"),)).fetchone()
                if not product:
                    raise ValueError
                qty = float(line.get("qty") or 0)
                rate = float(line.get("rate") or 0)
                discount = float(line.get("discount") or 0)
                if qty <= 0 or rate < 0 or discount < 0 or discount > qty * rate:
                    raise ValueError
                clean.append((product, qty, rate, discount))

            subtotal = sum(qty * rate - discount for _, qty, rate, discount in clean)
            gst = sum((qty * rate - discount) * product["gst_rate"] / 100
                      for product, qty, rate, discount in clean)
            total = subtotal + gst
            try:
                # Blank cash amount = customer paid exactly the total.
                amount_paid = float(request.form.get("amount_paid") or total)
            except ValueError:
                amount_paid = total
            if payment_mode in ("UPI", "Card"):
                amount_paid = total
            elif payment_mode == "Credit":
                amount_paid = 0
            else:
                amount_paid = max(0, amount_paid)
            change_due = max(0, amount_paid - total)

            cursor = conn.execute(
                "INSERT INTO bills(bill_no,bill_date,customer,gst_no,notes,payment_mode,amount_paid,change_due,created_at) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (bill_no, bill_date, customer, gst_no, notes, payment_mode,
                 amount_paid, change_due, datetime.now().isoformat(timespec="seconds")))
            bill_id = cursor.lastrowid
            for product, qty, rate, discount in clean:
                conn.execute(
                    "INSERT INTO bill_items(bill_id,product_id,name,unit,qty,rate,cost_price,gst_rate,discount) "
                    "VALUES(?,?,?,?,?,?,?,?,?)",
                    (bill_id, product["id"], product["name"], product["unit"], qty, rate,
                     product["cost_price"], product["gst_rate"], discount))
                conn.execute("UPDATE products SET stock=stock-? WHERE id=?", (qty, product["id"]))
                if product["stock"] - qty < 0:
                    warnings.append(product["name"])
    except (ValueError, TypeError):
        flash("Item details galat hain. Quantity 0 se zyada aur discount line total se kam hona chahiye.", "error")
        return redirect(url_for("billing"))

    flash(f"Bill #{bill_no} save ho gaya.", "success")
    if warnings:
        flash("Stock minus ho gaya: " + ", ".join(warnings) + ". Inventory me stock add karein.", "error")
    return redirect(url_for("invoice", bill_id=bill_id))


@app.get("/bill/<int:bill_id>")
def invoice(bill_id):
    with database() as conn:
        bill = conn.execute("SELECT * FROM bills WHERE id=?", (bill_id,)).fetchone()
        if not bill:
            abort(404)
        items = conn.execute("""
            SELECT i.*, p.hsn FROM bill_items i
            LEFT JOIN products p ON p.id = i.product_id
            WHERE i.bill_id=? ORDER BY i.id""", (bill_id,)).fetchall()
        store = get_settings(conn)
    return render_template("invoice.html", bill=bill, items=items, totals=bill_totals(items), store=store)


@app.post("/bill/<int:bill_id>/pay")
def receive_payment(bill_id):
    with database() as conn:
        bill = conn.execute("SELECT * FROM bills WHERE id=?", (bill_id,)).fetchone()
        if not bill:
            abort(404)
        items = conn.execute("SELECT * FROM bill_items WHERE bill_id=?", (bill_id,)).fetchall()
        due = round(bill_totals(items)["total"] - bill["amount_paid"], 2)
        try:
            amount = float(request.form.get("amount") or 0)
        except ValueError:
            amount = 0
        if amount <= 0 or due <= 0.009:
            flash("Valid amount daalein (bill par due hona chahiye).", "error")
        else:
            amount = min(amount, due)
            conn.execute("UPDATE bills SET amount_paid = amount_paid + ? WHERE id=?", (amount, bill_id))
            flash(f"₹{amount:,.2f} payment mil gayi.", "success")
    return redirect(url_for("invoice", bill_id=bill_id))


@app.post("/bill/<int:bill_id>/delete")
def delete_bill(bill_id):
    with database() as conn:
        bill = conn.execute("SELECT * FROM bills WHERE id=?", (bill_id,)).fetchone()
        if not bill:
            abort(404)
        for item in conn.execute("SELECT * FROM bill_items WHERE bill_id=?", (bill_id,)):
            if item["product_id"]:
                conn.execute("UPDATE products SET stock=stock+? WHERE id=?",
                             (item["qty"], item["product_id"]))
        conn.execute("DELETE FROM bill_items WHERE bill_id=?", (bill_id,))
        conn.execute("DELETE FROM bills WHERE id=?", (bill_id,))
    flash(f"Bill #{bill['bill_no']} delete ho gaya aur stock wapas add hua.", "success")
    return redirect(url_for("dashboard"))


@app.get("/inventory")
def inventory():
    with database() as conn:
        products = conn.execute("SELECT * FROM products ORDER BY name").fetchall()
        purchases = conn.execute("""
            SELECT p.*, pr.name AS product_name, pr.unit
            FROM purchases p LEFT JOIN products pr ON pr.id = p.product_id
            ORDER BY p.id DESC LIMIT 15""").fetchall()
        stock_value = conn.execute(
            "SELECT COALESCE(SUM(stock*cost_price), 0) AS value FROM products").fetchone()
    return render_template("inventory.html", products=products, purchases=purchases,
                           stock_value=stock_value["value"], today=date.today().isoformat(),
                           rates=GST_RATES, gst_rules=GST_RULES)


@app.post("/product")
def save_product():
    product_id = request.form.get("id", "").strip()
    name = request.form.get("name", "").strip()
    try:
        unit = request.form.get("unit", "pc").strip() or "pc"
        cost = float(request.form.get("cost_price") or 0)
        sell = float(request.form.get("sell_price") or 0)
        rate = float(request.form.get("gst_rate") or 0)
        stock = float(request.form.get("stock") or 0)
        low = float(request.form.get("low_stock") or 0)
        hsn = request.form.get("hsn", "").strip()
        if not name or min(cost, sell, stock, low) < 0 or rate not in GST_RATES:
            raise ValueError
    except ValueError:
        flash("Product details check karein. Negative price/stock nahi, aur GST sirf 0/5/18/40% ho sakta hai.", "error")
        return redirect(url_for("inventory"))

    try:
        with database() as conn:
            if product_id:
                conn.execute("""UPDATE products SET name=?, unit=?, cost_price=?, sell_price=?,
                    gst_rate=?, stock=?, low_stock=?, hsn=? WHERE id=?""",
                    (name, unit, cost, sell, rate, stock, low, hsn, product_id))
                flash(f"{name} update ho gaya.", "success")
            else:
                conn.execute("""INSERT INTO products(name,unit,cost_price,sell_price,gst_rate,stock,low_stock,hsn)
                    VALUES(?,?,?,?,?,?,?,?)""", (name, unit, cost, sell, rate, stock, low, hsn))
                flash(f"{name} product list me add ho gaya.", "success")
    except sqlite3.IntegrityError:
        flash("Is naam ka product pehle se hai. Edit karke update karein.", "error")
    return redirect(url_for("inventory"))


@app.post("/product/<int:product_id>/delete")
def delete_product(product_id):
    with database() as conn:
        used = conn.execute("SELECT 1 FROM bill_items WHERE product_id=? LIMIT 1", (product_id,)).fetchone()
        bought = conn.execute("SELECT 1 FROM purchases WHERE product_id=? LIMIT 1", (product_id,)).fetchone()
        if used or bought:
            flash("Yeh product bills/purchases me use hua hai, isliye delete nahi kar sakte.", "error")
        else:
            conn.execute("DELETE FROM products WHERE id=?", (product_id,))
            flash("Product delete ho gaya.", "success")
    return redirect(url_for("inventory"))


@app.post("/purchase")
def save_purchase():
    try:
        product_id = int(request.form["product_id"])
        qty = float(request.form.get("qty") or 0)
        cost = float(request.form.get("cost_price") or 0)
        purchase_date = request.form.get("purchase_date", "").strip()
        supplier = request.form.get("supplier", "").strip()
        datetime.strptime(purchase_date, "%Y-%m-%d")
        if qty <= 0 or cost < 0:
            raise ValueError
    except (ValueError, KeyError, TypeError):
        flash("Purchase details check karein: product, date, quantity aur cost zaroori hai.", "error")
        return redirect(url_for("inventory"))

    with database() as conn:
        product = conn.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
        if not product:
            flash("Product nahi mila.", "error")
            return redirect(url_for("inventory"))
        conn.execute(
            "INSERT INTO purchases(purchase_date,product_id,qty,cost_price,supplier,created_at) VALUES(?,?,?,?,?,?)",
            (purchase_date, product_id, qty, cost, supplier, datetime.now().isoformat(timespec="seconds")))
        conn.execute("UPDATE products SET stock=stock+?, cost_price=? WHERE id=?",
                     (qty, cost, product_id))
    flash(f"{qty:g} {product['unit']} {product['name']} stock me add ho gaya.", "success")
    return redirect(url_for("inventory"))


@app.get("/reports")
def reports():
    month = valid_month(request.args.get("month"))
    start, end = f"{month}-01", f"{month}-31"
    with database() as conn:
        totals = period_totals(conn, start, end)
        daily = conn.execute("""
            SELECT b.bill_date, COUNT(DISTINCT b.id) AS bills,
                   COALESCE(SUM(i.qty*i.rate - i.discount), 0) AS sales,
                   COALESCE(SUM((i.qty*i.rate - i.discount) * i.gst_rate / 100), 0) AS gst,
                   COALESCE(SUM(i.qty*i.rate - i.discount - i.cost_price*i.qty), 0) AS profit
            FROM bills b JOIN bill_items i ON i.bill_id = b.id
            WHERE b.bill_date BETWEEN ? AND ?
            GROUP BY b.bill_date ORDER BY b.bill_date DESC""", (start, end)).fetchall()
        slabs = conn.execute("""
            SELECT i.gst_rate,
                   COALESCE(SUM(i.qty*i.rate - i.discount), 0) AS taxable,
                   COALESCE(SUM((i.qty*i.rate - i.discount) * i.gst_rate / 100), 0) AS gst
            FROM bill_items i JOIN bills b ON b.id = i.bill_id
            WHERE b.bill_date BETWEEN ? AND ?
            GROUP BY i.gst_rate ORDER BY i.gst_rate""", (start, end)).fetchall()
        top = conn.execute("""
            SELECT i.name, SUM(i.qty) AS qty, SUM(i.qty*i.rate - i.discount) AS sales,
                   SUM(i.qty*i.rate - i.discount - i.cost_price*i.qty) AS profit
            FROM bill_items i JOIN bills b ON b.id = i.bill_id
            WHERE b.bill_date BETWEEN ? AND ?
            GROUP BY i.name ORDER BY sales DESC LIMIT 10""", (start, end)).fetchall()
        payments = conn.execute("""
            SELECT b.payment_mode, COUNT(DISTINCT b.id) AS bills,
                   COALESCE(SUM(i.qty*i.rate - i.discount), 0) AS sales,
                   COALESCE(SUM((i.qty*i.rate - i.discount) * i.gst_rate / 100), 0) AS gst
            FROM bills b JOIN bill_items i ON i.bill_id = b.id
            WHERE b.bill_date BETWEEN ? AND ?
            GROUP BY b.payment_mode ORDER BY sales DESC""", (start, end)).fetchall()
    return render_template("reports.html", month=month, totals=totals, daily=daily,
                           slabs=slabs, top=top, payments=payments)


@app.get("/export.csv")
def export_csv():
    month = valid_month(request.args.get("month"))
    start, end = f"{month}-01", f"{month}-31"
    with database() as conn:
        rows = conn.execute("""
            SELECT b.bill_date, b.bill_no, b.customer, b.gst_no,
                   i.name, i.qty, i.rate, i.discount, i.gst_rate, i.cost_price
            FROM bill_items i JOIN bills b ON b.id = i.bill_id
            WHERE b.bill_date BETWEEN ? AND ?
            ORDER BY b.bill_date, b.id""", (start, end)).fetchall()
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Date", "Bill no", "Customer", "GSTIN", "Product", "Qty",
                     "Rate", "Discount", "GST %", "GST amount", "Line total", "Profit"])
    for row in rows:
        subtotal = row["qty"] * row["rate"] - row["discount"]
        gst = subtotal * row["gst_rate"] / 100
        writer.writerow([row["bill_date"], row["bill_no"], row["customer"], row["gst_no"],
                         row["name"], f"{row['qty']:g}", f"{row['rate']:.2f}",
                         f"{row['discount']:.2f}", row["gst_rate"], f"{gst:.2f}",
                         f"{subtotal + gst:.2f}",
                         f"{subtotal - row['cost_price'] * row['qty']:.2f}"])
    return Response("\ufeff" + out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=gst-register-{month}.csv"})


@app.get("/guide")
def guide():
    return render_template("guide.html", rates=GST_RATES, modes=PAYMENT_MODES)


@app.get("/backup")
def backup():
    return send_file(DB_PATH, as_attachment=True,
                     download_name=f"register-backup-{date.today().isoformat()}.db")


@app.get("/architecture")
def architecture():
    return send_file(BASE_DIR / "architecture.html")


@app.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        values = {key: request.form.get(key, "").strip() for key in DEFAULT_SETTINGS}
        values["store_name"] = values["store_name"] or "My Store"
        values["gstin"] = values["gstin"].upper()
        if values["gstin"] and not GSTIN_RE.match(values["gstin"]):
            flash("Store GSTIN galat hai. 15 character ka format chahiye, jaise 27ABCDE1234F1Z5.", "error")
            return redirect(url_for("settings"))
        with database() as conn:
            for key, value in values.items():
                conn.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, value))
        flash("Store details save ho gaye. Invoice par yehi details dikhengi.", "success")
        return redirect(url_for("settings"))
    with database() as conn:
        return render_template("settings.html", data=get_settings(conn))


setup_db()

if __name__ == "__main__":
    app.run(debug=False)
