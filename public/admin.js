import { THREE, buildBody, buildGarment, disposeTree, rig, SKIN, setImageResolver, graphicAt } from './engine.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const money = n => 'RM ' + (n % 1 ? Number(n).toFixed(2) : n);
let me = null, products = [], brands = [], models = [], tryonOn = false;

/* ---------- api ---------- */
async function api(method, url, body) {
  const r = await fetch(url, { method, headers: { 'Content-Type': 'application/json', 'X-Maka': '1' }, body: body ? JSON.stringify(body) : undefined, credentials: 'same-origin' });
  const j = await r.json().catch(() => ({}));
  if (r.status === 401 && url !== '/api/login') { showLogin(); throw new Error('Your session ended. Please sign in again.'); }
  if (!r.ok) throw new Error(j.error || 'Something went wrong. Try again.');
  return j;
}
let tt; function toast(m, bad) { const t = $('#toast'); t.textContent = m; t.className = 'on' + (bad ? ' bad' : ''); clearTimeout(tt); tt = setTimeout(() => { t.className = ''; setTimeout(() => { if (!t.className) t.textContent = ''; }, 300); }, bad ? 4000 : 2200); }
// two-step delete buttons instead of a browser confirm box
function armed(btn, label = 'Tap again to delete') {
  if (btn.classList.contains('arm')) return true;
  const old = btn.textContent; btn.classList.add('arm'); btn.textContent = label;
  setTimeout(() => { btn.classList.remove('arm'); btn.textContent = old; }, 4000);
  return false;
}

/* ---------- sign in ---------- */
function showLogin() { $('#app').hidden = true; $('#editor').hidden = true; $('#login').hidden = false; $('#le').focus(); }
$('#loginForm').onsubmit = async e => {
  e.preventDefault(); $('#lerr').textContent = ''; $('#lbtn').disabled = true;
  try { const r = await api('POST', '/api/login', { email: $('#le').value, password: $('#lp').value }); me = r.user; $('#lp').value = ''; await startApp(); }
  catch (err) { $('#lerr').textContent = err.message; }
  $('#lbtn').disabled = false;
};
$('#outBtn').onclick = async () => { await api('POST', '/api/logout').catch(() => { }); me = null; showLogin(); };
$('#pwBtn').onclick = () => { $('#pwErr').textContent = ''; $('#pwCur').value = $('#pwNew').value = ''; $('#pwDlg').showModal(); };
$('#pwSave').onclick = async e => {
  e.preventDefault();
  try { await api('POST', '/api/me/password', { current: $('#pwCur').value, next: $('#pwNew').value }); $('#pwDlg').close(); toast('Password changed.'); }
  catch (err) { $('#pwErr').textContent = err.message; }
};

async function startApp() {
  $('#login').hidden = true; $('#app').hidden = false;
  $('#whoName').textContent = (me.name || me.email) + ' · ' + me.role;
  $('#tabPeople').hidden = me.role !== 'admin';
  await loadAll(); showTab('pieces');
}
async function loadAll() {
  const c = await api('GET', '/api/catalog'); brands = c.brands; models = c.models || []; tryonOn = !!c.tryon;
  products = await api('GET', '/api/admin/products');
  $('#pbrand').innerHTML = '<option value="">All labels</option>' + brands.map(b => `<option value="${b.id}">${esc(b.name)}</option>`).join('');
  renderPieces(); renderLabels();
}
function showTab(t) {
  document.querySelectorAll('[data-tab]').forEach(b => b.setAttribute('aria-selected', String(b.dataset.tab === t)));
  for (const id of ['pieces', 'labels', 'models', 'people']) $('#tab-' + id).hidden = id !== t;
  if (t === 'people') loadPeople();
  if (t === 'models') renderModels();
}
document.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => showTab(b.dataset.tab));

/* ---------- pieces list ---------- */
const bname = id => (brands.find(b => b.id === id) || { name: id }).name;
function renderPieces() {
  const q = $('#pq').value.trim().toLowerCase(), cat = $('#pcat').value, br = $('#pbrand').value;
  const list = products.filter(p => (!cat || p.cat === cat) && (!br || p.brand === br) && (p.name + ' ' + bname(p.brand)).toLowerCase().includes(q));
  $('#plist').innerHTML = list.length ? list.map(p => {
    const so = p.colors.every(c => c.soldOut);
    return `<button class="rowi" data-edit="${p.id}">
      <span class="thumb">${p.photos && p.photos.length ? `<img src="/img/${p.photos[0]}" alt="">` : `<i style="${p.colors[0].pattern ? `background:url(/img/${p.colors[0].pattern}) center/cover` : `background:${p.colors[0].hex}`}"></i>`}</span>
      <span><b>${esc(p.name)}</b><small>${esc(bname(p.brand))} · ${p.cat} · ${p.colors.length} colour${p.colors.length > 1 ? 's' : ''}${p.graphics && p.graphics.length ? ` · ${p.graphics.length} graphic${p.graphics.length > 1 ? 's' : ''}` : ''}</small></span>
      <span class="pills">${so ? '<span class="pill so">Sold out</span>' : ''} ${p.best ? '<span class="pill">Best seller</span>' : ''}</span>
      <span class="price">${money(p.price)}</span></button>`;
  }).join('') : '<p class="empty">No pieces match. Clear the search or add a new piece.</p>';
}
['#pq', '#pcat', '#pbrand'].forEach(s => $(s).addEventListener('input', renderPieces));
$('#plist').onclick = e => { const b = e.target.closest('[data-edit]'); if (b) openEditor(products.find(p => p.id === b.dataset.edit)); };
$('#addPiece').onclick = () => openEditor(null);

