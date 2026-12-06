// GST Store Register - static version for GitHub Pages.
// Data lives in localStorage and is synced to db.json on the repo's "data" branch (GitHub Contents API).
'use strict';

const GST_RATES = [0, 5, 18, 40];
const MODES = ['Cash', 'UPI', 'Card', 'Credit'];
const GSTIN_RE = /^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/;
const GST_RULES = [
  { names: ['wheat', 'atta', 'maida', 'sooji', 'rava', 'besan'], hsn: '1101', rate: 0, note: 'Loose 0%, packed 5%' },
  { names: ['rice', 'basmati'], hsn: '1006', rate: 0, note: 'Loose 0%, packed 5%' },
  { names: ['dal', 'pulses', 'chana', 'moong', 'masoor', 'urad', 'rajma'], hsn: '0713', rate: 0, note: 'Loose 0%, packed 5%' },
  { names: ['millet', 'bajra', 'jowar', 'ragi'], hsn: '1008', rate: 0, note: 'Loose 0%, packed 5%' },
  { names: ['poha', 'murmura'], hsn: '1904', rate: 0, note: 'Loose 0%, packed 5%' },
  { names: ['jaggery', 'gur', 'honey'], hsn: '1701', rate: 0, note: 'Loose 0%, packed 5%' },
  { names: ['milk', 'paneer', 'curd', 'bread', 'papad', 'salt'], hsn: '2501', rate: 0, note: '0%' },
  { names: ['sugar'], hsn: '1701', rate: 5, note: 'Sugar 5%' },
  { names: ['oil', 'ghee', 'butter'], hsn: '1507', rate: 5, note: '5%' },
  { names: ['tea'], hsn: '0902', rate: 5, note: 'Tea 5%' },
  { names: ['coffee'], hsn: '0901', rate: 5, note: 'Coffee 5%' },
  { names: ['spice', 'haldi', 'turmeric', 'chilli', 'masala', 'jeera'], hsn: '0910', rate: 5, note: 'Spices 5%' },
  { names: ['dry fruit', 'almond', 'cashew', 'pista', 'kishmish'], hsn: '0802', rate: 5, note: 'Dry fruits 5%' },
  { names: ['oats'], hsn: '1104', rate: 5, note: 'Oats 5%' },
  { names: ['biscuit', 'namkeen', 'chocolate', 'water', 'soap', 'shampoo', 'toothpaste'], hsn: '1905', rate: 5, note: '5%' },
  { names: ['detergent'], hsn: '3402', rate: 18, note: 'Detergent 18%' },
  { names: ['cold drink', 'aerated', 'energy drink'], hsn: '2202', rate: 40, note: 'Aerated drinks 40%' },
];
// name, unit, cost, sell, gst, hsn
const DEFAULT_PRODUCTS = [
  ['Wheat (Gehun)', 'kg', 32, 40, 0, '1001'], ['Wheat flour (Atta)', 'kg', 34, 45, 0, '1101'],
  ['Rice (Chawal)', 'kg', 45, 60, 0, '1006'], ['Basmati rice', 'kg', 90, 120, 0, '1006'],
  ['Toor dal', 'kg', 120, 150, 0, '0713'], ['Moong dal', 'kg', 110, 140, 0, '0713'],
  ['Masoor dal', 'kg', 90, 115, 0, '0713'], ['Chana dal', 'kg', 80, 100, 0, '0713'],
  ['Urad dal', 'kg', 110, 140, 0, '0713'], ['Besan', 'kg', 70, 90, 0, '1106'],
  ['Maida', 'kg', 40, 50, 0, '1101'], ['Sooji / Rava', 'kg', 40, 50, 0, '1103'],
  ['Sugar', 'kg', 40, 48, 5, '1701'], ['Jaggery (Gur)', 'kg', 45, 60, 0, '1701'],
  ['Poha', 'kg', 45, 60, 0, '1904'], ['Millet (Bajra)', 'kg', 35, 45, 0, '1008'],
  ['Millet (Jowar)', 'kg', 40, 50, 0, '1008'], ['Ragi', 'kg', 50, 65, 0, '1008'],
  ['Oats', 'kg', 90, 120, 5, '1104'], ['Salt', 'kg', 15, 20, 0, '2501'],
  ['Cooking oil', 'litre', 120, 150, 5, '1507'], ['Tea', 'kg', 300, 380, 5, '0902'],
  ['Coffee', 'kg', 500, 650, 5, '0901'], ['Spices', 'kg', 250, 350, 5, '0910'],
  ['Dry fruits', 'kg', 700, 900, 5, '0802'],
];

// ---------- storage ----------
const LS_DB = 'gstregister.db', LS_SYNC = 'gstregister.sync';

function freshDb() {
  return {
    nextId: 100,
    settings: { store_name: 'My Store', address: '', phone: '', gstin: '', invoice_note: 'Thank you for shopping with us!' },
    products: DEFAULT_PRODUCTS.map((p, i) => ({ id: i + 1, name: p[0], unit: p[1], cost_price: p[2], sell_price: p[3], gst_rate: p[4], hsn: p[5], stock: 0, low_stock: 5 })),
    bills: [], purchases: [],
  };
}
const stored = JSON.parse(localStorage.getItem(LS_DB) || 'null');
let db = stored && stored.products ? stored : freshDb();
let sync = Object.assign({ owner: location.hostname.split('.')[0], repo: location.pathname.split('/')[1] || '', token: '', sha: '', dirty: false, error: '' },
  JSON.parse(localStorage.getItem(LS_SYNC) || '{}'));
const nid = () => db.nextId++;

function save() {
  localStorage.setItem(LS_DB, JSON.stringify(db));
  sync.dirty = true;
  persistSync();
  clearTimeout(save.t);
  save.t = setTimeout(push, 800);
}
function persistSync() { localStorage.setItem(LS_SYNC, JSON.stringify(sync)); showSync(); }
function showSync() {
  const el = document.getElementById('sync-status');
  if (el) el.textContent = !sync.token ? '· Sync off (local only)' : sync.error ? '· Sync error: ' + sync.error : sync.dirty ? '· Syncing…' : '· Synced ✓';
}

// ---------- GitHub sync ----------
const api = () => `https://api.github.com/repos/${sync.owner}/${sync.repo}/contents/db.json`;
const headers = () => Object.assign({ Accept: 'application/vnd.github+json' }, sync.token ? { Authorization: 'Bearer ' + sync.token } : {});
const enc = s => btoa(unescape(encodeURIComponent(s)));
const dec = s => decodeURIComponent(escape(atob(s.replace(/\n/g, ''))));

