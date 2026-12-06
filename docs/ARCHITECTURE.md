# How it works

Frontend only. No server. The Python files in `py/` run **inside the browser** (PyScript), the page is plain HTML + CSS.

```
index.html          page shell (header, #app box) + loads PyScript
pyscript.toml       list of Python files the browser downloads
css/style.css       all styling
py/
  main.py           start-up, URL -> page, sends clicks/typing to the right function
  config.py         GST slabs, payment modes, GST hints, sample products
  calc.py           all money maths (taxable, GST, total, profit, due)
  util.py           small helpers (money format, HTML escape, tables)
  store.py          the data: save in browser + sync to GitHub "data" branch
  dom.py            the ONLY file that touches the browser (elements, alerts, download, fetch)
  pages/            one file per screen: dashboard, bills, billing, invoice, inventory, reports, settings, guide
tests/              python tests/test_register.py  (runs without a browser)
docs/               this file
```

## Flow
1. URL hash (`#/bills?due=1`) -> `main.route()` picks `pages/bills.py`.
2. `render(query, arg)` returns an HTML string -> shown in `<div id="app">`.
3. A click / submit / typing is caught once in `main.dispatch()` and runs the page's `ACTIONS["click:add-item"]` style function.
4. Functions change `store.db`, call `store.save()`, then show the page again.

## Data
One dict `store.db`: `settings`, `products`, `bills` (each with its `items`), `purchases`.
Saved in `localStorage`; with a GitHub token it is also committed to `db.json` on the `data` branch.

## Formulas
Taxable = qty x rate - discount · GST = taxable x rate / 100 (CGST = SGST = half) · Total = taxable + GST · Profit = taxable - cost x qty

## Add a new page
Create `py/pages/name.py` with `render(q, arg)` and `ACTIONS = {}`, add it to `PAGES` in `main.py`, to `pyscript.toml`, and a link in `index.html`.