/* ---------- editor ---------- */
const STYLE_OPTS = {
  Shirts: [['tee', 'T-shirt'], ['lstee', 'Long-sleeve tee'], ['longsleeve', 'Long sleeve / shirt'], ['hoodie', 'Hoodie']],
  Jackets: [['coach', 'Coach jacket'], ['hoodie', 'Hoodie / zip'], ['longsleeve', 'Overshirt'], ['biker', 'Leather biker jacket']],
  Pants: [['straight', 'Straight'], ['wide', 'Wide / cargo'], ['relaxed', 'Relaxed work pant'], ['shorts', 'Shorts']],
  Hats: [['cap', 'Curved cap'], ['fitted', 'Fitted, flat brim'], ['bucket', 'Bucket hat']]
};
const FABRICS = [['jersey', 'Cotton jersey (tees)'], ['linen', 'Linen / oxford'], ['fleece', 'Fleece (hoodies)'], ['nylon', 'Nylon (jackets)'], ['cord', 'Corduroy'], ['denim', 'Denim'], ['twill', 'Twill / chino'], ['canvas', 'Canvas / cargo'], ['leather', 'Leather (jackets)']];
const FITS = [['slim', 'Slim', 'Close to the body'], ['regular', 'Regular', 'Classic tee fit'], ['relaxed', 'Relaxed', 'Roomy, boxy'], ['oversized', 'Oversized', 'Big and dropped']];
const PLACES_BY = {
  top: [['front', 'Front'], ['back', 'Back'], ['left-sleeve', 'Left sleeve'], ['right-sleeve', 'Right sleeve'], ['left-side', 'Left side'], ['right-side', 'Right side']],
  bottom: [['front', 'Front'], ['back', 'Back'], ['left-leg', 'Left leg'], ['right-leg', 'Right leg']],
  hat: [['front', 'Front'], ['back', 'Back'], ['left', 'Left side'], ['right', 'Right side']]
};
const SLOT_OF_CAT = { Shirts: 'top', Jackets: 'top', Pants: 'bottom', Hats: 'hat' };
const placesFor = () => PLACES_BY[SLOT_OF_CAT[cur.cat]];
// shape sliders per kind of piece: [key, label, min, max]
const SHAPES = {
  top: [['sleeveLen', 'Sleeve length', 0.5, 1.8], ['sleeveW', 'Sleeve width', 0.75, 1.5]],
  bottom: [['legW', 'Leg width', 0.8, 1.5], ['hemW', 'Hem: tapered ↔ flared', 0.7, 1.6]],
  hat: [['crownH', 'Crown height', 0.8, 1.25], ['brimL', 'Brim length', 0.6, 1.5], ['brimCurve', 'Brim curve', 0, 2.2]]
};
const pct = v => Math.round(v * 100) + '%';
const POS = [['chest', 'Chest height'], ['center', 'Middle'], ['low', 'Low, near hem']];
$('#fFabric').innerHTML = FABRICS.map(([v, l]) => `<option value="${v}">${l}</option>`).join('');
let cur = null, editingId = null, dirty = false, pvColor = 0;
const blank = () => ({ name: '', brand: (brands.find(b => b.id === 'maka') || brands[0] || {}).id, cat: 'Shirts', style: 'tee', fabric: 'jersey', fit: 'relaxed', price: '', was: '', desc: '', best: 0, colors: [{ name: 'Black', hex: '#1b1b1d', soldOut: false }], photos: [], graphics: [] });