async function pull() {
  if (!sync.owner || !sync.repo) return;
  try {
    const r = await fetch(api() + '?ref=data&t=' + Date.now(), { headers: headers(), cache: 'no-store' });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const f = await r.json();
    sync.sha = f.sha;
    if (!sync.dirty) {
      const remote = JSON.parse(dec(f.content) || '{}');
      if (remote.products) { db = remote; localStorage.setItem(LS_DB, JSON.stringify(db)); }
    }
    sync.error = '';
  } catch (e) { sync.error = e.message; }
  persistSync();
}

async function push(retry = true) {
  if (!sync.token) return;
  try {
    const body = { message: 'Update data ' + new Date().toISOString(), branch: 'data', content: enc(JSON.stringify(db)) };
    if (sync.sha) body.sha = sync.sha;
    const r = await fetch(api(), { method: 'PUT', headers: headers(), body: JSON.stringify(body) });
    if (r.status === 409 || r.status === 422) {
      if (!retry) throw new Error('conflict');
      const g = await fetch(api() + '?ref=data&t=' + Date.now(), { headers: headers(), cache: 'no-store' });
      sync.sha = g.ok ? (await g.json()).sha : '';
      return push(false);
    }
    if (!r.ok) throw new Error(r.status === 401 ? 'bad token' : 'HTTP ' + r.status);
    sync.sha = (await r.json()).content.sha;
    sync.dirty = false;
    sync.error = '';
  } catch (e) { sync.error = e.message; }
  persistSync();
}

// ---------- helpers ----------
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const m = v => Number(v || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const today = () => new Date().toLocaleDateString('en-CA');
const taxable = i => i.qty * i.rate - i.discount;
const gstOf = i => taxable(i) * i.gst_rate / 100;
const profitOf = i => taxable(i) - i.cost_price * i.qty;
const sum = (a, f) => a.reduce((s, x) => s + f(x), 0);
const totals = items => ({ taxable: sum(items, taxable), gst: sum(items, gstOf), total: sum(items, i => taxable(i) + gstOf(i)), profit: sum(items, profitOf) });
const due = b => totals(b.items).total - b.amount_paid;
const $ = id => document.getElementById(id);
const num = id => Number($(id).value) || 0;
const go = h => { location.hash = h; };
const empty = (t, p) => `<div class="empty"><strong>${t}</strong><p>${p}</p></div>`;
let flashAt = 0;
function flash(msg, kind = 'success') {
  flashAt = Date.now();
  $('flash').innerHTML = `<div class="notice ${kind}">${esc(msg)}</div>`;
}

function period(month) {
  const bills = db.bills.filter(b => b.bill_date.startsWith(month));
  return { bills, lines: bills.flatMap(b => b.items.map(i => ({ b, i }))) };
}
const aggregate = (lines, nbills) => ({ bills: nbills, sales: sum(lines, l => taxable(l.i)), gst: sum(lines, l => gstOf(l.i)), profit: sum(lines, l => profitOf(l.i)) });
function download(name, text, type) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], { type }));
  a.download = name;
  a.click();
}

// ---------- pages ----------
const pages = {};

pages[''] = () => {
  const d = today(), month = d.slice(0, 7);
  const td = period(d), mo = period(month);
  const tt = aggregate(td.lines, td.bills.length), mt = aggregate(mo.lines, mo.bills.length);
  const recent = [...db.bills].reverse().slice(0, 8);
  const low = db.products.filter(p => p.stock <= p.low_stock).sort((a, b) => a.stock - b.stock).slice(0, 6);
  const dues = db.bills.filter(b => due(b) > 0.009);
  return `
  <section class="intro"><p class="eyebrow">STORE OVERVIEW</p><h1>Your daily numbers, made simple.</h1>
    <p class="sub">Today is ${d}. Bills, GST and profit update as soon as you save a sale.</p></section>
  <section class="stats four">
    <div class="stat"><span>Today's sales</span><strong>₹ ${m(tt.sales)}</strong><small>${tt.bills} bill(s) · GST ₹ ${m(tt.gst)}</small></div>
    <div class="stat"><span>Today's gross profit</span><strong class="${tt.profit >= 0 ? 'good' : 'bad'}">₹ ${m(tt.profit)}</strong><small>Sales minus cost price</small></div>
    <div class="stat"><span>This month's sales</span><strong>₹ ${m(mt.sales)}</strong><small>${mt.bills} bill(s) this month</small></div>
    <div class="stat"><span>GST this month</span><strong>₹ ${m(mt.gst)}</strong><small>Collected on all bills</small></div>
  </section>
  <div class="actions"><a class="button" href="#/billing">+ Create a new bill</a><a class="button secondary" href="#/inventory">Add stock</a></div>
  ${dues.length ? `<div class="notice error">Pending udhaar: ₹${m(sum(dues, due))} across ${dues.length} bill(s). <a class="link" href="#/bills?due=1">View due bills →</a></div>` : ''}
  <div class="grid2">
    <section class="panel"><div class="panel-head"><div><h2>Recent bills</h2><p>Last 8 bills. Open any bill to print it.</p></div><a class="link" href="#/bills">All bills →</a></div>
    ${recent.length ? `<div class="table-scroll"><table><thead><tr><th>Date / bill</th><th>Customer</th><th>Items</th><th>Total</th><th></th></tr></thead><tbody>
      ${recent.map(b => `<tr><td><b>${b.bill_date}</b><small>#${esc(b.bill_no)}</small></td><td>${esc(b.customer)}${b.gst_no ? `<small>${esc(b.gst_no)}</small>` : ''}</td><td>${b.items.length}</td><td>₹ ${m(totals(b.items).total)}</td><td><a class="link" href="#/bill/${b.id}">View</a></td></tr>`).join('')}
      </tbody></table></div>` : empty('No bills yet', 'Create your first bill and it will appear here.')}
    </section>
    <section class="panel"><div class="panel-head"><div><h2>Low stock</h2><p>Items at or below their low-stock limit.</p></div><a class="link" href="#/inventory">Inventory →</a></div>
    ${low.length ? `<ul class="stock-list">${low.map(p => `<li><div><b>${esc(p.name)}</b><small>${esc(p.unit)} · limit ${m(p.low_stock)}</small></div><span class="pill ${p.stock <= 0 ? 'bad' : ''}">${m(p.stock)} left</span></li>`).join('')}</ul>
      <p class="hint">Stock add karne ke liye Inventory me "Stock in" form use karein.</p>` : empty('Stock looks fine', 'No product is below its low-stock limit.')}
    </section>
  </div>`;
};

