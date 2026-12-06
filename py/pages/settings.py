"""Store details (printed on invoices), GitHub sync, backup / restore."""
import json

import config
import dom
import store
from util import esc


def render(q, arg):
    s, y = store.db["settings"], store.sync
    return f"""
    <section class="intro"><p class="eyebrow">SETTINGS</p><h1>Store details</h1><p class="sub">These details print on every bill. Keep them short and correct.</p></section>
    <section class="panel narrow"><form class="form-grid" id="store-form">
      <label class="wide">Store name<input id="s-name" value="{esc(s['store_name'])}" required></label>
      <label class="wide">Address<input id="s-address" value="{esc(s['address'])}" placeholder="Shop address"></label>
      <label>Phone<input id="s-phone" value="{esc(s['phone'])}" placeholder="Mobile number"></label>
      <label>GSTIN<input id="s-gstin" value="{esc(s['gstin'])}" placeholder="Your GST number" maxlength="15"></label>
      <label class="wide">Invoice footer note<input id="s-note" value="{esc(s['invoice_note'])}"></label>
      <div class="wide form-action"><button class="button">Save details</button></div></form></section>
    <section class="panel narrow"><div class="panel-head"><div><h2>GitHub sync</h2><p>Data is saved in the <b>data</b> branch of this repo (db.json).</p></div></div>
      <form class="form-grid" id="sync-form">
        <label>Repo owner<input id="y-owner" value="{esc(y['owner'])}"></label>
        <label>Repo name<input id="y-repo" value="{esc(y['repo'])}"></label>
        <label class="wide">GitHub token <span class="optional">fine-grained, Contents: read &amp; write on this repo only</span>
          <input id="y-token" type="password" value="{esc(y['token'])}" placeholder="github_pat_…" autocomplete="off"></label>
        <div class="wide form-action"><button class="button">Save &amp; sync</button><button type="button" class="button secondary" id="pull">Pull from GitHub</button></div></form>
      <p class="hint">Token sirf is browser me save hota hai. Bina token ke app local rehti hai. Repo public hai, isliye <b>data branch</b> bhi sabko dikhegi.</p></section>
    <section class="panel narrow"><div class="panel-head"><div><h2>Backup</h2><p>Download or restore all data as one JSON file.</p></div></div>
      <div class="actions"><button class="button secondary" id="backup">Download backup</button>
        <label class="button secondary">Restore backup<input type="file" id="restore" accept=".json" hidden></label></div></section>"""


def save_store(event, node):
    gstin = dom.val("s-gstin").strip().upper()
    if gstin and not config.GSTIN_RE.match(gstin):
        return dom.flash("Store GSTIN galat hai. 15 character ka format chahiye, jaise 27ABCDE1234F1Z5.", "error")
    store.db["settings"] = {
        "store_name": dom.val("s-name").strip() or "My Store", "address": dom.val("s-address").strip(),
        "phone": dom.val("s-phone").strip(), "gstin": gstin, "invoice_note": dom.val("s-note").strip()}
    store.save()
    dom.flash("Store details save ho gaye. Invoice par yehi details dikhengi.")
    dom.refresh_page()


async def save_sync(event, node):
    store.sync.update(owner=dom.val("y-owner").strip(), repo=dom.val("y-repo").strip(), token=dom.val("y-token").strip())
    await store.pull()
    await store.push()
    error = store.sync["error"]
    dom.flash("Sync error: " + error if error else "Sync ho gaya.", "error" if error else "success")
    dom.refresh_page()


async def pull_now(event, node):
    if store.sync["dirty"] and not dom.confirm("Local unsynced changes hain. Pull karne se wo override honge. Continue?"):
        return
    store.sync["dirty"] = False
    await store.pull()
    error = store.sync["error"]
    dom.flash("Pull error: " + error if error else "GitHub se data aa gaya.", "error" if error else "success")
    dom.refresh_page()


def download_backup(event, node):
    dom.download(f"register-backup-{dom.today()}.json", json.dumps(store.db, indent=2), "application/json")


async def restore_backup(event, node):
    try:
        data = json.loads(await dom.read_file("restore"))
        if "products" not in data or "bills" not in data:
            raise ValueError("bad file")
    except Exception:
        return dom.flash("Yeh valid backup file nahi hai.", "error")
    if not dom.confirm("Current data replace ho jayega. Continue?"):
        return
    store.replace(data)
    dom.flash("Backup restore ho gaya.")
    dom.refresh_page()


ACTIONS = {
    "submit:store-form": save_store, "submit:sync-form": save_sync, "click:pull": pull_now,
    "click:backup": download_backup, "change:restore": restore_backup,
}
