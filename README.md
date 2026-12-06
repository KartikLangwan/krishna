# GST Store Register 🧾

Ye ek chhoti si dukaan ke liye billing, stock aur GST register hai. College project ke liye banaya hai.
Server nahi chahiye, sab kuch browser me chalta hai (Python + HTML + CSS).

🔗 **Live app:** https://kartiklangwan.github.io/krishna/
🔗 **Kaise bana hai (pictures ke saath):** https://kartiklangwan.github.io/krishna/architecture.html

## Kya-kya kar sakte ho
- **Bill banao** - GST (CGST/SGST), discount aur profit apne aap nikalta hai
- **Payment** - Cash, UPI, Card ya Credit (udhaar). Cash me change/balance dikhta hai
- **Udhaar** - baad me paise lo, dashboard par pending udhaar dikhta hai
- **Inventory** - products, stock, low stock alert. Naam likhte hi GST rate suggest hota hai (0/5/18/40%)
- **Invoice print karo**, **monthly report** dekho, **CSV** download karo
- **Backup** - JSON file me save/restore
- **GitHub sync** (optional) - data repo ki `data` branch me save hota hai

## Chalane ka tarika
Online: upar wala live link kholo (pehli baar 10-20 second lagte hain, Python download hota hai).

Apne computer par:
```
python -m http.server 8000
```
phir browser me http://localhost:8000 kholo (pehli baar internet chahiye).

## Folder kaisa hai
| File / folder | Kya hai |
|---|---|
| [index.html](https://github.com/KartikLangwan/krishna/blob/main/index.html) | Page ka dhancha aur menu |
| [pyscript.toml](https://github.com/KartikLangwan/krishna/blob/main/pyscript.toml) | Browser ko batata hai kaun si Python files laani hain |
| [css/style.css](https://github.com/KartikLangwan/krishna/blob/main/css/style.css) | Saara design |
| [py/main.py](https://github.com/KartikLangwan/krishna/blob/main/py/main.py) | Start aur page badalna |
| [py/calc.py](https://github.com/KartikLangwan/krishna/blob/main/py/calc.py) | GST aur profit ki maths |
| [py/store.py](https://github.com/KartikLangwan/krishna/blob/main/py/store.py) | Data save karna + GitHub sync |
| [py/pages/](https://github.com/KartikLangwan/krishna/blob/main/py/pages) | Har screen ki alag file |
| [tests/test_register.py](https://github.com/KartikLangwan/krishna/blob/main/tests/test_register.py) | Test (browser ke bina chalta hai) |
| [docs/ARCHITECTURE.md](https://github.com/KartikLangwan/krishna/blob/main/docs/ARCHITECTURE.md) | Poori detail Hinglish me |

Test chalane ke liye: `python tests/test_register.py`

## GitHub sync kaise lagayein
1. GitHub → Settings → Developer settings → Fine-grained tokens → naya token
2. Sirf ye repo chuno, permission **Contents: Read and write**
3. App me Settings → GitHub sync me token paste karo

⚠️ Repo public hai, isliye sync kiya hua data bhi sabko dikhega.