pages.bills = q => {
  const query = (q.get('q') || '').trim().toLowerCase(), onlyDue = q.get('due') === '1';
  let rows = [...db.bills].reverse().filter(b => !query || [b.bill_no, b.customer, b.gst_no].some(x => String(x).toLowerCase().includes(query)) || b.items.some(i => i.name.toLowerCase().includes(query)));
  if (onlyDue) rows = rows.filter(b => due(b) > 0.009);
  rows = rows.slice(0, 100);
  return `
  <section class="intro"><p class="eyebrow">BILLS</p><h1>All bills</h1><p class="sub">Search by bill number, customer, GSTIN or product. Latest bills first.</p></section>
  <section class="panel"><div class="panel-head list-head"><div><h2>${rows.length} bill(s)</h2><p>Open any bill to view or print it.</p></div>
    <form class="search" id="search"><input name="q" value="${esc(query)}" placeholder="Bill no, customer, product…"><button class="button secondary">Search</button>
      ${query || onlyDue ? '<a class="clear" href="#/bills">Clear</a>' : ''}${onlyDue ? '' : '<a class="clear" href="#/bills?due=1">Due only</a>'}</form></div>
  ${rows.length ? `<div class="table-scroll"><table><thead><tr><th>Date / bill</th><th>Customer</th><th>Items</th><th>Payment</th><th>Sales</th><th>GST</th><th>Total</th><th>Due</th><th>Profit</th><th></th></tr></thead><tbody>
    ${rows.map(b => { const t = totals(b.items), d = due(b); return `<tr><td><b>${b.bill_date}</b><small>#${esc(b.bill_no)}</small></td>
      <td>${esc(b.customer)}${b.gst_no ? `<small>${esc(b.gst_no)}</small>` : ''}</td><td>${b.items.length}</td>
      <td>${b.payment_mode}${b.payment_mode === 'Credit' ? '<small class="bad">Udhaar</small>' : ''}</td>
      <td>₹${m(t.taxable)}</td><td>₹${m(t.gst)}</td><td><b>₹${m(t.total)}</b></td>
      <td>${d > 0.009 ? `<b class="bad">₹${m(d)}</b>` : '—'}</td><td class="${t.profit >= 0 ? 'good' : 'bad'}">₹${m(t.profit)}</td>
      <td><a class="link" href="#/bill/${b.id}">View</a></td></tr>`; }).join('')}</tbody></table></div>`
    : empty(query ? 'No matching bill' : 'No bills yet', query ? 'Try another bill number, customer or product name.' : 'Create your first bill to see it here.')}
  </section>`;
};
pages.bills.after = () => $('search').addEventListener('submit', e => { e.preventDefault(); go('#/bills?q=' + encodeURIComponent(new FormData(e.target).get('q'))); });

