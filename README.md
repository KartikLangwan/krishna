# GST Store Register

A small billing and stock register for a shop. It runs on your own computer with Python, Flask and SQLite. No internet, no account, no cloud — all data stays in `register.db` inside this folder.

## Start the app

**Easy way (uv already installed on this PC):**

```powershell
$env:UV_CACHE_DIR = Join-Path (Get-Location) '.uv-cache'
uv run --with flask app.py
```

**Normal way:**

1. Install Python 3.
2. Open PowerShell in this folder.
3. Run `python -m pip install flask` once.
4. Run `python app.py`.
5. Open `http://127.0.0.1:5000` in your browser.
6. Keep the terminal open. Press `Ctrl+C` to stop the app.

`register.db` is created automatically on the first run. Keep that file to keep your data.

## What you can do

### Dashboard (`/`)

- Today's sales, GST and gross profit.
- This month's sales and GST.
- Last 8 bills with a link to open and print them.
- Low-stock list, so you know what to buy.

### All bills (`/bills`)

- Full list of saved bills, latest first.
- Search by bill number, customer name, GSTIN or product name.
- Each row shows items, sales, GST, total and profit. Open any bill to print it.

### New bill (`/billing`)

1. Fill bill date, bill number, customer name and GSTIN (GSTIN is optional).
2. Pick a product, set quantity, rate and discount, then press **Add item**.
3. Add as many items as you want. You can change quantity, rate or discount inside the bill table.
4. Press **Save bill**.

The app calculates subtotal, GST, customer total and estimated profit while you type. A bill can have many products; it is saved as one bill with several lines.

**Payment:** choose Cash, UPI, Card or Credit. Cash me received amount dalo — change auto dikhta hai. UPI/Card me total auto. Credit me poora amount balance due hota hai. GST ka rate-wise breakup (CGST/SGST) bhi bill ke saath dikhta hai.

### Bill / invoice (`/bill/<id>`)

- Shows the full bill in a printable format with your store name, address, phone and GSTIN.
- Shows payment mode, amount paid, change returned or balance due.
- **Print bill** opens the browser print dialog. The navigation and buttons are hidden on paper.
- **Delete bill** removes the bill and puts the sold quantity back into stock.

### Inventory (`/inventory`)

- **Add a product:** name, unit (kg/pc/litre), HSN code, cost price, selling price, GST rate, current stock and low-stock limit.
- **GST as per Indian rules (22 Sep 2025):** type a product name or HSN code and the rate is suggested and auto-filled — loose rice/atta/dal/millet/poha/gur/salt/milk/bread 0%, oil/sugar/tea/coffee/spices/dry fruits/biscuits/soap 5%, detergent 18%, aerated drinks 40%. A pre-packaged and labelled version of a loose staple is 5%, so keep it as a separate product. Only 0/5/18/40% can be saved now; old bills keep their original rate.
- **Edit:** press **Edit** on any product row. The form at the top fills with that product. Change anything and save.
- **Stock in:** choose a product, enter purchased quantity and cost. Stock increases and the product's cost price becomes the latest purchase cost.
- **Delete:** only works if the product has never been used in a bill or purchase.
- The list shows stock value at cost and marks items that are low or out of stock.

### Reports (`/reports`)

Pick any month and see:

- Number of bills, sales before GST, GST collected and gross profit.
- GST breakup by rate (CGST and SGST shown separately).
- Top 10 products by sales.
- Payment mode totals (Cash / UPI / Card / Credit).
- Day-by-day sales table.
- **Download CSV** for the selected month (opens in Excel).
- **Print report** for a paper copy.

### Settings (`/settings`)

Store name, address, phone, GSTIN and the footer note printed on bills. These details appear on every invoice.

### How it works (`/architecture`)

A visual page showing the request flow, billing steps, database tables, formulas and route map. The same explanation is in `ARCHITECTURE.md`.

## How the numbers work

For each bill line:

```
Line subtotal   = quantity × selling rate − line discount
GST amount      = line subtotal × GST rate ÷ 100
Line total      = line subtotal + GST amount
Line profit     = line subtotal − (quantity × cost price)
```

Bill totals are the sum of all lines. The report shows GST split equally into CGST and SGST.

Payment:

```
Cash change     = amount received − bill total (0 if less)
Balance due     = bill total − amount paid
```

Cash me change dikhta hai, Credit me balance due, UPI/Card me poora total paid maana jata hai.

Gross profit does not include rent, salary, electricity or other shop expenses. GST is not profit; it is collected for the government.

## Files

| File | What it does |
| --- | --- |
| `app.py` | All Python code: database, routes and calculations. |
| `templates/base.html` | Common page frame and top navigation. |
| `templates/dashboard.html` | Dashboard page. |
| `templates/billing.html` | New bill form and the JavaScript bill calculator. |
| `templates/bills.html` | All bills list with search. |
| `templates/invoice.html` | Printable bill. |
| `templates/inventory.html` | Product form, stock-in form and product list. |
| `templates/reports.html` | Monthly report page. |
| `templates/settings.html` | Store details form. |
| `static/style.css` | All styling, mobile layout and print styles. |
| `ARCHITECTURE.md` | Code architecture, database and workflow explained in short Hinglish. |
| `architecture.html` | Visual workflow diagram page (also at `/architecture`). |
| `register.db` | Your data. Created automatically. Back up by copying this file. |

## What each Python function does

- `database()` — opens `register.db`, commits when the work succeeds, and always closes the file.
- `setup_db()` — creates the tables, adds missing columns to old databases, and inserts the sample products on first run.
- `migrate_old_records()` — copies rows from the old single-table `records` register into the new `bills` and `bill_items` tables, once.
- `get_settings()` — reads store details from the `settings` table, with defaults if a value is missing.
- `line_subtotal()` — quantity × rate − discount for one bill line.
- `bill_totals()` — subtotal, GST, grand total and profit for a list of bill lines.
- `period_totals()` — bills, sales, GST and profit between two dates (used by dashboard and reports).
- `next_bill_no()` — suggests the next bill number.
- `valid_month()` — keeps the month filter safe and falls back to the current month.
- `money()` — Jinja filter that prints amounts like `1,250.00`.
- `inject_store()` — makes store details available to every page.
- `dashboard()` — loads today/month totals, recent bills and low stock.
- `bills()` — lists all bills and handles search.
- `billing()` — shows the bill form, or saves a submitted bill.
- `save_bill()` — validates every line, saves the bill and items, and reduces stock.
- `invoice()` — loads one bill with its items and prints it.
- `delete_bill()` — deletes a bill, its items, and restores stock.
- `inventory()` — loads products, recent purchases and stock value.
- `save_product()` — adds a new product or updates an existing one.
- `delete_product()` — deletes an unused product.
- `save_purchase()` — adds stock and updates the product's cost price.
- `reports()` — monthly totals, GST slabs, top products and daily table.
- `export_csv()` — downloads the selected month's bill lines as a CSV file.
- `settings()` — shows and saves store details.
- `architecture()` — serves the visual workflow page.

## Good to know

- Sample products come with approximate prices. Change them in **Inventory** to match your shop before billing.
- GST rates depend on the product and current rules. The app only does the maths; choose the correct rate yourself.
- Stock can go below zero if you bill more than you have. The app warns you, so you can add a purchase.
- This is a simple shop register, not full accounting or GST filing software.

## Final additions
- **Guide** page (`/guide`) - in-app how-to, payment rules, GST formulas, common problems.
- **Udhaar tracking** - "Receive payment" on invoice, pending dues on Dashboard, "Due only" filter and Due column in Bills.
- **Validation** - duplicate bill numbers blocked, GSTIN format checked (bill + settings).
- **Backup** - `/backup` downloads `register.db`.
- **Fixes** - product names escaped in the billing cart (XSS), blank cash amount = exact payment, debug mode off.