function openEditor(p) {
  editingId = p ? p.id : null;
  cur = p ? JSON.parse(JSON.stringify(p)) : blank();
  delete cur.id; delete cur.updated_at; delete cur.updated_by;
  cur.photos ||= []; cur.graphics ||= []; cur.shape ||= {}; cur.details ||= {}; activeG = -1;
  dirty = false; pvColor = 0;
  $('#eTitle').textContent = p ? p.name : 'New piece';
  $('#eDel').hidden = !p; $('#eErr').textContent = '';
  $('#fBrand').innerHTML = brands.map(b => `<option value="${b.id}">${esc(b.name)}</option>`).join('');
  fillForm(); $('#editor').hidden = false; $('#editor').querySelector('.ebody').scrollTop = 0;
  initPreview(); refreshPreview(true);
  $('#fName').focus();
}
function fillForm() {
  document.querySelectorAll('[data-f]').forEach(el => {
    const v = cur[el.dataset.f];
    if (el.type === 'checkbox') el.checked = !!v; else el.value = v ?? '';
  });
  $('#fStyle').innerHTML = STYLE_OPTS[cur.cat].map(([v, l]) => `<option value="${v}">${l}</option>`).join('');
  if (!STYLE_OPTS[cur.cat].some(s => s[0] === cur.style)) cur.style = STYLE_OPTS[cur.cat][0][0];
  $('#fStyle').value = cur.style;
  const top = cur.cat === 'Shirts' || cur.cat === 'Jackets';
  $('#fitBox').hidden = cur.cat === 'Hats'; $('#measBox').hidden = !top; $('#measHint').hidden = !top; $('#gfxBox').hidden = false;
  renderShape(); renderDetails();
  $('#fits').innerHTML = FITS.map(([v, l, s]) => `<button type="button" data-fit="${v}" aria-pressed="${cur.fit === v}"><b>${l}</b><small>${s}</small></button>`).join('');
  renderColors(); renderPhotos(); renderGfx();
}
$('#eform').addEventListener('input', e => {
  const el = e.target.closest('[data-f]'); if (!el) return;
  const f = el.dataset.f;
  cur[f] = el.type === 'checkbox' ? (el.checked ? 1 : 0) : el.type === 'number' || el.type === 'range' ? (el.value === '' ? '' : +el.value) : el.value;
  showOutputs();
  if (f === 'cat' || f === 'style') { if (f === 'cat') cur.graphics.forEach(g => { if (!placesFor().some(p => p[0] === g.place)) g.place = 'front'; }); fillForm(); }
  if (f === 'name') $('#eTitle').textContent = cur.name || 'New piece';
  dirty = true; refreshPreview();
});
$('#fits').onclick = e => { const b = e.target.closest('[data-fit]'); if (!b) return; cur.fit = b.dataset.fit; fillFitsOnly(); dirty = true; refreshPreview(); };
const fillFitsOnly = () => document.querySelectorAll('[data-fit]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.fit === cur.fit)));

// shape sliders
function renderShape() {
  const slot = SLOT_OF_CAT[cur.cat], long = cur.style !== 'tee';
  $('#shapeBox').innerHTML = SHAPES[slot].filter(([k]) => !(k === 'brimCurve' && cur.style === 'bucket')).map(([k, l, lo, hi]) => {
    const mx = k === 'sleeveLen' && long ? 1.05 : hi, v = +(cur.shape[k] ?? 1);
    return `<label class="sl"><span>${l} <output>${pct(v)}</output></span><input type="range" data-sh="${k}" min="${lo}" max="${mx}" step="0.01" value="${v}"></label>`;
  }).join('') + `<p class="hintx" style="grid-column:1/-1">100% is the standard shape. <button type="button" class="linkb" id="shapeReset">Reset shape</button></p>`;
}
$('#shapeBox').addEventListener('input', e => { const el = e.target.closest('[data-sh]'); if (!el) return; cur.shape[el.dataset.sh] = +el.value; el.previousElementSibling.querySelector('output').textContent = pct(+el.value); dirty = true; refreshPreview(); });
$('#shapeBox').addEventListener('click', e => { if (e.target.id === 'shapeReset') { cur.shape = {}; renderShape(); dirty = true; refreshPreview(); } });
// details: buttons, pocket, cuffs
function renderDetails() {
  const slot = SLOT_OF_CAT[cur.cat], coach = cur.style === 'coach', hood = cur.style === 'hoodie';
  $('#detBox').hidden = slot === 'hat' || (slot === 'top' && hood);
  $('#detTop').hidden = slot !== 'top'; $('#detPocket').hidden = slot !== 'top' || coach; $('#detCuff').hidden = slot !== 'bottom';
  $('#dtButtons').closest('label').hidden = coach; $('#btnLbl').textContent = 'Buttons';
  document.querySelectorAll('[data-dt]').forEach(el => { const v = cur.details[el.dataset.dt]; if (el.type === 'checkbox') el.checked = !!v; else el.value = v ?? (el.type === 'color' ? '#efece4' : el.tagName === 'SELECT' ? 'none' : ''); });
}
$('#detBox').addEventListener('input', e => {
  const el = e.target.closest('[data-dt]'); if (!el) return;
  cur.details[el.dataset.dt] = el.type === 'checkbox' ? (el.checked ? 1 : 0) : el.type === 'number' ? (el.value === '' ? undefined : +el.value) : el.value;
  dirty = true; refreshPreview();
});
function showOutputs() {
  document.querySelectorAll('#patMove [data-f]').forEach(el => { el.value = cur[el.dataset.f] ?? 0; const o = document.querySelector(`[data-o="${el.dataset.f}"]`); if (o) o.textContent = (+el.value) + (el.dataset.f === 'patternRot' ? '°' : ' cm'); });
}

// colours
function renderColors() {
  $('#patSize').hidden = $('#patMove').hidden = !cur.colors.some(c => c.pattern); showOutputs();
  $('#colors').innerHTML = cur.colors.map((c, i) => `<div class="crow">
    ${c.pattern ? `<span class="pat" style="background-image:url(/img/${c.pattern})" title="Pattern"></span>` : `<input type="color" value="${c.hex}" data-ci="${i}" data-k="hex" aria-label="Colour ${i + 1}">`}
    <input type="text" value="${esc(c.name)}" data-ci="${i}" data-k="name" aria-label="Colour name" placeholder="Colour name">
    <label class="check"><input type="checkbox" ${c.soldOut ? 'checked' : ''} data-ci="${i}" data-k="soldOut"> Sold out</label>
    <button type="button" class="pv" data-patc="${i}">${c.pattern ? 'Plain' : 'Pattern'}</button>
    <span style="display:flex;gap:6px"><button type="button" class="pv" data-pvc="${i}" aria-pressed="${pvColor === i}">Preview</button><button type="button" class="x" data-rmc="${i}" aria-label="Remove colour" ${cur.colors.length < 2 ? 'disabled' : ''}>✕</button></span></div>`).join('');
}
$('#colors').addEventListener('input', e => {
  const el = e.target; if (el.dataset.ci == null) return;
  const c = cur.colors[+el.dataset.ci]; c[el.dataset.k] = el.type === 'checkbox' ? el.checked : el.value;
  if (el.dataset.k === 'hex') pvColor = +el.dataset.ci;
  dirty = true; refreshPreview();
});
$('#colors').onclick = e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.rmc) { cur.colors.splice(+b.dataset.rmc, 1); pvColor = 0; dirty = true; renderColors(); refreshPreview(); }
  if (b.dataset.pvc) { pvColor = +b.dataset.pvc; renderColors(); refreshPreview(); }
  if (b.dataset.patc) {
    const c = cur.colors[+b.dataset.patc];
    if (c.pattern) { delete c.pattern; dirty = true; renderColors(); refreshPreview(); }
    else { patFor = +b.dataset.patc; $('#patIn').click(); }
  }
};
let patFor = -1;
$('#patIn').onchange = async e => {
  const f = e.target.files[0]; e.target.value = ''; if (!f || patFor < 0) return;
  try {
    const id = await upload(f, 1024, false), c = cur.colors[patFor];
    c.pattern = id; if (!c.name) c.name = 'Pattern';
    pvColor = patFor; dirty = true; renderColors(); refreshPreview();
  } catch (err) { toast(err.message, true); }
};
$('#addColor').onclick = () => { cur.colors.push({ name: '', hex: '#8a8d91', soldOut: false }); pvColor = cur.colors.length - 1; dirty = true; renderColors(); refreshPreview(); $('#colors').querySelectorAll('input[type=text]')[pvColor].focus(); };