// --- billing ---
let cart = [];
pages.billing = () => {
  const nextNo = String(Math.max(0, ...db.bills.map(b => parseInt(b.bill_no, 10) || 0)) + 1);
  const prods = [...db.products].sort((a, b) => a.name.localeCompare(b.name));
  return `
  <section class="intro"><p class="eyebrow">BILLING</p><h1>Create a bill</h1><p class="sub">Choose a product, set quantity and add it. GST, payment and totals calculate automatically.</p></section>
  <form id="bill-form" class="panel">
    <div class="form-grid">
      <label>Bill date<input type="date" id="bill-date" value="${today()}" required></label>
      <label>Bill number<input id="bill-no" value="${nextNo}" required></label>
      <label>Customer<input id="customer" placeholder="Walk-in"></label>
      <label>Customer GSTIN <span class="optional">optional</span><input id="gst-no" placeholder="27ABCDE1234F1Z5" maxlength="15"></label>
      <label class="wide">Notes <span class="optional">optional</span><input id="notes" placeholder="Short note"></label>
    </div>
    <div class="panel-sub"><h2>Add items</h2><div class="add-row">
      <label class="grow">Product<select id="product"><option value="">Select a product…</option>
        ${prods.map(p => `<option value="${p.id}">${esc(p.name)} — ₹${m(p.sell_price)}/${esc(p.unit)} · ${p.gst_rate}% GST</option>`).join('')}</select></label>
      <label>Quantity<input id="qty" type="number" min="0.01" step="0.01" value="1"></label>
      <label>Rate / unit ₹<input id="rate" type="number" min="0" step="0.01" value="0"></label>
      <label>Discount ₹<input id="discount" type="number" min="0" step="0.01" value="0"></label>
      <button type="button" class="button" id="add-item">Add item</button></div>
      <p class="hint">Rate ko bill ke time badal sakte hain. Product ka GST rate aur cost price Inventory se aata hai.</p></div>
    <div class="table-scroll"><table class="cart"><thead><tr><th>Item</th><th>Qty</th><th>Rate</th><th>Discount</th><th>Subtotal</th><th>GST</th><th>Total</th><th></th></tr></thead><tbody id="cart-body"></tbody></table></div>
    <div id="cart-empty" class="empty"><strong>Bill khali hai</strong><p>Upar se product choose karke "Add item" dabayein.</p></div>
    <div class="checkout-grid">
      <div class="pay-card"><h3>GST breakup <span class="pill">auto</span></h3>
        <table class="mini-table"><thead><tr><th>GST</th><th>Taxable</th><th>CGST</th><th>SGST</th></tr></thead><tbody id="gst-breakup"></tbody></table>
        <div class="calc"><div><span>Subtotal</span><b id="subtotal"></b></div><div><span>GST</span><b id="tax"></b></div>
          <div><span>Customer total</span><b id="grand"></b></div><div><span>Estimated profit</span><b id="profit"></b></div></div></div>
      <div class="pay-card"><h3>Payment</h3>
        <label>Payment mode<select id="payment-mode">${MODES.map(x => `<option>${x}</option>`).join('')}</select></label>
        <label>Amount received ₹<input id="amount-paid" type="number" min="0" step="0.01" value="0"></label>
        <div class="pay-line"><span>Change to return</span><b id="change"></b></div>
        <div class="pay-line"><span>Balance due</span><b id="due"></b></div>
        <p class="hint" id="pay-hint"></p>
        <button class="button big full">Save bill</button></div>
    </div>
  </form>`;
};
pages.billing.after = () => {
  let grand = 0, paidEdited = false;
  const rupees = v => '₹' + m(v);
  const selected = () => db.products.find(p => p.id === Number($('product').value));

  function updatePayment() {
    const mode = $('payment-mode').value, paid = $('amount-paid'), hint = $('pay-hint');
    if (mode === 'Credit') { paid.value = '0'; paid.readOnly = true; hint.textContent = 'Credit bill: poora amount balance due me jayega.'; }
    else if (mode === 'UPI' || mode === 'Card') { paid.value = grand.toFixed(2); paid.readOnly = true; hint.textContent = mode + ' par poora total received maana jayega.'; }
    else { paid.readOnly = false; if (!paidEdited) paid.value = grand.toFixed(2); hint.textContent = 'Cash me customer se mile amount bharein. Change auto calculate hoga.'; }
    const p = Number(paid.value) || 0;
    $('change').textContent = rupees(Math.max(0, p - grand));
    $('due').textContent = rupees(Math.max(0, grand - p));
  }
  function render() {
    $('cart-body').innerHTML = cart.map((it, n) => {
      const s = Math.max(0, taxable(it)), g = s * it.gst_rate / 100;
      const inp = f => `<td><input class="mini" type="number" min="${f === 'qty' ? '0.01' : '0'}" step="0.01" value="${it[f]}" data-i="${n}" data-f="${f}"></td>`;
      return `<tr><td><b>${esc(it.name)}</b><small>${it.gst_rate}% GST · ${esc(it.unit)}</small></td>${inp('qty')}${inp('rate')}${inp('discount')}
        <td>${rupees(s)}</td><td>${rupees(g)}</td><td><b>${rupees(s + g)}</b></td><td><button type="button" class="delete" data-rm="${n}">×</button></td></tr>`;
    }).join('');
    const t = totals(cart);
    const slabs = {};
    cart.forEach(i => { const s = slabs[i.gst_rate] = slabs[i.gst_rate] || { t: 0, g: 0 }; s.t += taxable(i); s.g += gstOf(i); });
    grand = t.total;
    $('subtotal').textContent = rupees(t.taxable); $('tax').textContent = rupees(t.gst); $('grand').textContent = rupees(t.total);
    $('profit').textContent = (t.profit < 0 ? '-' : '') + rupees(Math.abs(t.profit)); $('profit').className = t.profit < 0 ? 'bad' : 'good';
    const rates = Object.keys(slabs).map(Number).sort((a, b) => a - b);
    $('gst-breakup').innerHTML = rates.length ? rates.map(r => `<tr><td><b>${r}%</b></td><td>${rupees(slabs[r].t)}</td><td>${rupees(slabs[r].g / 2)}</td><td>${rupees(slabs[r].g / 2)}</td></tr>`).join('')
      : '<tr><td colspan="4">Add items to see the GST breakup.</td></tr>';
    $('cart-empty').style.display = cart.length ? 'none' : 'block';
    updatePayment();
  }

  $('product').addEventListener('change', () => { const p = selected(); if (p) $('rate').value = p.sell_price; });
  $('add-item').addEventListener('click', () => {
    const p = selected(), qty = num('qty'), rate = num('rate'), discount = num('discount');
    if (!p) return alert('Pehle product select karein.');
    if (qty <= 0) return alert('Quantity 0 se zyada honi chahiye.');
    if (discount > qty * rate) return alert('Discount line total se zyada nahi ho sakta.');
    cart.push({ product_id: p.id, name: p.name, unit: p.unit, hsn: p.hsn, qty, rate, discount, gst_rate: p.gst_rate, cost_price: p.cost_price });
    $('qty').value = 1; $('discount').value = 0; $('product').value = '';
    render();
  });
  $('payment-mode').addEventListener('change', () => { paidEdited = false; updatePayment(); });
  $('amount-paid').addEventListener('input', () => { paidEdited = true; updatePayment(); });
  $('cart-body').addEventListener('change', e => { const d = e.target.dataset; if (d.i === undefined) return; cart[d.i][d.f] = Number(e.target.value) || 0; render(); });
  $('cart-body').addEventListener('click', e => { const r = e.target.dataset.rm; if (r === undefined) return; cart.splice(Number(r), 1); render(); });

  $('bill-form').addEventListener('submit', e => {
    e.preventDefault();
    const bill_no = $('bill-no').value.trim(), bill_date = $('bill-date').value;
    const gst_no = $('gst-no').value.trim().toUpperCase();
    const bad = msg => flash(msg, 'error');
    if (!cart.length) return alert('Bill me kam se kam ek item add karein.');
    if (!bill_no || !bill_date) return bad('Bill number aur date zaroori hai.');
    if (gst_no && !GSTIN_RE.test(gst_no)) return bad('Customer GSTIN galat hai. 15 character ka format chahiye, jaise 27ABCDE1234F1Z5.');
    if (db.bills.some(b => b.bill_no === bill_no)) return bad(`Bill number ${bill_no} pehle se hai. Naya number use karein.`);
    if (cart.some(i => i.qty <= 0 || i.rate < 0 || i.discount < 0 || i.discount > i.qty * i.rate)) return bad('Item details galat hain. Quantity 0 se zyada aur discount line total se kam hona chahiye.');
    const mode = $('payment-mode').value, total = totals(cart).total;
    const paid = mode === 'Credit' ? 0 : mode === 'Cash' ? Math.max(0, num('amount-paid')) : total;
    const minus = [];
    cart.forEach(i => { const p = db.products.find(x => x.id === i.product_id); if (p) { p.stock -= i.qty; if (p.stock < 0) minus.push(p.name); } });
    const bill = { id: nid(), bill_no, bill_date, customer: $('customer').value.trim() || 'Walk-in', gst_no, notes: $('notes').value.trim(),
      payment_mode: mode, amount_paid: paid, change_due: Math.max(0, paid - total), items: cart.map(i => ({ ...i })) };
    db.bills.push(bill);
    cart = [];
    save();
    flash(`Bill #${bill_no} save ho gaya.` + (minus.length ? ' Stock minus ho gaya: ' + minus.join(', ') + '.' : ''), minus.length ? 'error' : 'success');
    go('#/bill/' + bill.id);
  });
  render();
};

