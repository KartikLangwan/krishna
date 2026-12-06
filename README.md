# GST Store Register

Small billing, stock and GST register for one store. Runs fully in the browser (Python via PyScript + HTML + CSS), no server.

**Live:** https://kartiklangwan.github.io/krishna/

## Features
- Billing with auto GST (CGST/SGST), discount, profit, Cash / UPI / Card / Credit, change and balance due
- Udhaar tracking: receive payment later, due list on dashboard and Bills page
- Inventory: products, stock-in, low-stock alert, GST auto-hint by name/HSN (slabs 0/5/18/40%)
- Printable tax invoice, monthly reports, CSV export, JSON backup/restore
- Data saved in the browser, optionally synced to this repo's `data` branch (Settings -> GitHub sync)
- In-app Guide page

## Run locally
```
python -m http.server 8000
```
then open http://localhost:8000 (needs internet once to load PyScript).

## Files
Visual explanation with code links: [architecture.html](https://kartiklangwan.github.io/krishna/architecture.html). Text version: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Tests: `python tests/test_register.py`.

## GitHub sync
Settings -> GitHub sync -> paste a fine-grained token (this repo only, Contents: read & write). The repo is public, so synced data is public too.