// images: shrink in the browser, then store in the database
const loaded = new Map();
setImageResolver(id => loaded.get(id) || null);
function loadImg(id) {
  if (loaded.has(id)) return Promise.resolve(loaded.get(id));
  return new Promise(res => { const im = new Image(); im.onload = () => { loaded.set(id, im); res(im); }; im.onerror = () => res(null); im.src = '/img/' + id; });
}
async function shrink(file, max, keepAlpha) {
  const src = await new Promise((res, rej) => { const im = new Image(); im.onload = () => res(im); im.onerror = () => rej(new Error(file.name + " isn't an image this browser can open.")); im.src = URL.createObjectURL(file); });
  const k = Math.min(1, max / Math.max(src.naturalWidth, src.naturalHeight));
  const w = Math.round(src.naturalWidth * k), h = Math.round(src.naturalHeight * k);
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h; cv.getContext('2d').drawImage(src, 0, 0, w, h);
  URL.revokeObjectURL(src.src);
  let data = keepAlpha ? cv.toDataURL('image/png') : cv.toDataURL('image/webp', 0.86);
  if (!keepAlpha && !data.startsWith('data:image/webp')) data = cv.toDataURL('image/jpeg', 0.88);
  // keep each upload under ~3 MB so it fits hosting limits (Vercel allows 4.5 MB per request)
  if (data.length > 3.2e6) data = cv.toDataURL('image/webp', 0.9);
  if (data.length > 3.2e6 || data.startsWith('data:image/png') && data.length > 3.2e6) {
    const c2 = document.createElement('canvas'), k2 = Math.sqrt(3e6 / data.length); c2.width = Math.round(w * k2); c2.height = Math.round(h * k2);
    c2.getContext('2d').drawImage(cv, 0, 0, c2.width, c2.height); data = c2.toDataURL(keepAlpha ? 'image/png' : 'image/jpeg', 0.85);
  }
  return { data, width: w, height: h };
}
async function upload(file, max, keepAlpha) {
  const s = await shrink(file, max, keepAlpha);
  const r = await api('POST', '/api/admin/images', s);
  const im = new Image(); im.src = s.data; await im.decode().catch(() => { }); loaded.set(r.id, im);
  return r.id;
}
// photos
function renderPhotos() {
  const ti = cur.tryonPhoto || 0, showTry = cur.cat !== 'Hats';
  $('#photos').innerHTML = cur.photos.map((id, i) => `<div class="ph"><img src="/img/${id}" alt="Photo ${i + 1}">${i === 0 ? '<span class="cov">Cover</span>' : ''}${showTry && i === ti ? '<span class="ton">AI try-on</span>' : ''}
    <div class="ctl"><button type="button" data-mv="${i}" data-d="-1" aria-label="Move earlier" ${i === 0 ? 'disabled' : ''}>←</button>${showTry ? `<button type="button" data-tp="${i}" class="${i === ti ? 'on' : ''}" aria-label="Use for AI try-on" aria-pressed="${i === ti}" style="width:auto;padding:0 6px;font-size:11px;font-weight:600">AI</button>` : ''}<button type="button" data-rmp="${i}" aria-label="Remove photo">✕</button><button type="button" data-mv="${i}" data-d="1" aria-label="Move later" ${i === cur.photos.length - 1 ? 'disabled' : ''}>→</button></div></div>`).join('') +
    `<button type="button" class="drop" id="photoDrop">+ Add photos<br>or drop them here</button>`;
}
$('#photos').onclick = e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.id === 'photoDrop') return $('#photoIn').click();
  const ti = cur.tryonPhoto || 0;
  if (b.dataset.tp) { cur.tryonPhoto = +b.dataset.tp; dirty = true; renderPhotos(); }
  if (b.dataset.rmp) { const i = +b.dataset.rmp; cur.photos.splice(i, 1); if (i === ti) cur.tryonPhoto = 0; else if (i < ti) cur.tryonPhoto = ti - 1; dirty = true; renderPhotos(); }
  if (b.dataset.mv) { const i = +b.dataset.mv, j = i + +b.dataset.d; [cur.photos[i], cur.photos[j]] = [cur.photos[j], cur.photos[i]]; if (ti === i) cur.tryonPhoto = j; else if (ti === j) cur.tryonPhoto = i; dirty = true; renderPhotos(); }
};
async function addPhotos(files) {
  const drop = $('#photoDrop'); if (drop) drop.textContent = 'Uploading…';
  for (const f of files) { try { cur.photos.push(await upload(f, 1600, false)); dirty = true; } catch (err) { toast(err.message, true); } }
  renderPhotos();
}
$('#photoIn').onchange = e => { addPhotos([...e.target.files]); e.target.value = ''; };
$('#photos').addEventListener('dragover', e => { e.preventDefault(); $('#photoDrop')?.classList.add('over'); });
$('#photos').addEventListener('dragleave', () => $('#photoDrop')?.classList.remove('over'));
$('#photos').addEventListener('drop', e => { e.preventDefault(); addPhotos([...e.dataTransfer.files].filter(f => f.type.startsWith('image/'))); });
// graphics
let activeG = -1;   // graphic being dragged on the preview
function renderGfx() {
  const slot = SLOT_OF_CAT[cur.cat], yLbl = slot === 'hat' ? 'Up from the band' : slot === 'bottom' ? 'Down from the waistband' : 'Down from the collar';
  $('#gfx').innerHTML = cur.graphics.map((g, i) => {
    const sleeve = (g.place || '').endsWith('sleeve'), yl = sleeve ? 'Down from the shoulder' : yLbl, ymax = slot === 'hat' ? 14 : slot === 'bottom' ? 90 : sleeve ? 60 : 70;
    const yv = g.y ?? (slot === 'hat' ? 4.5 : slot === 'bottom' ? ((g.place || '').endsWith('leg') ? 30 : 12) : sleeve ? 10 : { chest: 19, center: 33, low: 49 }[g.pos || 'chest']);
    const sl = (k, l, lo, hi, st, v, unit) => `<label class="sl"><span>${l} <output>${v}${unit}</output></span><input type="range" data-gi="${i}" data-k="${k}" min="${lo}" max="${hi}" step="${st}" value="${v}"></label>`;
    return `<div class="grow ${activeG === i ? 'on' : ''}" data-row="${i}">
    <span class="gi"><img src="/img/${g.img}" alt="Graphic ${i + 1}"></span>
    <div style="display:grid;gap:10px">
      <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:end">
        <label style="min-width:150px"><span>Where</span><select data-gi="${i}" data-k="place">${placesFor().map(([v, l]) => `<option value="${v}" ${g.place === v ? 'selected' : ''}>${l}</option>`).join('')}</select></label>
        <button type="button" class="btn sm dragbtn" data-drag="${i}" aria-pressed="${activeG === i}">${activeG === i ? 'Done placing' : 'Drag on model'}</button>
      </div>
      <div class="sliders">
        ${sl('x', 'Left ↔ right', -25, 25, 0.5, g.x ?? 0, ' cm')}
        ${sl('y', yl, slot === 'hat' ? 0 : -2, ymax, 0.5, yv, ' cm')}
        ${sl('rot', 'Rotate', -180, 180, 1, g.rot ?? 0, '°')}
        ${sl('widthCm', 'Width', 2, slot === 'hat' ? 16 : 45, 0.5, g.widthCm ?? 24, ' cm')}
      </div>
    </div>
    <button type="button" class="x" data-rmg="${i}" aria-label="Remove graphic">✕</button></div>`;
  }).join('') || '<p class="hintx">No graphics yet.</p>';
}
const faceTurn = p => ({ back: 180, 'left-sleeve': 70, 'left-side': 90, 'left-leg': 80, left: 90, 'right-sleeve': -70, 'right-side': -90, 'right-leg': -80, right: -90 }[p] || 0);
$('#gfx').addEventListener('input', e => {
  const el = e.target; if (el.dataset.gi == null) return;
  const g = cur.graphics[+el.dataset.gi]; g[el.dataset.k] = el.type === 'range' || el.type === 'number' ? +el.value : el.value;
  if (el.type === 'range') { const o = el.previousElementSibling.querySelector('output'); o.textContent = el.value + (el.dataset.k === 'rot' ? '°' : ' cm'); }
  if (el.dataset.k === 'place') { delete g.y; delete g.x; renderGfx(); turnTo(faceTurn(g.place)); }
  dirty = true; refreshPreview();
});
$('#gfx').onclick = e => {
  const b = e.target.closest('[data-rmg]');
  if (b) { cur.graphics.splice(+b.dataset.rmg, 1); activeG = -1; setPlacing(); dirty = true; renderGfx(); refreshPreview(); return; }
  const d = e.target.closest('[data-drag]');
  if (d) { const i = +d.dataset.drag; activeG = activeG === i ? -1 : i; setPlacing(); renderGfx(); if (activeG >= 0) turnTo(faceTurn(cur.graphics[i].place)); }
};
function setPlacing() {
  const on = activeG >= 0; $('#pvStage').classList.toggle('placing', on);
  let tip = $('#pvStage').querySelector('.pvtip');
  if (on && !tip) { tip = document.createElement('div'); tip.className = 'pvtip'; $('#pvStage').appendChild(tip); }
  if (tip) { if (on) tip.textContent = `Drag on the piece to move graphic ${activeG + 1}. Turn the model with the Front / Side / Back buttons.`; else tip.remove(); }
}
$('#addGfx').onclick = () => $('#gfxIn').click();
$('#gfxIn').onchange = async e => {
  const f = e.target.files[0]; e.target.value = ''; if (!f) return;
  $('#addGfx').disabled = true; $('#addGfx').textContent = 'Uploading…';
  try { const id = await upload(f, 1400, true); const slot = SLOT_OF_CAT[cur.cat]; cur.graphics.push({ img: id, place: 'front', pos: 'chest', widthCm: slot === 'hat' ? 6 : slot === 'bottom' ? 10 : 24 }); activeG = cur.graphics.length - 1; setPlacing(); dirty = true; renderGfx(); refreshPreview(); turnTo(0); }
  catch (err) { toast(err.message, true); }
  $('#addGfx').disabled = false; $('#addGfx').textContent = '+ Add graphic';
};