// --- invoice ---
pages.bill = (q, id) => {
  const b = db.bills.find(x => x.id === Number(id));
  if (!b) return empty('Bill nahi mila', '<a class="link" href="#/bills">Bills par wapas jayein</a>');
  const s = db.settings, t = totals(b.items), d = t.total - b.amount_paid;
  return `
  <div class="actions no-print"><a class="button secondary" href="#/billing">+ New bill</a><a class="button secondary" href="#/">Dashboard</a>
    <button class="button" onclick="window.print()">Print bill</button><button class="button danger" id="del">Delete bill</button></div>
  <section class="invoice">
    <div class="invoice-head"><div><h1>${esc(s.store_name || 'My Store')}</h1>${s.address ? `<p>${esc(s.address)}</p>` : ''}${s.phone ? `<p>Phone: ${esc(s.phone)}</p>` : ''}${s.gstin ? `<p>GSTIN: ${esc(s.gstin)}</p>` : ''}</div>
      <div class="invoice-title"><span>TAX INVOICE</span><b>#${esc(b.bill_no)}</b><small>${b.bill_date}</small></div></div>
    <div class="invoice-meta"><div><span>Billed to</span><b>${esc(b.customer)}</b>${b.gst_no ? `<small>GSTIN: ${esc(b.gst_no)}</small>` : ''}</div>
      <div><span>Bill date</span><b>${b.bill_date}</b></div><div><span>Items</span><b>${b.items.length}</b></div></div>
    <div class="table-scroll"><table class="invoice-table"><thead><tr><th>#</th><th>Item</th><th>HSN</th><th>Qty</th><th>Rate</th><th>Disc.</th><th>Taxable</th><th>GST</th><th>Amount</th></tr></thead><tbody>
      ${b.items.map((i, n) => `<tr><td>${n + 1}</td><td><b>${esc(i.name)}</b><small>${esc(i.unit)}</small></td><td>${esc(i.hsn || '-')}</td><td>${m(i.qty)}</td><td>₹${m(i.rate)}</td><td>₹${m(i.discount)}</td>
        <td>₹${m(taxable(i))}</td><td>${i.gst_rate}%<small>₹${m(gstOf(i))}</small></td><td><b>₹${m(taxable(i) + gstOf(i))}</b></td></tr>`).join('')}</tbody></table></div>
    <div class="invoice-foot"><div class="invoice-note">${b.notes ? `<p><b>Note:</b> ${esc(b.notes)}</p>` : ''}<p>${esc(s.invoice_note)}</p><small>This is a computer-generated bill.</small></div>
      <div class="invoice-totals"><div><span>Taxable amount</span><b>₹${m(t.taxable)}</b></div><div><span>CGST</span><b>₹${m(t.gst / 2)}</b></div><div><span>SGST</span><b>₹${m(t.gst / 2)}</b></div>
        <div class="grand"><span>Total payable</span><b>₹${m(t.total)}</b></div></div></div>
    <div class="invoice-payment"><div><span>Payment mode</span><b>${b.payment_mode}</b></div><div><span>Amount paid</span><b>₹${m(b.amount_paid)}</b></div>
      ${b.change_due > 0 ? `<div><span>Change returned</span><b>₹${m(b.change_due)}</b></div>` : ''}${d > 0.009 ? `<div><span>Balance due</span><b class="bad">₹${m(d)}</b></div>` : ''}</div>
    ${d > 0.009 ? `<form id="pay" class="actions no-print" style="margin-top:12px"><input type="number" id="pay-amt" min="0.01" max="${d.toFixed(2)}" step="0.01" value="${d.toFixed(2)}" required><button class="button">Receive payment</button></form>` : ''}
    <div class="signature"><span>For ${esc(s.store_name || 'My Store')}</span><span>Authorised signatory</span></div>
  </section>`;
};
pages.bill.after = (q, id) => {
  const b = db.bills.find(x => x.id === Number(id));
  if (!b) return;
  $('del').addEventListener('click', () => {
    if (!confirm('Yeh bill delete karein? Stock wapas add ho jayega.')) return;
    b.items.forEach(i => { const p = db.products.find(x => x.id === i.product_id); if (p) p.stock += i.qty; });
    db.bills = db.bills.filter(x => x !== b);
    save();
    flash(`Bill #${b.bill_no} delete ho gaya aur stock wapas add hua.`);
    go('#/');
  });
  const pay = $('pay');
  if (pay) pay.addEventListener('submit', e => {
    e.preventDefault();
    const amt = Math.min(num('pay-amt'), due(b));
    if (amt <= 0) return flash('Valid amount daalein.', 'error');
    b.amount_paid += amt;
    save();
    route();
    flash(`₹${m(amt)} payment mil gayi.`);
  });
};

