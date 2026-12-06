"""Run: python tests/test_register.py  (no browser needed - dom.py is replaced by a fake)."""
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "py"))

fake = types.ModuleType("dom")
fake.values, fake.texts, fake.flashes, fake.storage, fake.hash = {}, {}, [], {}, "#/"
fake.val = lambda i: fake.values.get(i, "")
fake.set_val = lambda i, v: fake.values.__setitem__(i, str(v))
fake.set_text = lambda i, t: fake.texts.__setitem__(i, t)
fake.set_html = lambda i, h: None
fake.flash = lambda m, k="success": fake.flashes.append((k, m))
fake.go = lambda h: setattr(fake, "hash", h)
fake.current_hash = lambda: fake.hash
fake.refresh_page = lambda: None
fake.alert = lambda m: fake.flashes.append(("alert", m))
fake.confirm = lambda m: True
fake.today = lambda: "2026-12-06"
fake.site_owner_repo = lambda: ("owner", "repo")
fake.storage_get = fake.storage.get
fake.storage_set = fake.storage.__setitem__
fake.scroll_top = fake.print_page = fake.mark_nav = fake.clear_old_flash = lambda *a: None
sys.modules["dom"] = fake

import asyncio  # noqa: E402

import calc  # noqa: E402
import store  # noqa: E402
from pages import billing, bills, dashboard, guide, inventory, invoice, reports, settings  # noqa: E402
from util import money  # noqa: E402


class Node:  # stands in for a clicked / changed element
    def __init__(self, **attrs):
        self.attrs, self.value = attrs, attrs.get("value", "")

    def getAttribute(self, name):
        return self.attrs.get(name.replace("data-", ""))


async def main():
    store.load()
    sugar = next(p for p in store.db["products"] if p["name"] == "Sugar")

    # billing: 2 kg sugar @48 with 10 discount -> taxable 86, GST 5% = 4.30, total 90.30
    fake.values.update({"product": sugar["id"], "qty": "2", "rate": "48", "discount": "10"})
    billing.add_item(None, None)
    assert round(calc.totals(billing.state["cart"])["total"], 2) == 90.30
    billing.change_mode(None, Node(value="Credit"))
    fake.values.update({"bill-no": "1", "bill-date": "2026-12-06", "gst-no": ""})
    billing.save_bill(None, None)
    bill = store.db["bills"][0]
    assert bill["amount_paid"] == 0 and fake.hash == f"#/bill/{bill['id']}"
    assert round(sugar["stock"], 2) == -2

    # duplicate bill number and bad GSTIN are rejected
    fake.values.update({"product": sugar["id"], "qty": "1", "rate": "48", "discount": "0"})
    billing.add_item(None, None)
    fake.values.update({"bill-no": "1"})
    billing.save_bill(None, None)
    assert "pehle se hai" in fake.flashes[-1][1]
    fake.values.update({"bill-no": "2", "gst-no": "BAD"})
    billing.save_bill(None, None)
    assert "GSTIN galat" in fake.flashes[-1][1]
    billing.state["cart"].clear()

    # udhaar: partial payment, then the rest
    fake.hash = f"#/bill/{bill['id']}"
    fake.values["pay-amt"] = "50"
    invoice.receive_payment(None, None)
    assert round(calc.due(bill), 2) == 40.30
    fake.values["pay-amt"] = "999"
    invoice.receive_payment(None, None)
    assert calc.due(bill) < 0.01

    # every page renders; reports numbers
    q = {}
    for page, arg in [(dashboard, ""), (bills, ""), (billing, ""), (inventory, ""), (reports, ""), (settings, ""), (guide, ""), (invoice, bill["id"])]:
        assert len(page.render(q, arg)) > 300, page.__name__
    assert "86.00" in reports.render({"month": ["2026-12"]}, "")
    assert "Bill nahi mila" in invoice.render(q, 99999)

    # inventory: GST hint, add product, block delete of used product
    fake.values.update({"p-name": "cold drink", "p-hsn": ""})
    inventory.suggest_gst(None, None)
    assert fake.values["p-rate"] == "40"
    fake.values.update({"p-id": "", "p-name": "Pen", "p-unit": "pc", "p-hsn": "", "p-cost": "5", "p-sell": "10", "p-rate": "18", "p-stock": "3", "p-low": "1"})
    inventory.save_product(None, None)
    assert any(p["name"] == "Pen" for p in store.db["products"])
    inventory.delete_product(None, Node(id=str(sugar["id"])))
    assert "use hua hai" in fake.flashes[-1][1]

    # deleting a bill puts stock back
    invoice.delete_bill(None, Node(id=str(bill["id"])))
    assert not store.db["bills"] and round(sugar["stock"], 2) == 0

    assert money(1234567.5) == "12,34,567.50"
    print("all checks passed")


asyncio.run(main())