// save / delete / back
$('#eSave').onclick = async () => {
  $('#eErr').textContent = ''; $('#eSave').disabled = true;
  try {
    const saved = editingId ? await api('PUT', '/api/admin/products/' + editingId, cur) : await api('POST', '/api/admin/products', cur);
    editingId = saved.id; dirty = false; $('#eDel').hidden = false;
    products = await api('GET', '/api/admin/products'); renderPieces();
    toast('Saved. It\'s live in the shop.');
  } catch (err) { $('#eErr').textContent = err.message; toast(err.message, true); }
  $('#eSave').disabled = false;
};
$('#eDel').onclick = async () => {
  if (!armed($('#eDel'))) return;
  try { await api('DELETE', '/api/admin/products/' + editingId); products = products.filter(p => p.id !== editingId); renderPieces(); closeEditor(); toast('Piece deleted.'); }
  catch (err) { toast(err.message, true); }
};
$('#eBack').onclick = () => { if (dirty && !armed($('#eBack'), 'Leave without saving?')) return; closeEditor(); };
function closeEditor() { $('#editor').hidden = true; dirty = false; }
addEventListener('beforeunload', e => { if (dirty && !$('#editor').hidden) { e.preventDefault(); e.returnValue = ''; } });

/* ---------- live 3D preview ---------- */
let R = null, scene, cam, ctl, body = null, piece = null, pvMode = 'model', pvDirty = true, pvTimer = 0, buildN = 0;
const CAT_SLOT = { Shirts: 'top', Jackets: 'top', Pants: 'bottom', Hats: 'hat' };
function initPreview() {
  if (R) return;
  const el = $('#pvStage');
  try { R = new THREE.WebGLRenderer({ antialias: true, alpha: true }); }
  catch { el.innerHTML = '<p class="hintx" style="padding:20px">The 3D preview needs WebGL, which this browser has turned off.</p>'; return; }
  R.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); R.toneMapping = THREE.ACESFilmicToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
  el.appendChild(R.domElement);
  scene = new THREE.Scene(); scene.environment = new THREE.PMREMGenerator(R).fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = 0.6; rig(scene, true);
  const floor = new THREE.Mesh(new THREE.CircleGeometry(3, 48), new THREE.ShadowMaterial({ opacity: 0.2 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  cam = new THREE.PerspectiveCamera(26, 1, 0.05, 40);
  ctl = new OrbitControls(cam, R.domElement); ctl.enableDamping = true; ctl.enablePan = false; ctl.minPolarAngle = 1.1; ctl.maxPolarAngle = 1.8; ctl.minDistance = 0.5; ctl.maxDistance = 7;
  ctl.addEventListener('change', () => pvDirty = true);
  new ResizeObserver(() => { const w = el.clientWidth, h = el.clientHeight; if (!w || !h) return; R.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); pvDirty = true; }).observe(el);
  const loop = () => { requestAnimationFrame(loop); if (ctl.update()) pvDirty = true; if (pvDirty && !$('#editor').hidden) { R.render(scene, cam); pvDirty = false; } };
  loop();
}
function frame() {
  const slot = CAT_SLOT[cur.cat];
  const tgt = pvMode === 'piece' ? { top: [1.15, 0.75], bottom: [0.5, 0.7], hat: [1.68, 0.22] }[slot] : slot === 'hat' ? [1.55, 0.42] : [0.92, 1.0];
  ctl.target.set(0, tgt[0], 0);
  const d = tgt[1] / Math.tan(THREE.MathUtils.degToRad(13)), az = ctl.getAzimuthalAngle();
  cam.position.set(Math.sin(az) * d, tgt[0] + 0.03, Math.cos(az) * d); ctl.update(); pvDirty = true;
}
function turnTo(deg) { if (!ctl) return; const d = cam.position.distanceTo(ctl.target), a = THREE.MathUtils.degToRad(deg); cam.position.set(ctl.target.x + Math.sin(a) * d, cam.position.y, ctl.target.z + Math.cos(a) * d); ctl.update(); pvDirty = true; }
function refreshPreview(reframe) {
  clearTimeout(pvTimer);
  pvTimer = setTimeout(async () => {
    if (!R) return;
    const n = ++buildN;
    await Promise.all([...cur.graphics.map(g => g.img), ...cur.colors.map(c => c.pattern).filter(Boolean)].map(loadImg));
    if (n !== buildN) return;
    if (piece) { scene.remove(piece); disposeTree(piece); piece = null; }
    if (body) { scene.remove(body); disposeTree(body); body = null; }
    const slot = CAT_SLOT[cur.cat], cc = cur.colors[pvColor] || cur.colors[0] || { hex: '#1b1b1d' }, col = cc.pattern ? { hex: cc.hex, pattern: cc.pattern } : cc.hex;
    try {
      piece = new THREE.Group(); piece.add(buildGarment(slot, cur.style, col, cur.fabric, cur));
      if (pvMode === 'model') {
        body = buildBody(SKIN[1][1]);
        if (slot !== 'top') piece.add(buildGarment('top', 'tee', '#ecebe6', 'jersey'));
        if (slot !== 'bottom') piece.add(buildGarment('bottom', 'straight', '#2a2a2e', 'twill'));
        piece.add(buildGarment('shoes', 'sneaker', '#f2f1ec', 'leather'));
        body.traverse(o => { if (o.name === 'foot') o.visible = false; if (o.name === 'hairtop') o.visible = slot !== 'hat'; });
        scene.add(body);
      }
      scene.add(piece);
    } catch (err) { console.error(err); }
    if (reframe) frame();
    pvDirty = true;
  }, reframe ? 0 : 140);
}
document.querySelectorAll('[data-pv]').forEach(b => b.onclick = () => { pvMode = b.dataset.pv; document.querySelectorAll('[data-pv]').forEach(x => x.setAttribute('aria-pressed', String(x === b))); refreshPreview(true); });
document.querySelectorAll('[data-turn]').forEach(b => b.onclick = () => turnTo(+b.dataset.turn));
// dragging a graphic: find where the pointer meets the piece and turn that into place / x / y
{
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(); let dragging = false;
  const hit = e => {
    if (!piece || activeG < 0) return null;
    const r = R.domElement.getBoundingClientRect(); ndc.set((e.clientX - r.left) / r.width * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, cam);
    const main = piece.children[0]; if (!main) return null;
    const hits = ray.intersectObject(main, true).filter(h => h.object.material && !h.object.material.alphaTest);
    return hits[0] ? main.worldToLocal(hits[0].point.clone()) : null;
  };
  const move = e => {
    const p = hit(e); if (!p) return;
    const g = cur.graphics[activeG], at = graphicAt(CAT_SLOT[cur.cat], cur.style, p);
    if (g.place !== at.place) { g.place = at.place; }
    g.x = at.x; g.y = at.y; dirty = true; refreshPreview();
    clearTimeout(move.t); move.t = setTimeout(renderGfx, 120);
  };
  const el = () => R && R.domElement;
  document.addEventListener('pointerdown', e => { if (activeG < 0 || !R || e.target !== el()) return; if (!hit(e)) return; dragging = true; ctl.enabled = false; el().setPointerCapture(e.pointerId); move(e); }, true);
  document.addEventListener('pointermove', e => { if (dragging) move(e); });
  document.addEventListener('pointerup', () => { if (dragging) { dragging = false; ctl.enabled = true; } });
}

/* ---------- labels ---------- */
let editingLabel = null;
function renderLabels() {
  $('#llist').innerHTML = brands.map(b => {
    const n = products.filter(p => p.brand === b.id).length;
    return `<div class="cardx"><h3>${esc(b.name)}</h3><p>${esc(b.type)}</p><p>${esc(b.note)}</p>${b.url ? `<p><a href="${esc(b.url)}" target="_blank" rel="noopener">${esc(b.url)}</a></p>` : ''}
      <p class="hintx">${n} piece${n === 1 ? '' : 's'}${b.city ? ' · on the Kota Map: ' + esc($('#lbCity option[value="' + b.city + '"]')?.textContent || b.city) : ' · not on the Kota Map'}</p>
      <div class="acts"><button class="btn sm" data-el="${b.id}">Edit</button>${me.role === 'admin' ? `<button class="btn sm warn" data-dl="${b.id}">Delete</button>` : ''}</div></div>`;
  }).join('');
  loadNoms();
}
async function loadNoms() {
  try {
    const { items } = await api('GET', '/api/admin/nominations');
    $('#nlist').innerHTML = items.map(n => `<div class="cardx"><h3>${esc(n.label)}</h3><p>${esc($('#lbCity option[value="' + n.city + '"]')?.textContent || n.city)} · ${new Date(n.created_at).toLocaleDateString()}</p>${n.link ? `<p><a href="${esc(/^https?:/.test(n.link) ? n.link : 'https://' + n.link)}" target="_blank" rel="noopener">${esc(n.link)}</a></p>` : ''}${n.note ? `<p>${esc(n.note)}</p>` : ''}<div class="acts"><button class="btn sm" data-dn="${n.id}">Done</button></div></div>`).join('') || '<p class="empty">No suggestions yet.</p>';
  } catch { $('#nlist').innerHTML = ''; }
}
$('#nlist').onclick = async e => { const b = e.target.closest('[data-dn]'); if (!b) return; await api('DELETE', '/api/admin/nominations/' + b.dataset.dn); loadNoms(); };
function openLabel(b) {
  editingLabel = b ? b.id : null; $('#lfTitle').textContent = b ? 'Edit ' + b.name : 'New label'; $('#lbErr').textContent = '';
  $('#lbName').value = b?.name || ''; $('#lbType').value = b?.type || ''; $('#lbNote').value = b?.note || ''; $('#lbUrl').value = b?.url || ''; $('#lbCity').value = b?.city || '';
  $('#labelForm').hidden = false; $('#lbName').focus();
}
$('#addLabel').onclick = () => openLabel(null);
$('#lbCancel').onclick = () => $('#labelForm').hidden = true;
$('#lbSave').onclick = async () => {
  const body = { name: $('#lbName').value, type: $('#lbType').value, note: $('#lbNote').value, url: $('#lbUrl').value, city: $('#lbCity').value };
  try { await (editingLabel ? api('PUT', '/api/admin/brands/' + editingLabel, body) : api('POST', '/api/admin/brands', body)); $('#labelForm').hidden = true; await loadAll(); toast('Label saved.'); }
  catch (err) { $('#lbErr').textContent = err.message; }
};
$('#llist').onclick = async e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.el) openLabel(brands.find(x => x.id === b.dataset.el));
  if (b.dataset.dl) { if (!armed(b)) return; try { await api('DELETE', '/api/admin/brands/' + b.dataset.dl); await loadAll(); toast('Label deleted.'); } catch (err) { toast(err.message, true); } }
};

