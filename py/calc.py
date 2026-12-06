"""All the money maths in one place.

Taxable = qty x rate - discount
GST     = taxable x gst% / 100   (CGST = SGST = GST / 2)
Total   = taxable + GST
Profit  = taxable - cost price x qty
"""


def taxable(item):
    return item["qty"] * item["rate"] - item["discount"]


def gst(item):
    return taxable(item) * item["gst_rate"] / 100


def profit(item):
    return taxable(item) - item["cost_price"] * item["qty"]


def totals(items):
    return {
        "taxable": sum(taxable(i) for i in items),
        "gst": sum(gst(i) for i in items),
        "total": sum(taxable(i) + gst(i) for i in items),
        "profit": sum(profit(i) for i in items),
    }


def due(bill):
    """Money still to be received on a bill."""
    return totals(bill["items"])["total"] - bill["amount_paid"]


def month_lines(bills, month):
    """Every (bill, item) pair sold in a 'YYYY-MM' month."""
    return [(b, i) for b in bills if b["bill_date"].startswith(month) for i in b["items"]]


def summary(lines):
    return {
        "bills": len({b["id"] for b, _ in lines}),
        "sales": sum(taxable(i) for _, i in lines),
        "gst": sum(gst(i) for _, i in lines),
        "profit": sum(profit(i) for _, i in lines),
    }


def group(lines, key):
    """Split (bill, item) pairs into {key: [pairs]}."""
    out = {}
    for line in lines:
        out.setdefault(key(line), []).append(line)
    return out
