# Architecture — GST Store Register

Yeh file batati hai ki project andar se kaise kaam karta hai. Visual workflow ke liye `architecture.html` browser me kholo, ya app me **How it works** par jao (`/architecture`).

## 1. Stack

| Layer | Tech | Kaam |
| --- | --- | --- |
| Backend | Python 3 + Flask | Routes, validation, GST/payment calculations |
| Database | SQLite (`register.db`) | Bills, items, products, purchases, settings |
| Frontend | HTML + Jinja templates | Server-rendered pages |
| Styling | CSS | Layout, mobile, print invoice |
| Live UI | Vanilla JavaScript | Cart, auto GST, change/due |
| Export | Python `csv` | Monthly CSV download |

Koi build step, npm, cloud ya login nahi. `python app.py` chalao aur bas.

## 2. Folder structure

```
New folder (4)/
├── app.py                 # poora backend: DB + routes + calculations
├── register.db            # data (auto create hota hai)
├── architecture.html      # visual workflow page
├── ARCHITECTURE.md        # yeh file
├── README.md              # user guide
├── templates/
│   ├── base.html          # nav + flash messages + common frame
│   ├── dashboard.html     # totals, recent bills, low stock
│   ├── bills.html         # all bills + search
│   ├── billing.html       # new bill + live cart + payment
│   ├── invoice.html       # printable bill
│   ├── inventory.html     # products + stock in + purchases
│   ├── reports.html       # monthly report
│   └── settings.html      # store details
└── static/
    └── style.css          # saari styling + print CSS
```

## 3. Ek request ka flow

```
Browser → Flask route → SQLite query → Jinja template → HTML → Browser
```

1. Browser URL hit karta hai (jaise `/billing`).
2. `app.py` ka matching route function chalta hai.
3. Function `database()` se SQLite kholta hai, data padhta/likhta hai.
4. `render_template()` HTML banata hai.
5. Browser page dikhata hai. Form POST ho to redirect + flash message.

`database()` har request ke baad connection close karta hai. Success par commit, error par rollback.

## 4. Database tables

### `products`
| Column | Matlab |
| --- | --- |
| id | Primary key |
| name | Product name (unique) |
| unit | kg / pc / litre |
| cost_price | Purchase cost per unit |
| sell_price | Default selling rate |
| gst_rate | 0 / 5 / 18 / 40 (22 Sep 2025 se). Purane bills me 12 / 28 bhi ho sakte hain. |
| stock | Current quantity |
| low_stock | Alert limit |
| hsn | HSN code (invoice ke liye) |

### `bills`
| Column | Matlab |
| --- | --- |
| id | Primary key |
| bill_no | Shop ka bill number |
| bill_date | YYYY-MM-DD |
| customer | Customer name (default Walk-in) |
| gst_no | Customer GSTIN (optional) |
| notes | Short note |
| payment_mode | Cash / UPI / Card / Credit |
| amount_paid | Customer ne kitna diya |
| change_due | Cash me wapas kitna diya |
| created_at | Save ka time |

### `bill_items`
| Column | Matlab |
| --- | --- |
| id | Primary key |
| bill_id | → `bills.id` |
| product_id | → `products.id` |
| name | Sale ke waqt product ka naam |
| unit | Sale ke waqt unit |
| qty | Quantity |
| rate | Sale rate |
| cost_price | Us waqt ka cost (profit ke liye) |
| gst_rate | Us waqt ka GST % |
| discount | Line discount ₹ |

### `purchases`
Stock in history: `purchase_date`, `product_id`, `qty`, `cost_price`, `supplier`.

### `settings`
Key-value store: `store_name`, `address`, `phone`, `gstin`, `invoice_note`.

### Purani `records` table
Pehle app single-table register tha. `migrate_old_records()` pehli baar purane rows ko `bills` + `bill_items` me copy karta hai. Original table delete nahi hoti, isliye data safe rehta hai.

**Relations:**
- `products 1 → N bill_items`
- `bills 1 → N bill_items`
- `products 1 → N purchases`

## 5. Billing flow (step by step)

1. **Product select** — `billing.html` ka JS product ka price/cost/GST form me bharta hai.
2. **Add item** — item JS `cart` array me jata hai.
3. **Live totals** — JS subtotal, GST, total, profit aur GST slab breakup calculate karta hai.
4. **Payment** — Cash me received amount, change auto. UPI/Card me total auto. Credit me paid 0, balance due.
5. **Submit** — cart JSON `items` hidden field me jata hai, form POST `/billing`.
6. **Server validation** — `save_bill()` har line ka product, qty, rate, discount check karta hai.
7. **Save** — `bills` me ek row, `bill_items` me har item ki row.
8. **Stock** — har product ka `stock = stock - qty`.
9. **Redirect** — `/bill/<id>` printable invoice khulta hai.

