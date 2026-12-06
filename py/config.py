"""Fixed values: GST slabs, payment modes, GST hints and sample products."""
import re

GST_RATES = [0, 5, 18, 40]  # Indian slabs from 22 Sep 2025
MODES = ["Cash", "UPI", "Card", "Credit"]
GSTIN_RE = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")

# Inventory form: product name / HSN -> suggested GST rate.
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

# name, unit, cost price, selling price, GST %, HSN. Prices are only starting values.
DEFAULT_PRODUCTS = [
    ("Wheat (Gehun)", "kg", 32, 40, 0, "1001"), ("Wheat flour (Atta)", "kg", 34, 45, 0, "1101"),
    ("Rice (Chawal)", "kg", 45, 60, 0, "1006"), ("Basmati rice", "kg", 90, 120, 0, "1006"),
    ("Toor dal", "kg", 120, 150, 0, "0713"), ("Moong dal", "kg", 110, 140, 0, "0713"),
    ("Masoor dal", "kg", 90, 115, 0, "0713"), ("Chana dal", "kg", 80, 100, 0, "0713"),
    ("Urad dal", "kg", 110, 140, 0, "0713"), ("Besan", "kg", 70, 90, 0, "1106"),
    ("Maida", "kg", 40, 50, 0, "1101"), ("Sooji / Rava", "kg", 40, 50, 0, "1103"),
    ("Sugar", "kg", 40, 48, 5, "1701"), ("Jaggery (Gur)", "kg", 45, 60, 0, "1701"),
    ("Poha", "kg", 45, 60, 0, "1904"), ("Millet (Bajra)", "kg", 35, 45, 0, "1008"),
    ("Millet (Jowar)", "kg", 40, 50, 0, "1008"), ("Ragi", "kg", 50, 65, 0, "1008"),
    ("Oats", "kg", 90, 120, 5, "1104"), ("Salt", "kg", 15, 20, 0, "2501"),
    ("Cooking oil", "litre", 120, 150, 5, "1507"), ("Tea", "kg", 300, 380, 5, "0902"),
    ("Coffee", "kg", 500, 650, 5, "0901"), ("Spices", "kg", 250, 350, 5, "0910"),
    ("Dry fruits", "kg", 700, 900, 5, "0802"),
]

DEFAULT_SETTINGS = {
    "store_name": "My Store", "address": "", "phone": "", "gstin": "",
    "invoice_note": "Thank you for shopping with us!",
}
