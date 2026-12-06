"""Where the data lives.

db   - all bills, products, purchases and store settings (one dict).
       Saved in the browser (localStorage) and, if a GitHub token is set,
       also committed to db.json on the repo's "data" branch.
sync - GitHub connection details and the last sync state.
"""
import asyncio
import base64
import json
import time

import config
import dom

KEY_DB, KEY_SYNC = "gstregister.db", "gstregister.sync"
db = {}
sync = {}
_push_task = None


def fresh_db():
    products = [
        {"id": n, "name": name, "unit": unit, "cost_price": cost, "sell_price": sell,
         "gst_rate": rate, "hsn": hsn, "stock": 0, "low_stock": 5}
        for n, (name, unit, cost, sell, rate, hsn) in enumerate(config.DEFAULT_PRODUCTS, start=1)
    ]
    return {"nextId": 100, "settings": dict(config.DEFAULT_SETTINGS),
            "products": products, "bills": [], "purchases": []}


def load():
    global db, sync
    saved = json.loads(dom.storage_get(KEY_DB) or "null")
    db = saved if saved and "products" in saved else fresh_db()
    owner, repo = dom.site_owner_repo()
    sync = {"owner": owner, "repo": repo, "token": "", "sha": "", "dirty": False, "error": ""}
    sync.update(json.loads(dom.storage_get(KEY_SYNC) or "{}"))


def new_id():
    db["nextId"] += 1
    return db["nextId"]


def save():
    """Call after every change. Saves locally now, to GitHub shortly after."""
    global _push_task
    dom.storage_set(KEY_DB, json.dumps(db))
    sync["dirty"] = True
    _remember_sync()
    if _push_task:
        _push_task.cancel()
    _push_task = asyncio.ensure_future(_push_soon())


def replace(new_db):
    """Swap the whole database (restore backup) and save it."""
    global db
    db = new_db
    save()


def _remember_sync():
    dom.storage_set(KEY_SYNC, json.dumps(sync))
    show_status()


def show_status():
    if not sync["token"]:
        text = "· Sync off (local only)"
    elif sync["error"]:
        text = "· Sync error: " + sync["error"]
    else:
        text = "· Syncing…" if sync["dirty"] else "· Synced ✓"
    dom.set_text("sync-status", text)


# ---- GitHub sync ----
def _url():
    return f"https://api.github.com/repos/{sync['owner']}/{sync['repo']}/contents/db.json"


def _headers():
    head = {"Accept": "application/vnd.github+json"}
    if sync["token"]:
        head["Authorization"] = "Bearer " + sync["token"]
    return head


async def _push_soon():
    await asyncio.sleep(0.8)
    await push()


async def pull():
    """Download db.json from the data branch (unless there are unsynced local changes)."""
    global db
    if not (sync["owner"] and sync["repo"]):
        return
    try:
        status, file = await dom.fetch_json(f"{_url()}?ref=data&t={time.time()}", headers=_headers())
        if status != 200:
            raise RuntimeError(f"HTTP {status}")
        sync["sha"] = file["sha"]
        if not sync["dirty"]:
            remote = json.loads(base64.b64decode(file["content"]).decode() or "{}")
            if "products" in remote:
                db = remote
                dom.storage_set(KEY_DB, json.dumps(db))
        sync["error"] = ""
    except Exception as error:
        sync["error"] = str(error)
    _remember_sync()


async def push(retry=True):
    """Upload db.json to the data branch. Needs a token."""
    if not sync["token"]:
        return
    try:
        body = {"message": "Update data", "branch": "data",
                "content": base64.b64encode(json.dumps(db).encode()).decode()}
        if sync["sha"]:
            body["sha"] = sync["sha"]
        status, data = await dom.fetch_json(_url(), "PUT", _headers(), json.dumps(body))
        if status in (409, 422):  # our copy of the file is stale: fetch the latest sha and retry once
            if not retry:
                raise RuntimeError("conflict")
            status, latest = await dom.fetch_json(f"{_url()}?ref=data&t={time.time()}", headers=_headers())
            sync["sha"] = latest["sha"] if status == 200 else ""
            return await push(retry=False)
        if status not in (200, 201):
            raise RuntimeError("bad token" if status == 401 else f"HTTP {status}")
        sync["sha"] = data["content"]["sha"]
        sync["dirty"] = False
        sync["error"] = ""
    except Exception as error:
        sync["error"] = str(error)
    _remember_sync()
