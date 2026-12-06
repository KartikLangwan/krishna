"""The ONLY file that talks to the browser. Everything else is plain Python.

(Tests replace this module with a fake, so the rest can run without a browser.)
"""
from js import Blob, Date, Event, Object, URL, document, localStorage, window
from pyodide.ffi import create_proxy, to_js
from pyodide.http import pyfetch


# ---- elements ----
def el(element_id):
    return document.getElementById(element_id)


def val(element_id):
    return el(element_id).value


def set_val(element_id, value):
    el(element_id).value = str(value)


def set_html(element_id, html):
    el(element_id).innerHTML = html


def set_text(element_id, text):
    node = el(element_id)
    if node:
        node.textContent = text


_flash_at = 0


def flash(message, kind="success"):
    """Show a green (success) or red (error) message at the top."""
    global _flash_at
    _flash_at = Date.now()
    box = el("flash")
    box.innerHTML = ""
    note = document.createElement("div")
    note.className = f"notice {kind}"
    note.textContent = message
    box.appendChild(note)


def clear_old_flash():
    """Hide the message, unless it was only just shown (flash, then go to next page)."""
    if Date.now() - _flash_at > 500:
        el("flash").innerHTML = ""


def mark_nav(page_key):
    for link in document.querySelectorAll("#nav a"):
        link.classList.toggle("active", link.getAttribute("data-p") == page_key)


# ---- browser actions ----
def go(hash_):
    window.location.hash = hash_


def current_hash():
    return window.location.hash


def refresh_page():
    """Draw the current page again (same as navigating to it)."""
    window.dispatchEvent(Event.new("hashchange"))


def alert(message):
    window.alert(message)


def confirm(message):
    return window.confirm(message)


def print_page():
    window.print()


def scroll_top():
    window.scrollTo(0, 0)


def today():
    """Today's date in the user's own time zone, as YYYY-MM-DD."""
    return Date.new().toLocaleDateString("en-CA")


def site_owner_repo():
    """On https://OWNER.github.io/REPO/ this returns ('OWNER', 'REPO')."""
    parts = window.location.pathname.split("/")
    return window.location.hostname.split(".")[0], (parts[1] if len(parts) > 1 else "")


def download(filename, text, mime):
    blob = Blob.new(to_js([text]), to_js({"type": mime}, dict_converter=Object.fromEntries))
    link = document.createElement("a")
    link.href = URL.createObjectURL(blob)
    link.download = filename
    link.click()


async def read_file(input_id):
    return await el(input_id).files.item(0).text()


# ---- storage and network ----
def storage_get(key):
    return localStorage.getItem(key)


def storage_set(key, value):
    localStorage.setItem(key, value)


async def fetch_json(url, method="GET", headers=None, body=None):
    """Returns (status_code, parsed_json_or_None)."""
    response = await pyfetch(url, method=method, headers=headers or {}, body=body)
    try:
        data = await response.json()
    except Exception:
        data = None
    return response.status, data


# ---- events ----
def listen(target, event_name, handler):
    """target is 'app', 'window' or 'document'."""
    node = {"window": window, "document": document}.get(target) or el(target)
    node.addEventListener(event_name, create_proxy(handler))