// --- inventory ---
pages.inventory = () => {
  const ps = [...db.products].sort((a, b) => a.name.localeCompare(b.name));
  const buys = [...db.purchases].reverse().slice(0, 15);
  return `
  <section class="intro"><p class="eyebrow">INVENTORY</p><h1>Products and stock</h1><p class="sub">Add products, set prices and GST, and record stock coming into the store.</p></section>
  <section class="stats three">
    <div class="stat"><span>Products</span><strong>${ps.length}</strong><small>Total product list</small></div>
    <div class="stat"><span>Stock value (at cost)</span><strong>₹ ${m(sum(ps, p => p.stock * p.cost_price))}</strong><small>Current stock × cost price</small></div>
    <div class="stat"><span>Low / out of stock</span><strong>${ps.filter(p => p.stock <= 0).length}</strong><small>Stock 0 or below</small></div></section>
  <div class="grid2">
    <section class="panel"><div class="panel-head"><div><h2 id="form-title">Add a product</h2><p>Save a new item, or edit an existing one from the list below.</p></div></div>
      <form class="form-grid compact" id="product-form"><input type="hidden" id="p-id">
        <label class="wide">Product name<input id="p-name" placeholder="e.g. Sugar" required></label>
        <label>Unit<input id="p-unit" value="kg" placeholder="kg / pc / litre"></label>
        <label>HSN code<input id="p-hsn" placeholder="e.g. 1006"><small class="hint" id="hsn-hint">Naam ya HSN likhte hi GST rate suggest hoga (Indian rules).</small></label>
        <label>Cost price ₹<input id="p-cost" type="number" min="0" step="0.01" value="0"></label>
        <label>Selling price ₹<input id="p-sell" type="number" min="0" step="0.01" value="0"></label>
        <label>GST rate<select id="p-rate">${GST_RATES.map(r => `<option value="${r}">${r}%</option>`).join('')}</select></label>
        <label>Stock now<input id="p-stock" type="number" step="0.01" value="0"></label>
        <label>Low stock alert<input id="p-low" type="number" min="0" step="0.01" value="5"></label>
        <div class="wide form-action"><button class="button">Save product</button><button type="button" class="button secondary" id="p-reset">New product</button></div></form></section>
    <section class="panel"><div class="panel-head"><div><h2>Stock in</h2><p>Purchases add stock and update the cost price.</p></div></div>
      <form class="form-grid compact" id="buy-form">
        <label class="wide">Product<select id="b-product" required><option value="">Select product…</option>${ps.map(p => `<option value="${p.id}">${esc(p.name)} (${m(p.stock)} ${esc(p.unit)} left)</option>`).join('')}</select></label>
        <label>Quantity<input id="b-qty" type="number" min="0.01" step="0.01" value="1" required></label>
        <label>Cost / unit ₹<input id="b-cost" type="number" min="0" step="0.01" value="0" required></label>
        <label>Supplier<input id="b-supplier" placeholder="optional"></label>
        <label>Date<input id="b-date" type="date" value="${today()}" required></label>
        <div class="wide form-action"><button class="button">Add stock</button></div></form></section></div>
  <section class="panel"><div class="panel-head"><div><h2>Product list</h2><p>Edit a product to change its price, GST rate or stock.</p></div></div>
    <div class="table-scroll"><table><thead><tr><th>Product</th><th>Cost</th><th>Sell</th><th>GST</th><th>Stock</th><th>Low at</th><th></th></tr></thead><tbody>
      ${ps.map(p => `<tr><td><b>${esc(p.name)}</b><small>${esc(p.unit)}${p.hsn ? ' · HSN ' + esc(p.hsn) : ''}</small></td><td>₹${m(p.cost_price)}</td><td>₹${m(p.sell_price)}</td><td>${p.gst_rate}%</td>
        <td class="${p.stock <= p.low_stock ? 'bad' : ''}">${m(p.stock)} ${esc(p.unit)}</td><td>${m(p.low_stock)}</td>
        <td class="row-actions"><button type="button" class="link" data-edit="${p.id}">Edit</button><button type="button" class="delete" data-del="${p.id}">×</button></td></tr>`).join('')}</tbody></table></div></section>
  <section class="panel"><div class="panel-head"><div><h2>Recent purchases</h2><p>Last 15 stock entries.</p></div></div>
    ${buys.length ? `<div class="table-scroll"><table><thead><tr><th>Date</th><th>Product</th><th>Qty</th><th>Cost / unit</th><th>Supplier</th></tr></thead><tbody>
      ${buys.map(x => { const p = db.products.find(y => y.id === x.product_id); return `<tr><td>${x.purchase_date}</td><td>${p ? esc(p.name) : 'Deleted product'}</td><td>${m(x.qty)} ${p ? esc(p.unit) : ''}</td><td>₹${m(x.cost_price)}</td><td>${esc(x.supplier || '—')}</td></tr>`; }).join('')}</tbody></table></div>`
      : empty('No purchases yet', 'Use the Stock in form to add your first stock.')}</section>`;
};
pages.inventory.after = () => {
  const suggest = () => {
    const name = $('p-name').value.toLowerCase(), hsn = $('p-hsn').value.trim();
    const rule = GST_RULES.find(r => r.names.some(n => name.includes(n))) || GST_RULES.find(r => r.hsn && hsn.startsWith(r.hsn));
    if (rule) { $('p-rate').value = String(rule.rate); $('hsn-hint').textContent = rule.note + ' · ' + rule.rate + '% GST auto-set.'; }
    else $('hsn-hint').textContent = 'Koi rule nahi mila. Rate khud check karein (22 Sep 2025 slabs).';
  };
  $('p-name').addEventListener('input', suggest);
  $('p-hsn').addEventListener('input', suggest);
  $('p-reset').addEventListener('click', route);
  $('b-product').addEventListener('change', () => { const p = db.products.find(x => x.id === Number($('b-product').value)); if (p) $('b-cost').value = p.cost_price; });

  $('product-form').addEventListener('submit', e => {
    e.preventDefault();
    const id = Number($('p-id').value), name = $('p-name').value.trim();
    const p = { name, unit: $('p-unit').value.trim() || 'pc', hsn: $('p-hsn').value.trim(), cost_price: num('p-cost'), sell_price: num('p-sell'), gst_rate: num('p-rate'), stock: num('p-stock'), low_stock: num('p-low') };
    if (!name || Math.min(p.cost_price, p.sell_price, p.low_stock) < 0 || !GST_RATES.includes(p.gst_rate)) return flash('Product details check karein. Negative price nahi, aur GST sirf 0/5/18/40% ho sakta hai.', 'error');
    if (db.products.some(x => x.name.toLowerCase() === name.toLowerCase() && x.id !== id)) return flash('Is naam ka product pehle se hai. Edit karke update karein.', 'error');
    if (id) Object.assign(db.products.find(x => x.id === id), p); else db.products.push({ id: nid(), ...p });
    save();
    route();
    flash(name + (id ? ' update ho gaya.' : ' product list me add ho gaya.'));
  });
  $('buy-form').addEventListener('submit', e => {
    e.preventDefault();
    const p = db.products.find(x => x.id === Number($('b-product').value)), qty = num('b-qty'), cost = num('b-cost');
    if (!p || qty <= 0 || cost < 0) return flash('Purchase details check karein: product, date, quantity aur cost zaroori hai.', 'error');
    db.purchases.push({ id: nid(), purchase_date: $('b-date').value, product_id: p.id, qty, cost_price: cost, supplier: $('b-supplier').value.trim() });
    p.stock += qty;
    p.cost_price = cost;
    save();
    route();
    flash(`${qty} ${p.unit} ${p.name} stock me add ho gaya.`);
  });
  $('app').addEventListener('click', e => {
    const ed = e.target.dataset.edit, dl = e.target.dataset.del;
    if (ed) {
      const p = db.products.find(x => x.id === Number(ed));
      $('p-id').value = p.id; $('p-name').value = p.name; $('p-unit').value = p.unit; $('p-hsn').value = p.hsn; $('p-cost').value = p.cost_price;
      $('p-sell').value = p.sell_price; $('p-rate').value = p.gst_rate; $('p-stock').value = p.stock; $('p-low').value = p.low_stock;
      $('form-title').textContent = 'Edit product';
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
    if (dl) {
      const id = Number(dl);
      if (db.bills.some(b => b.items.some(i => i.product_id === id)) || db.purchases.some(x => x.product_id === id)) return flash('Yeh product bills/purchases me use hua hai, isliye delete nahi kar sakte.', 'error');
      if (!confirm('Product delete karein?')) return;
      db.products = db.products.filter(x => x.id !== id);
      save();
      route();
      flash('Product delete ho gaya.');
    }
  });
};

// --- reports ---
pages.reports = q => {
  const month = /^\d{4}-\d{2}$/.test(q.get('month') || '') ? q.get('month') : today().slice(0, 7);
  const { bills, lines } = period(month), t = aggregate(lines, bills.length);
  const group = key => { const g = {}; lines.forEach(l => { const k = key(l); (g[k] = g[k] || []).push(l); }); return Object.entries(g); };
  const nBills = ls => new Set(ls.map(l => l.b.id)).size;
  const days = group(l => l.b.bill_date).sort().reverse();
  const slabs = group(l => l.i.gst_rate).sort((a, b) => a[0] - b[0]);
  const top = group(l => l.i.name).map(([n, ls]) => ({ n, qty: sum(ls, l => l.i.qty), sales: sum(ls, l => taxable(l.i)), profit: sum(ls, l => profitOf(l.i)) })).sort((a, b) => b.sales - a.sales).slice(0, 10);
  const pays = group(l => l.b.payment_mode).map(([k, ls]) => ({ k, bills: nBills(ls), sales: sum(ls, l => taxable(l.i)), gst: sum(ls, l => gstOf(l.i)) })).sort((a, b) => b.sales - a.sales);
  const cls = v => v >= 0 ? 'good' : 'bad';
  const tbl = (head, rows, none) => rows.length ? `<div class="table-scroll"><table><thead><tr>${head.map(h => `<th>${h}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>` : none;
  return `
  <section class="intro"><p class="eyebrow">REPORTS</p><h1>Monthly report</h1><p class="sub">Sales, GST and profit for one month. Pick a month to see its numbers.</p></section>
  <div class="actions"><form class="month-form" id="month-form"><label>Month<input type="month" name="month" value="${month}"></label><button class="button secondary">Show report</button></form>
    <button class="button secondary" id="csv">Download CSV</button><button class="button" onclick="window.print()">Print report</button></div>
  <section class="stats four">
    <div class="stat"><span>Bills</span><strong>${t.bills}</strong><small>In ${month}</small></div>
    <div class="stat"><span>Sales before GST</span><strong>₹ ${m(t.sales)}</strong><small>Taxable amount</small></div>
    <div class="stat"><span>GST collected</span><strong>₹ ${m(t.gst)}</strong><small>CGST + SGST</small></div>
    <div class="stat"><span>Gross profit</span><strong class="${cls(t.profit)}">₹ ${m(t.profit)}</strong><small>Before rent and other costs</small></div></section>
  <div class="grid2">
    <section class="panel"><div class="panel-head"><div><h2>GST by rate</h2><p>Taxable value and tax for each GST slab.</p></div></div>
      ${tbl(['GST rate', 'Taxable value', 'CGST', 'SGST', 'Total GST'], slabs.map(([r, ls]) => { const g = sum(ls, l => gstOf(l.i)); return `<tr><td><b>${r}%</b></td><td>₹${m(sum(ls, l => taxable(l.i)))}</td><td>₹${m(g / 2)}</td><td>₹${m(g / 2)}</td><td><b>₹${m(g)}</b></td></tr>`; }), empty('No sales this month', 'GST details will appear after the first bill.'))}</section>
    <section class="panel"><div class="panel-head"><div><h2>Top products</h2><p>Best sellers by sales value this month.</p></div></div>
      ${tbl(['Product', 'Qty', 'Sales', 'Profit'], top.map(p => `<tr><td>${esc(p.n)}</td><td>${m(p.qty)}</td><td>₹${m(p.sales)}</td><td class="${cls(p.profit)}">₹${m(p.profit)}</td></tr>`), empty('Nothing sold yet', 'Top products will show after billing.'))}</section></div>
  <section class="panel"><div class="panel-head"><div><h2>Day by day</h2><p>Daily totals for ${month}.</p></div></div>
    ${tbl(['Date', 'Bills', 'Sales', 'GST', 'Profit'], days.map(([d, ls]) => { const p = sum(ls, l => profitOf(l.i)); return `<tr><td><b>${d}</b></td><td>${nBills(ls)}</td><td>₹${m(sum(ls, l => taxable(l.i)))}</td><td>₹${m(sum(ls, l => gstOf(l.i)))}</td><td class="${cls(p)}">₹${m(p)}</td></tr>`; }), empty('No bills in ' + month, 'Choose another month or create a bill first.'))}</section>
  <section class="panel"><div class="panel-head"><div><h2>Payment modes</h2><p>Cash, UPI, card and credit totals for ${month}.</p></div></div>
    ${tbl(['Mode', 'Bills', 'Sales', 'GST', 'Total billed'], pays.map(p => `<tr><td><b>${p.k}</b>${p.k === 'Credit' ? '<small class="bad">Udhaar / due</small>' : ''}</td><td>${p.bills}</td><td>₹${m(p.sales)}</td><td>₹${m(p.gst)}</td><td><b>₹${m(p.sales + p.gst)}</b></td></tr>`), empty('No payments this month', 'Payment totals will appear after the first bill.'))}</section>`;
};
pages.reports.after = () => {
  $('month-form').addEventListener('submit', e => { e.preventDefault(); go('#/reports?month=' + new FormData(e.target).get('month')); });
  $('csv').addEventListener('click', () => {
    const month = new FormData($('month-form')).get('month');
    const rows = [['Date', 'Bill no', 'Customer', 'GSTIN', 'Product', 'Qty', 'Rate', 'Discount', 'GST %', 'GST amount', 'Line total', 'Profit']];
    period(month).lines.forEach(({ b, i }) => rows.push([b.bill_date, b.bill_no, b.customer, b.gst_no, i.name, i.qty, i.rate.toFixed(2), i.discount.toFixed(2), i.gst_rate, gstOf(i).toFixed(2), (taxable(i) + gstOf(i)).toFixed(2), profitOf(i).toFixed(2)]));
    download(`gst-register-${month}.csv`, '﻿' + rows.map(r => r.map(c => `"${String(c).replace(/"/g, '""')}"`).join(',')).join('\n'), 'text/csv');
  });
};

