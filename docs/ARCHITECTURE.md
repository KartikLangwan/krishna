# Ye app kaise kaam karti hai

Pictures wala version: [architecture.html](https://kartiklangwan.github.io/krishna/architecture.html)
Poora code VS Code me browser par: https://github.dev/KartikLangwan/krishna

## Bas itna samajh lo
- Koi server ya database nahi hai.
- Python code **browser ke andar** chalta hai ([PyScript](https://pyscript.net) ki wajah se).
- Data browser me save hota hai. Chaho to GitHub repo me bhi.

## Folder
```
index.html        page + menu
pyscript.toml     Python files ki list
css/style.css     design
py/
  main.py         start, page chunna, click sambhalna
  config.py       GST slabs, payment modes, sample products
  calc.py         saari maths
  util.py         chhote helpers (paisa format, table)
  store.py        data save + GitHub sync
  dom.py          browser se baat karne wali akeli file
  pages/          dashboard, bills, billing, invoice, inventory, reports, settings, guide
tests/            test
docs/             ye file
```

## Ek click par kya hota hai
1. URL badalta hai (jaise `#/bills`) → [main.py](../py/main.py) sahi page chunta hai
2. Us page ka `render()` HTML bana ke deta hai → screen par dikhta hai
3. Button dabane par `main.dispatch()` page ke `ACTIONS` me function dhoondta hai
4. Function data badalta hai → `store.save()` → page dobara dikhta hai

Example: "Add item" button ka `id="add-item"` hai, aur [billing.py](../py/pages/billing.py) me `"click:add-item": add_item` likha hai. Bas itna hi jodna hota hai.

## Data
Ek dictionary `store.db`:
- `settings` - dukaan ka naam, GSTIN
- `products` - naam, unit, cost, sell price, GST, stock
- `bills` - bill ki details + uske `items`
- `purchases` - stock aane ki entries

Save kahan hota hai: browser ka localStorage. Token ho to repo ki `data` branch me `db.json` me bhi ([store.py](../py/store.py)).

## Formulas ([calc.py](../py/calc.py))
```
Taxable = Qty x Rate - Discount
GST     = Taxable x GST% / 100      (CGST = SGST = GST / 2)
Total   = Taxable + GST
Profit  = Taxable - Cost x Qty
Due     = Total - Paid
```
GST slabs (22 Sep 2025 ke baad): 0%, 5%, 18%, 40%.

## Files ka kaam
| File | Kaam |
|---|---|
| [py/pages/dashboard.py](../py/pages/dashboard.py) | Aaj/mahine ki sales, recent bills, low stock, udhaar |
| [py/pages/billing.py](../py/pages/billing.py) | Naya bill: cart, GST breakup, payment |
| [py/pages/invoice.py](../py/pages/invoice.py) | Print wala bill, udhaar lena, bill delete |
| [py/pages/bills.py](../py/pages/bills.py) | Sab bills, search, "Due only" |
| [py/pages/inventory.py](../py/pages/inventory.py) | Products aur stock |
| [py/pages/reports.py](../py/pages/reports.py) | Monthly report, CSV |
| [py/pages/settings.py](../py/pages/settings.py) | Dukaan ki details, sync, backup |
| [py/pages/guide.py](../py/pages/guide.py) | Use kaise karein |

## Naya page jodna ho to
1. `py/pages/naam.py` banao - `render(q, arg)` jo HTML string de, aur `ACTIONS = {}`
2. [main.py](../py/main.py) ke `PAGES` me add karo
3. [pyscript.toml](../pyscript.toml) me file ka naam likho
4. [index.html](../index.html) me menu link `#/naam` daalo

## Limits
- Sirf same-state sale (CGST + SGST). IGST nahi hai.
- Bill edit nahi hota - galat ho to delete karke dobara banao.
- Ek browser = ek dukaan. Dusre device par data ke liye GitHub sync use karo.
