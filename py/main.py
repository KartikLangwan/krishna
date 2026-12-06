"""Start-up and routing. index.html runs this file.

URL (#/bills?q=sugar) -> page module -> page.render() gives HTML -> shown in <div id="app">.
Clicks, typing and form submits are caught once here and sent to the page's ACTIONS,
e.g. "click:add-item" runs the function registered under that key.
"""
import asyncio
from urllib.parse import parse_qs

import dom
import store
from pages import billing, bills, dashboard, guide, inventory, invoice, reports, settings

PAGES = {"": dashboard, "bills": bills, "bill": invoice, "billing": billing, "inventory": inventory,
         "reports": reports, "settings": settings, "guide": guide}
GLOBAL_ACTIONS = {"click:print": lambda event, node: dom.print_page()}
current = dashboard


def route(event=None):
    """Draw the page named in the URL hash."""
    global current
    path, _, query = dom.current_hash()[2:].partition("?")
    name, _, arg = path.partition("/")
    if name not in PAGES:
        name = ""
    current = PAGES[name]
    dom.set_html("app", current.render(parse_qs(query), arg))
    dom.mark_nav("bills" if name == "bill" else name)
    title = store.db["settings"]["store_name"] or "GST Store Register"
    dom.set_text("store-name", title)
    store.show_status()


def on_hash_change(event):
    dom.clear_old_flash()
    route()
    dom.scroll_top()


def dispatch(event):
    """Find the nearest element (id or data-act) that has an action for this event."""
    if event.type == "submit":
        event.preventDefault()  # never let a form reload the page
    node = event.target
    while node and node.id != "app":
        for key in (node.id, node.getAttribute("data-act")):
            action = key and (GLOBAL_ACTIONS.get(f"{event.type}:{key}") or current.ACTIONS.get(f"{event.type}:{key}"))
            if action:
                result = action(event, node)
                if asyncio.iscoroutine(result):
                    asyncio.ensure_future(result)
                return
        node = node.parentElement


async def refresh_from_github():
    await store.pull()
    route()


store.load()
route()
for event_name in ("click", "change", "input", "submit"):
    dom.listen("app", event_name, dispatch)
dom.listen("window", "hashchange", on_hash_change)
asyncio.ensure_future(refresh_from_github())