// --- settings ---
pages.settings = () => {
  const s = db.settings;
  return `
  <section class="intro"><p class="eyebrow">SETTINGS</p><h1>Store details</h1><p class="sub">These details print on every bill. Keep them short and correct.</p></section>
  <section class="panel narrow"><form class="form-grid" id="store-form">
    <label class="wide">Store name<input id="s-name" value="${esc(s.store_name)}" required></label>
    <label class="wide">Address<input id="s-address" value="${esc(s.address)}" placeholder="Shop address"></label>
    <label>Phone<input id="s-phone" value="${esc(s.phone)}" placeholder="Mobile number"></label>
    <label>GSTIN<input id="s-gstin" value="${esc(s.gstin)}" placeholder="Your GST number" maxlength="15"></label>
    <label class="wide">Invoice footer note<input id="s-note" value="${esc(s.invoice_note)}"></label>
    <div class="wide form-action"><button class="button">Save details</button></div></form></section>
  <section class="panel narrow"><div class="panel-head"><div><h2>GitHub sync</h2><p>Data is saved in the <b>data</b> branch of this repo (db.json).</p></div></div>
    <form class="form-grid" id="sync-form">
      <label>Repo owner<input id="y-owner" value="${esc(sync.owner)}"></label>
      <label>Repo name<input id="y-repo" value="${esc(sync.repo)}"></label>
      <label class="wide">GitHub token <span class="optional">fine-grained, Contents: read &amp; write on this repo only</span><input id="y-token" type="password" value="${esc(sync.token)}" placeholder="github_pat_…" autocomplete="off"></label>
      <div class="wide form-action"><button class="button">Save &amp; sync</button><button type="button" class="button secondary" id="pull">Pull from GitHub</button></div></form>
    <p class="hint">Token sirf is browser me save hota hai. Bina token ke app local rehti hai. Repo public hai, isliye <b>data branch</b> bhi sabko dikhegi.</p></section>
  <section class="panel narrow"><div class="panel-head"><div><h2>Backup</h2><p>Download or restore all data as one JSON file.</p></div></div>
    <div class="actions"><button class="button secondary" id="bk">Download backup</button>
      <label class="button secondary">Restore backup<input type="file" id="rs" accept=".json" hidden></label></div></section>`;
};
pages.settings.after = () => {
  $('store-form').addEventListener('submit', e => {
    e.preventDefault();
    const gstin = $('s-gstin').value.trim().toUpperCase();
    if (gstin && !GSTIN_RE.test(gstin)) return flash('Store GSTIN galat hai. 15 character ka format chahiye, jaise 27ABCDE1234F1Z5.', 'error');
    db.settings = { store_name: $('s-name').value.trim() || 'My Store', address: $('s-address').value.trim(), phone: $('s-phone').value.trim(), gstin, invoice_note: $('s-note').value.trim() };
    save();
    route();
    flash('Store details save ho gaye. Invoice par yehi details dikhengi.');
  });
  $('sync-form').addEventListener('submit', async e => {
    e.preventDefault();
    Object.assign(sync, { owner: $('y-owner').value.trim(), repo: $('y-repo').value.trim(), token: $('y-token').value.trim() });
    await pull();
    await push();
    route();
    flash(sync.error ? 'Sync error: ' + sync.error : 'Sync ho gaya.', sync.error ? 'error' : 'success');
  });
  $('pull').addEventListener('click', async () => {
    if (sync.dirty && !confirm('Local unsynced changes hain. Pull karne se wo override honge. Continue?')) return;
    sync.dirty = false;
    await pull();
    route();
    flash(sync.error ? 'Pull error: ' + sync.error : 'GitHub se data aa gaya.', sync.error ? 'error' : 'success');
  });
  $('bk').addEventListener('click', () => download(`register-backup-${today()}.json`, JSON.stringify(db, null, 2), 'application/json'));
  $('rs').addEventListener('change', async e => {
    try {
      const d = JSON.parse(await e.target.files[0].text());
      if (!d.products || !d.bills) throw new Error('bad file');
      if (!confirm('Current data replace ho jayega. Continue?')) return;
      db = d;
      save();
      route();
      flash('Backup restore ho gaya.');
    } catch { flash('Yeh valid backup file nahi hai.', 'error'); }
  });
};