/* ---------- model photos ---------- */
function renderModels() {
  $('#tryonState').innerHTML = tryonOn ? '<b>Photo try-on is on.</b> Shoppers will see these models in the fitting room.' : '<b>Photo try-on is off.</b> It switches on when GEMINI_API_KEY or OPENROUTER_API_KEY is set on Vercel. You can add model photos now.';
  $('#mlist').innerHTML = models.map(m => `<div class="mcard"><img src="/img/${m.img}" alt="${esc(m.name)}"><div><b>${esc(m.name)}</b><button class="btn sm warn" data-dm="${m.id}">Remove</button></div></div>`).join('') || '<p class="empty">No model photos yet.</p>';
}
$('#addModel').onclick = () => $('#modelIn').click();
$('#modelIn').onchange = async e => {
  const f = e.target.files[0]; e.target.value = ''; if (!f) return;
  const name = (f.name.replace(/\.[^.]+$/, '').replace(/[-_]+/g, ' ').trim() || 'Model').slice(0, 40);
  $('#addModel').disabled = true; $('#addModel').textContent = 'Uploading…';
  try { const img = await upload(f, 1600, false); const m = await api('POST', '/api/admin/models', { img, name }); models.push(m); renderModels(); toast('Model photo added.'); }
  catch (err) { toast(err.message, true); }
  $('#addModel').disabled = false; $('#addModel').textContent = '+ Add model photo';
};
$('#mlist').onclick = async e => { const b = e.target.closest('[data-dm]'); if (!b || !armed(b, 'Tap again to remove')) return; try { await api('DELETE', '/api/admin/models/' + b.dataset.dm); models = models.filter(m => m.id !== b.dataset.dm); renderModels(); } catch (err) { toast(err.message, true); } };