Agar koi line galat ho to poora bill save nahi hota (transaction rollback) aur error flash dikhta hai.

## 6. Auto GST + payment logic

- GST rate product se aata hai, user sirf product choose karta hai.
- Har line ka GST alag calculate hota hai, isliye ek bill me 0%, 5%, 18% aur 40% items saath chal sakte hain.
- GST breakup rate-wise group hota hai: taxable, CGST, SGST.
- **Indian rules (22 Sep 2025, Notification 9 & 10/2025-CT-Rate):**
  - Loose rice, atta, maida, dal, millet, poha, gur, salt, milk, bread → **0%**.
  - Wahi cheez pre-packaged & labelled ho to **5%** — loose aur packed ke alag products bana sakte hain.
  - Oil, sugar, tea, coffee, spices, dry fruits, biscuits, soap → **5%**.
  - Detergent → **18%**, aerated cold drinks → **40%**.
- Inventory form me naam ya HSN likhte hi `GST_RULES` se rate auto-suggest hota hai (`suggestGst()` JS).
- Cash: `change = max(0, paid − total)`.
- Credit: `paid = 0`, `due = total`.
- UPI/Card: `paid = total`, change 0.
- Invoice par mode, paid, change ya balance due print hota hai.

## 7. Formulas

```
line_subtotal = qty × rate − discount
line_gst      = line_subtotal × gst_rate ÷ 100
line_total    = line_subtotal + line_gst
line_profit   = line_subtotal − (cost_price × qty)

bill_total    = Σ line_total
bill_gst      = Σ line_gst
bill_profit   = Σ line_profit
cgst = sgst   = bill_gst ÷ 2
```

GST profit me count nahi hota. Profit gross hai — rent, salary, bijli included nahi.

## 8. Routes

| Route | Method | Kaam |
| --- | --- | --- |
| `/` | GET | Dashboard |
| `/bills` | GET | All bills + search |
| `/billing` | GET, POST | New bill form / save |
| `/bill/<id>` | GET | Invoice |
| `/bill/<id>/delete` | POST | Delete + stock restore |
| `/inventory` | GET | Products + purchases |
| `/product` | POST | Add/update product |
| `/product/<id>/delete` | POST | Delete unused product |
| `/purchase` | POST | Stock in |
| `/reports` | GET | Monthly report |
| `/export.csv` | GET | CSV download |
| `/settings` | GET, POST | Store details |
| `/architecture` | GET | Visual workflow page |

## 9. app.py ke main functions

| Function | Kaam |
| --- | --- |
| `database()` | SQLite connection + commit/close |
| `setup_db()` | Tables, missing columns, sample products |
| `migrate_old_records()` | Purana register → naya schema (once) |
| `get_settings()` | Store details with defaults |
| `line_subtotal()` | Ek line ka taxable value |
| `bill_totals()` | Bill ka subtotal/GST/total/profit |
| `period_totals()` | Date range ke totals |
| `next_bill_no()` | Agla bill number suggest |
| `valid_month()` | Month filter safe karna |
| `money()` | Jinja filter: `1,250.00` |
| `inject_store()` | Har page me store details |
| `dashboard()` | Aaj/month totals, recent, low stock |
| `bills()` | List + search |
| `billing()` | Form render |
| `save_bill()` | Validate + save + stock minus |
| `invoice()` | Bill + items load |
| `delete_bill()` | Delete + stock restore |
| `inventory()` | Products, purchases, stock value |
| `save_product()` | Add/update product |
| `delete_product()` | Sirf unused product delete |
| `save_purchase()` | Stock in + cost update |
| `reports()` | Monthly totals, slabs, top, payments |
| `export_csv()` | CSV file response |
| `settings()` | Store details save |
| `architecture()` | `architecture.html` serve |

## 10. Data safety

- Saara data `register.db` me. Backup = file copy.
- Sale ke waqt item ka naam/rate/cost/GST copy hota hai, isliye baad me product edit karne se purane bills nahi badalte.
- Bill delete karne par stock wapas add hota hai.
- Stock negative ho sakta hai, par app warning deta hai.
- Sample product prices sirf starting values hain — Inventory me apne rate daalo.

## 11. Aage kaise badhayein

- **Payment mode aur** — `PAYMENT_MODES` list me add karo, baaki UI auto.
- **Naya report** — `reports()` me SQL query add karke template me table.
- **Bill edit** — `save_bill()` jaisa update route banao; items replace karke stock adjust karo.
- **Customer khata** — naya `customers` table + credit bills ka due sum.
- **GST filing export** — `export_csv()` me columns badal do.