// --- guide ---
pages.guide = () => `
  <section class="intro"><p class="eyebrow">GUIDE</p><h1>How to use this register</h1><p class="sub">Pehli baar use kar rahe hain? Neeche ke steps follow karein.</p></section>
  <section class="panel"><h2>Quick start</h2><ol>
    <li><b>Settings</b> me store name, address, phone aur GSTIN bharein. Yeh invoice par print hota hai.</li>
    <li><b>Settings → GitHub sync</b> me token daalein taaki data GitHub repo me save ho (optional).</li>
    <li><b>Inventory</b> me products add/edit karein. Naam ya HSN likhte hi GST rate auto-set hota hai (0%, 5%, 18%, 40%).</li>
    <li>Maal aaye to Inventory ka <b>Stock in</b> form use karein. Stock aur cost price update ho jata hai.</li>
    <li><b>New bill</b> me product choose karo, qty/rate/discount daalo, <b>Add item</b> dabao. GST, CGST/SGST aur total auto aate hain.</li>
    <li>Payment mode chuno (Cash / UPI / Card / Credit) aur <b>Save bill</b>. Invoice se print karo.</li></ol></section>
  <div class="grid2">
    <section class="panel"><h2>Payment rules</h2><ul>
      <li><b>Cash</b>: amount received daalo. Zyada diya to change dikhta hai, kam diya to balance due.</li>
      <li><b>UPI / Card</b>: poora total paid maana jata hai.</li>
      <li><b>Credit (udhaar)</b>: poora amount due. Invoice par <b>Receive payment</b> se baad me le sakte hain.</li>
      <li>Dashboard par pending udhaar dikhta hai; Bills page par <b>Due only</b> filter hai.</li></ul></section>
    <section class="panel"><h2>GST formulas</h2><ul>
      <li>Taxable = Qty × Rate − Discount</li><li>GST = Taxable × GST% ÷ 100 (CGST = SGST = GST ÷ 2)</li>
      <li>Total = Taxable + GST</li><li>Profit = Taxable − (Cost price × Qty)</li><li>Sirf same-state sale (CGST+SGST). IGST abhi nahi.</li></ul></section></div>
  <div class="grid2">
    <section class="panel"><h2>Data &amp; backup</h2><ul>
      <li>Data pehle browser me save hota hai, phir (token ho to) GitHub ke <b>data</b> branch me.</li>
      <li>Doosre device par wahi owner/repo/token daal ke <b>Pull from GitHub</b> karein.</li>
      <li>Settings me <b>Download backup</b> se JSON file rakhein.</li>
      <li>Reports se month ka <b>CSV</b> download karein.</li></ul></section>
    <section class="panel"><h2>Common problems</h2><ul>
      <li><b>"Bill number pehle se hai"</b>: har bill ka number alag hona chahiye.</li>
      <li><b>"GSTIN galat hai"</b>: 15 character, jaise 27ABCDE1234F1Z5.</li>
      <li><b>Stock minus</b>: stock se zyada becha; Inventory me stock add karein.</li>
      <li><b>Sync error: bad token</b>: token expire ya galat hai, naya banakar Settings me daalein.</li>
      <li><b>Galat bill</b>: delete karo (stock wapas aata hai) aur dobara banao.</li></ul></section></div>`;

// ---------- router ----------
function route() {
  const [path, query = ''] = location.hash.slice(2).split('?');
  const [name, id] = path.split('/');
  const page = pages[name] || pages[''];
  const q = new URLSearchParams(query);
  $('app').replaceWith(Object.assign(document.createElement('div'), { id: 'app' }));
  $('app').innerHTML = page(q, id);
  if (page.after) page.after(q, id);
  const active = pages[name] ? (name === 'bill' ? 'bills' : name) : '';
  document.querySelectorAll('#nav a').forEach(a => a.classList.toggle('active', a.dataset.p === active));
  const title = db.settings.store_name || 'GST Store Register';
  $('store-name').textContent = title;
  document.title = title;
  showSync();
}
window.addEventListener('hashchange', () => {
  if (Date.now() - flashAt > 500) $('flash').innerHTML = '';
  route();
  window.scrollTo(0, 0);
});
route();
pull().then(route);