/* ---------- people ---------- */
async function loadPeople() {
  try {
    const users = await api('GET', '/api/admin/users');
    $('#ulist').innerHTML = users.map(u => `<div class="cardx"><h3>${esc(u.name || u.email)}</h3><p>${esc(u.email)}</p><p class="hintx">${u.role === 'admin' ? 'Admin' : 'Editor'} · added ${esc(String(u.created_at).slice(0, 10))}</p>
      ${u.email === me.email ? '<p class="hintx">This is you.</p>' : `<div class="acts"><button class="btn sm warn" data-du="${u.id}">Remove</button></div>`}</div>`).join('');
  } catch (err) { toast(err.message, true); }
}
$('#uAdd').onclick = async () => {
  $('#uErr').textContent = '';
  try { await api('POST', '/api/admin/users', { name: $('#uName').value, email: $('#uEmail').value, password: $('#uPw').value, role: $('#uRole').value }); ['#uName', '#uEmail', '#uPw'].forEach(s => $(s).value = ''); loadPeople(); toast('Person added.'); }
  catch (err) { $('#uErr').textContent = err.message; }
};
$('#ulist').onclick = async e => { const b = e.target.closest('[data-du]'); if (!b || !armed(b, 'Tap again to remove')) return; try { await api('DELETE', '/api/admin/users/' + b.dataset.du); loadPeople(); } catch (err) { toast(err.message, true); } };

/* ---------- start ---------- */
try { const r = await api('GET', '/api/me'); me = r.user; } catch { }
if (me) await startApp(); else showLogin();
window.__admin = { ready: () => true };
