import { THREE, buildGarment, disposeTree, SKIN, FIGURES, HIJAB, setImageResolver } from './engine.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { Wardrobe3D, onHold, prefetch, prefetchLook, warmup, figHeight } from './wardrobe3d.js';
import { Studio, BACKDROP, adopt } from './studio.js';
import { flatPiece, setFlatImages } from './flat.js';
import { startMix, outfitPicture } from './mix.js';
import { SETTINGS, RIWAYAT, CHETAK, SIZES, CATEGORIES, PAGE, STREET, STYLES, OWN_COLORS, COMING, PRODUCTS as DEFAULT_PRODUCTS, BRANDS as DEFAULT_BRANDS } from './data.js';

/* ---------- catalogue: from the database when the server is running, else the built-in list ---------- */
let PRODUCTS = DEFAULT_PRODUCTS, BRANDS = DEFAULT_BRANDS, LIVE = false, TRYON = false, MODELS = [];
try {
  const r = await fetch('/api/catalog', { headers: { Accept: 'application/json' } });
  if (r.ok && (r.headers.get('content-type') || '').includes('json')) {
    const c = await r.json();
    if (Array.isArray(c.products)) {
      BRANDS = c.brands; LIVE = true; TRYON = !!c.tryon; MODELS = c.models || [];
      PRODUCTS = c.products.filter(p => p.colors && p.colors.length).map(p => ({ ...p, colors: p.colors.map(x => [x.name, x.hex, x.soldOut ? 1 : 0, x.pattern || '']) }));
    }
  }
} catch { /* static preview: keep the built-in catalogue */ }

// designs that aren't on sale yet come first; once a piece with the same 3D file is in the shop, the shop's own one is used
BRANDS = BRANDS.map(b => b.id === 'maka' && b.type === 'Shirts, jackets, caps' ? { ...b, type: 'Shirts, jeans, jackets, caps' } : b);
PRODUCTS = [...COMING.filter(c => BRANDS.some(b => b.id === c.brand) && !PRODUCTS.some(p => p.id === c.id || p.asset === c.asset)), ...PRODUCTS];

/* uploaded graphics have to be loaded before a garment is built */
const imgs = new Map();
const imgUrl = id => '/img/' + id;
function loadImg(id) {
  if (!imgs.has(id)) imgs.set(id, new Promise(res => { const im = new Image(); im.onload = () => res(im); im.onerror = () => res(null); im.src = imgUrl(id); }).then(im => { imgs.set(id, im); return im; }));
  return Promise.resolve(imgs.get(id));
}
const loadedImg = id => { const v = imgs.get(id); return v instanceof HTMLImageElement ? v : null; };
setImageResolver(loadedImg); setFlatImages(loadedImg);
const preload = p => Promise.all([...((p && p.graphics) || []).map(g => g.img), ...((p && p.colors) || []).map(c => c[3]).filter(Boolean)].map(loadImg));
// what to hand the 3D engine for colour ci: plain hex, or hex + pattern image
const colorOf = (p, ci) => { const c = p.colors[ci]; return c[3] ? { hex: c[1], pattern: c[3] } : c[1]; };
const swatch = c => c[3] ? `background:url(${imgUrl(c[3])}) center/cover` : `background:${c[1]}`;

/* ---------- helpers ---------- */
const $ = s => document.querySelector(s);
const P = id => PRODUCTS.find(p => p.id === id);
const B = id => BRANDS.find(b => b.id === id);
const money = n => SETTINGS.currency + ' ' + (n % 1 ? n.toFixed(2) : n.toLocaleString());
const soldOut = (p, ci) => !!p.colors[ci][2];
const allSold = p => p.colors.every(c => c[2]);
const firstCi = p => Math.max(0, p.colors.findIndex(c => !c[2]));
const SLOT_OF = { Shirts: 'top', Jackets: 'top', Pants: 'bottom', Hats: 'hat' };
const SLOTS = [['hat', 'Hat', true, true], ['top', 'Top', false, true], ['bottom', 'Bottoms', false, true], ['shoes', 'Shoes', true, false]];
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const store = { get(k, d) { try { const v = localStorage.getItem('maka-' + k); return v == null ? d : JSON.parse(v); } catch { return d; } }, set(k, v) { try { localStorage.setItem('maka-' + k, JSON.stringify(v)); } catch { } } };
let tt; function toast(m) { const t = $('#toast'); t.textContent = m; t.classList.add('show'); clearTimeout(tt); tt = setTimeout(() => { t.classList.remove('show'); setTimeout(() => { if (!t.classList.contains('show')) t.textContent = ''; }, 350); }, 2000); }
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

/* ---------- state ---------- */
const initial = () => ({
  slots: { hat: { src: 'shop', pid: 'topi', ci: 0 }, top: { src: 'shop', pid: 'rebung', ci: 1 }, bottom: { src: 'shop', pid: 'tecoma-jeans', ci: 0 }, shoes: { src: 'own' } },
  own: { hat: { color: '#1b1b1d', style: 'cap' }, top: { color: '#1b1b1d', style: 'tee' }, bottom: { color: '#1b1b1d', style: 'straight' }, shoes: { color: '#ecebe6', style: 'sneaker' } }
});
const state = { ...initial(), skin: store.get('skin', SKIN[1][1]), fig: store.get('fig', 'man'), hijab: store.get('hijab', HIJAB[0][1]) };
const bag = [];
const filter = { cat: 'All', brand: 'all', q: '' };
const colorName = h => (OWN_COLORS.find(c => c[1] === h) || ['custom'])[0].toLowerCase();

function resolve(k) {
  const s = state.slots[k];
  if (s.src === 'none') return null;
  if (s.src === 'own') {
    const o = state.own[k], st = STYLES[k].find(x => x[0] === o.style) || STYLES[k][0];
    return { style: st[0].split('-')[0], variant: st[0], fabric: st[2], color: o.color, label: 'Your ' + colorName(o.color) + ' ' + st[1].toLowerCase(), sig: 'own' + st[0] + o.color };
  }
  const p = P(s.pid);
  if (!p) { state.slots[k] = { src: 'own' }; return resolve(k); }
  if (s.ci >= p.colors.length) s.ci = 0;
  return { style: p.style, fabric: p.fabric, color: colorOf(p, s.ci), hex: p.colors[s.ci][1], label: `${p.name}, ${p.colors[s.ci][0].toLowerCase()} (${B(p.brand).name})`, p, sig: p.id + s.ci };
}

/* ---------- rendered product shots and model photos ---------- */
const LOOKS = {
  hero: { items: [['rebung', 1], ['ftmd-knee', 0], ['topi', 1], ['own-shoes', '#f2f1ec']], skin: 1, az: 0.42, w: 720, h: 900 },
  'col-Shirts': { items: [['rebung', 0], ['ftmd-redyed', 0], ['own-shoes', '#f2f1ec']], skin: 2, az: -0.38, w: 720, h: 900 },
  'col-Jackets': { items: [['hujan', 1], ['ftmd-knee', 1], ['own-shoes', '#1b1b1d']], skin: 3, az: 0.5, w: 720, h: 900 },
  'col-Hats': { items: [['topi', 2], ['rebung', 1]], skin: 0, az: 0.62, w: 720, h: 900, head: true },
  story: { items: [['malam', 0], ['svg-cargo', 0], ['own-shoes', '#f2f1ec']], skin: 1, az: 2.6, w: 720, h: 900 }
};
let shotS = null;   // a second, small studio for still pictures, so the live one is left alone
function initShots() { shotS = new Studio({ samples: 14, maxRatio: 1, msaa: 0, preserve: true, shadow: 1024 }); shotS.floor.visible = false; shotS.camera.fov = 24; }
function photo(obj, w, h, az, el, frame, keep) {
  if (!shotS) initShots(); const cam = shotS.camera; shotS.setSize(w, h, 1); shotS.scene.add(obj); adopt(obj);
  const tf = Math.tan(THREE.MathUtils.degToRad(cam.fov / 2));
  let c, dist;
  if (frame) { c = frame.c; dist = frame.half / tf; }
  else {
    const box = new THREE.Box3().setFromObject(obj), sz = box.getSize(new THREE.Vector3()); c = box.getCenter(new THREE.Vector3());
    dist = Math.max(sz.y / 2 / tf, Math.max(sz.x, sz.z) / 2 / (tf * cam.aspect)) * 1.12 + Math.max(sz.x, sz.z) / 2;
  }
  cam.position.set(c.x + Math.sin(az) * Math.cos(el) * dist, c.y + Math.sin(el) * dist, c.z + Math.cos(az) * Math.cos(el) * dist);
  cam.lookAt(c); shotS.finish();
  const url = shotS.renderer.domElement.toDataURL('image/png');
  shotS.scene.remove(obj); if (!keep) disposeTree(obj);
  return url;
}
const GHOST = { top: [0, 0.08], bottom: [0.15, 0.05], hat: [0.6, 0.3] };
function shotProducts(key) {
  const look = LOOKS[key];
  if (look) return look.items.map(([id]) => P(id)).filter(Boolean);
  if (key === 'ck') return [P('hujan')].filter(Boolean);
  const i = key.lastIndexOf('-'); return [P(key.slice(0, i))].filter(Boolean);
}
// still pictures use a private copy of the fitting-room mannequin (wardrobe3d.js) wearing the draped garments
let shotHold = null, shotW = null, shotLock = Promise.resolve();
const withShot = fn => (shotLock = shotLock.then(fn, fn));   // one picture at a time on the shared copy
async function shotWardrobe() {
  if (!shotW) { shotHold = new THREE.Group(); shotW = new Wardrobe3D(shotHold, { clone: true }); }
  for (const k of ['hat', 'top', 'bottom', 'shoes']) shotW.clear(k);
  await shotW.setFigure('man'); shotW.hideBody(false); return shotW;
}
const pieceOf = (p, ci) => ({ style: p.style, fabric: p.fabric, color: colorOf(p, ci), p });
async function draped(slot, p, ci) {   // the draped garment on its own, or null when this style isn't draped yet
  if (onHold(slot, p.style) || (slot !== 'top' && slot !== 'bottom')) return null;
  const w = await shotWardrobe(), res = await w.wear(slot, pieceOf(p, ci), 'shot' + Math.random());
  if (!res.ok) return null;
  w.hideBody(true); const box = new THREE.Box3().setFromObject(w.slots[slot].obj), c = box.getCenter(new THREE.Vector3()), sz = box.getSize(new THREE.Vector3());
  return { w, c, half: Math.max(sz.y / 2, sz.x / 2 * 500 / 400) * 1.12 };
}
async function makeShot(key) {
  const look = LOOKS[key];
  if (look) {
    if (look.items.some(([id]) => { const p = P(id); return p && onHold(SLOT_OF[p.cat], p.style); })) {   // jackets aren't draped yet: show the piece itself
      const j = look.items.map(([id, v]) => [P(id), v]).find(([p]) => p && onHold(SLOT_OF[p.cat], p.style));
      return makeShot(j[0].id + '-' + j[1]);
    }
    const w = await shotWardrobe(); w.setSkin(SKIN[look.skin][1]);
    for (const [id, v] of look.items) {
      if (id === 'own-shoes') { await w.wear('shoes', { style: 'sneaker', color: v, fabric: 'leather' }, 'shot'); continue; }
      const p = P(id); if (!p) continue;
      await w.wear(SLOT_OF[p.cat], pieceOf(p, Math.min(v, p.colors.length - 1)), 'shot' + id);
    }
    return photo(shotHold, look.w, look.h, look.az, 0.05, look.head ? { c: new THREE.Vector3(0, 1.74, 0.02), half: 0.42 } : null, true);
  }
  if (key === 'ck') return P('hujan') ? makeShot('hujan-0') : null;
  const i = key.lastIndexOf('-'), p = P(key.slice(0, i)), ci = Math.min(+key.slice(i + 1), p ? p.colors.length - 1 : 0);
  if (!p) return null;
  const slot = SLOT_OF[p.cat];
  const [az, el] = GHOST[slot];
  const d = await draped(slot, p, ci);
  if (d) { const url = photo(shotHold, 400, 500, az, el, { c: d.c, half: d.half }, true); d.w.hideBody(false); return url; }
  return photo(buildGarment(slot, p.style, colorOf(p, ci), p.fabric, p), 400, 500, az, el);
}
// flat cut-out pictures come first; the 3D pictures are only a fallback
const pieceAt = (p, ci) => ({ ...pieceOf(p, ci), hex: p.colors[ci][1], label: p.name, sig: p.id + ci });
async function flatShot(key) {
  const look = LOOKS[key];
  if (look) {
    const o = {};
    for (const [id, v] of look.items) {
      if (id === 'own-shoes') { o.shoes = { style: 'sneaker', color: v, label: 'Sneakers' }; continue; }
      const p = P(id); if (p) o[SLOT_OF[p.cat]] = pieceAt(p, Math.min(v, p.colors.length - 1));
    }
    return outfitPicture(o, 1000);
  }
  if (key === 'ck') return P('hujan') ? flatShot('hujan-0') : null;
  const i = key.lastIndexOf('-'), p = P(key.slice(0, i)); if (!p) return null;
  const q = await flatPiece(SLOT_OF[p.cat], pieceAt(p, Math.min(+key.slice(i + 1), p.colors.length - 1)));
  return q && q.url;
}
const shots = new Map(), queue = [];
let pumping = false;
function requestShot(key, urgent) {
  if (shots.has(key)) return;
  const at = queue.indexOf(key);
  if (at >= 0) { if (urgent) { queue.splice(at, 1); queue.unshift(key); } return; }
  urgent ? queue.unshift(key) : queue.push(key);
  if (!pumping) { pumping = true; setTimeout(pump, 30); }
}
async function pump() {
  if (window.makaIntroQuiet) await window.makaIntroQuiet;
  const key = queue.shift();
  if (!key) { pumping = false; return; }
  try {
    await Promise.all(shotProducts(key).map(preload));
    let url = await flatShot(key).catch(e => { console.warn(e); return null; });
    if (!url) { url = await withShot(() => makeShot(key)); }
    if (url) { shots.set(key, url); document.querySelectorAll(`[data-shot="${key}"]`).forEach(fill); }
    else document.querySelectorAll(`[data-shot="${key}"]`).forEach(el => el.classList.remove('loading'));
  } catch (e) { console.error(key, e); }
  setTimeout(pump, 0);
}
function fill(el, urgent) {
  const key = el.dataset.shot, url = shots.get(key);
  if (!url) { el.classList.add('loading'); requestShot(key, urgent); return; }
  el.classList.remove('loading');
  const img = el.querySelector('img');
  if (!img) el.insertAdjacentHTML('afterbegin', `<img src="${url}" alt="">`); else if (img.getAttribute('src') !== url) img.src = url;
}
const fillAll = (root, urgent) => (root || document).querySelectorAll('[data-shot]').forEach(e => fill(e, urgent));

/* ---------- product card ---------- */
function badges(p) {
  if (p.soon) return '';   // the label stands where the price would be
  if (allSold(p)) return '<span class="bd so">Sold out</span>';
  if (p.was) return p.brand === 'maka' ? '<span class="bd new">Launch price</span>' : `<span class="bd sale">−${Math.round((1 - p.price / p.was) * 100)}%</span>`;
  return '';
}
function media(p, ci) {
  const ph = p.photos && p.photos.length;
  return `<div class="shot${ph ? ' photo' : ''}" ${ph ? '' : `data-shot="${p.id}-${ci}"`} role="img" aria-label="${esc(p.name)}, ${esc(p.colors[ci][0])}">${ph ? `<img src="${imgUrl(p.photos[0])}" alt="" loading="lazy">` : ''}</div>`;
}
const priceHtml = p => p.soon ? '<span class="soon">Coming soon</span>' : `<span class="price${p.was ? ' sale' : ''}">${money(p.price)}${p.was ? `<s>${money(p.was)}</s>` : ''}</span>`;
function productCard(p) {
  const ci = firstCi(p);
  return `<article class="card" tabindex="0" data-open="${p.id}" aria-label="${esc(p.name)} by ${esc(B(p.brand).name)}">
    <div class="media"><div class="badges">${badges(p)}</div>
      <button class="tryb" data-try="${p.id}" data-ci="${ci}" aria-label="Try ${esc(p.name)} on the model">Try on</button>
      ${media(p, ci)}
      ${allSold(p) || p.soon ? '' : `<button class="addb" data-add="${p.id}" data-ci="${ci}">Add to bag</button>`}
    </div>
    <div class="info"><span class="brand">${esc(B(p.brand).name)}</span><h4>${esc(p.name)}</h4>
      <div class="row">${priceHtml(p)}${p.colors.length > 1 ? `<span class="dots">${p.colors.map(c => `<i style="${swatch(c)}" title="${esc(c[0])}"></i>`).join('')}</span>` : ''}</div></div>
  </article>`;
}

/* ---------- page sections ---------- */
const ttId = u => (String(u || '').match(/tiktok\.com\/@[^/]+\/(?:video|photo)\/(\d+)/) || [])[1];
const postCard = p => {
  const id = ttId(p.url), link = p.url || (p.type === 'Instagram' ? RIWAYAT.instagram : RIWAYAT.tiktok);
  const top = id ? `<div class="frame tt"><iframe src="https://www.tiktok.com/embed/v2/${id}" title="${esc(p.caption)}" loading="lazy" allow="encrypted-media; fullscreen" allowfullscreen></iframe></div>` : `<div class="frame"><small>${esc(p.type)}</small><b>${esc(p.caption)}</b></div>`;
  return `<article class="post">${top}<div class="ep"><span>${esc(p.brand)}</span>${link ? `<a href="${esc(link)}" target="_blank" rel="noopener">${p.url ? 'Watch' : 'See on ' + esc(p.type)} ↗</a>` : '<span>Coming soon</span>'}</div></article>`;
};
const labelCard = b => {
  const n = PRODUCTS.filter(p => p.brand === b.id).length;
  return `<div class="lab"><b>${esc(b.name)}</b><span class="t">${esc(b.type || '')}</span><span class="n">${esc(b.note || '')}</span>
    <div class="row"><button data-b="${b.id}">See ${n} piece${n === 1 ? '' : 's'}</button>${b.url ? `<a href="${esc(b.url)}" target="_blank" rel="noopener">Their shop ↗</a>` : ''}</div></div>`;
};
const member = m => `<div class="mem"><div class="av">${esc(m.name.split(' ').map(w => w[0]).join(''))}</div><h4>${esc(m.name)}</h4><p>${esc(m.role)}</p></div>`;
function buildPage() {
  const annEnd = SETTINGS.announceUntil ? new Date(SETTINGS.announceUntil + 'T23:59:59+08:00') : null;
  const annOn = !!SETTINGS.announce && !(annEnd && Date.now() > annEnd);   // an offer that has ended stops showing
  $('#ann').textContent = annOn ? SETTINGS.announce : ''; $('#ann').hidden = !annOn;
  $('#hh').innerHTML = 'Quiet streetwear, <em>rooted in Malaysia.</em>';
  $('#hp').textContent = PAGE.hero.subtitle + ' Shop our first batch and the best local labels, then mix and match the whole outfit before you buy.';
  const mixes = ['hat', 'top', 'bottom'].map(k => PRODUCTS.filter(p => SLOT_OF[p.cat] === k).reduce((a, p) => a + p.colors.length, 0)).reduce((a, n) => a * Math.max(1, n), 1);
  $('#stats').innerHTML = `<div><b>${BRANDS.length}</b><span>local labels</span></div><div><b>${PRODUCTS.length}</b><span>pieces</span></div><div><b>${mixes.toLocaleString()}</b><span>outfits to mix</span></div>`;
  $('#lookTags').innerHTML = LOOKS.hero.items.filter(([id]) => P(id)).map(([id, ci]) => {
    const p = P(id), c = p.colors[Math.min(ci, p.colors.length - 1)];
    return `<button class="tagi" data-open="${p.id}" data-ci="${ci}"><i style="background:${c[1]}"></i><span><b>${esc(p.name)}</b><small>${esc(B(p.brand).name)}</small></span><span class="p">${money(p.price)} · ${esc(c[0])}</span></button>`;
  }).join('');
  $('#quick').innerHTML = ['Shirts', 'Jackets', 'Pants', 'Hats'].map(c => {
    const list = PRODUCTS.filter(p => p.cat === c), rep = list.find(p => !(p.photos && p.photos.length)) || list[0];
    return `<button class="qc" data-c="${c}" data-go="1"><b>${c}<small>${list.length} piece${list.length === 1 ? '' : 's'}</small></b>${rep ? `<div class="shot" data-shot="${rep.id}-${firstCi(rep)}"></div>` : ''}</button>`;
  }).join('');
  $('#stE').textContent = STREET.eyebrow; $('#stT').textContent = STREET.title; $('#stP').textContent = STREET.text;
  $('#stGrid').innerHTML = STREET.photos.map((f, i) => `<figure><img src="${esc(f.src)}" alt="${esc(f.title)}" style="object-position:${esc(f.pos || '50% 50%')}" ${i ? 'loading="lazy"' : 'fetchpriority="high"'} decoding="async" width="900" height="1125">${f.credit ? `<a class="cr" href="${esc(f.creditUrl || 'https://unsplash.com')}" target="_blank" rel="noopener">Photo: ${esc(f.credit)}</a>` : ''}<figcaption><span><small>${esc(f.place || '')}</small><b>${esc(f.title)}</b></span>${f.cat ? `<button class="go" data-c="${esc(f.cat)}" data-go="1">Shop ${esc(f.cat.toLowerCase())}</button>` : ''}</figcaption></figure>`).join('');
  $('#dropRail').innerHTML = PRODUCTS.filter(p => p.brand === 'maka').map(productCard).join('') || '<p class="empty">No MAKA pieces yet.</p>';
  $('#rwPreview').innerHTML = RIWAYAT.social.filter(p => p.featured).slice(0, 3).map(postCard).join('');
  document.querySelectorAll('[data-rwtt]').forEach(a => { a.href = RIWAYAT.tiktok; a.hidden = !RIWAYAT.tiktok; });
  $('#labelsGrid').innerHTML = BRANDS.map(labelCard).join('');
  startKota();
  $('#mnote').textContent = `Names and prices for the other labels come from each label's own online shop (checked ${SETTINGS.checked}). Sold-out colours can still go on the model. The pictures show cut and colour; labels' own artwork only appears when they upload it.`;
  $('#sh').textContent = PAGE.story.title;
  $('#sp').innerHTML = PAGE.story.paragraphs.map(t => `<p>${esc(t)}</p>`).join('') + '<p><a class="lnk" href="#drop">Shop the first batch →</a></p>';
  $('#news').innerHTML = PAGE.news.map(n => `<article><div class="shot" data-shot="${n.shot}"></div><time>${n.date}</time><h3>${esc(n.title)}</h3></article>`).join('');
  $('#mail').textContent = SETTINGS.email;
  $('#copy').textContent = `© 2026 MAKA. Concept site: nothing here is for sale, and MAKA isn't affiliated with the labels listed. The Cap City, SVG Worldwide, Pestle & Mortar Clothing, Futuremade Studio and Nerdunit are real Malaysian labels; piece names, prices and links come from their own shops (${SETTINGS.checked}) to show how listings would look. The pictures are MAKA's simplified 3D stand-ins, not their designs or photos. Sneaker picture made from "Materials Variants Shoe" by Shopify, CC BY 4.0, changed.`;
  $('#rwName').textContent = RIWAYAT.name; $('#rwTag').textContent = RIWAYAT.tagline;
  $('#rwFeedT').textContent = RIWAYAT.feedTitle; $('#rwFeedS').textContent = RIWAYAT.feedSub;
  $('#rwFeed').innerHTML = RIWAYAT.social.map(postCard).join('');
  $('#rwLabels').innerHTML = BRANDS.map(labelCard).join('');
  $('#rwTeam').innerHTML = RIWAYAT.team.map(member).join('');
  $('#ckName').textContent = CHETAK.name; $('#ckTag').textContent = CHETAK.tagline;
  $('#ckPanels').innerHTML = CHETAK.panels.map(p => `<div><span class="num">${p.num}</span><h3>${esc(p.title)}</h3><p>${esc(p.body)}</p></div>`).join('');
  $('#ckAboutT').textContent = CHETAK.aboutTitle;
  $('#ckAbout').innerHTML = CHETAK.aboutBody.map(t => `<p>${esc(t)}</p>`).join('');
  $('#ckTeam').innerHTML = CHETAK.team.map(member).join('');
}

/* ---------- marketplace: filters, sort, search ---------- */
Object.assign(filter, { inStock: false, sale: false, sort: 'featured' });
function marketList(ignore) {
  const q = filter.q.trim().toLowerCase();
  return PRODUCTS.filter(p => (ignore === 'cat' || filter.cat === 'All' || p.cat === filter.cat) && (ignore === 'brand' || filter.brand === 'all' || p.brand === filter.brand)
    && (!filter.inStock || !allSold(p)) && (!filter.sale || p.was)
    && (!q || (p.name + ' ' + B(p.brand).name + ' ' + p.cat + ' ' + p.colors.map(c => c[0]).join(' ')).toLowerCase().includes(q)));
}
function renderMarket() {
  const byCat = marketList('cat'), byBrand = marketList('brand');
  const opt = (attr, v, label, n, on) => `<button class="fopt" ${attr}="${v}" aria-pressed="${on}">${esc(label)}<small>${n}</small></button>`;
  $('#fCats').innerHTML = CATEGORIES.map(c => opt('data-c', c, c === 'All' ? 'Everything' : c, c === 'All' ? byCat.length : byCat.filter(p => p.cat === c).length, filter.cat === c)).join('');
  $('#fBrands').innerHTML = opt('data-b', 'all', 'All labels', byBrand.length, filter.brand === 'all') + BRANDS.map(b => opt('data-b', b.id, b.name, byBrand.filter(p => p.brand === b.id).length, filter.brand === b.id)).join('');
  $('#mChips').innerHTML = CATEGORIES.map(c => `<button class="chip" data-c="${c}" aria-pressed="${filter.cat === c}">${c === 'All' ? 'All' : c}</button>`).join('') +
    `<select class="chip" id="mBrand" aria-label="Label"><option value="all">All labels</option>${BRANDS.map(b => `<option value="${b.id}" ${filter.brand === b.id ? 'selected' : ''}>${esc(b.name)}</option>`).join('')}</select>` +
    `<button class="chip" data-stock="1" aria-pressed="${filter.inStock}">In stock</button><button class="chip" data-salef="1" aria-pressed="${filter.sale}">On sale</button>`;
  $('#mBrand').onchange = e => { filter.brand = e.target.value; renderMarket(); };
  $('#inStock').checked = filter.inStock; $('#onSale').checked = filter.sale;
  let list = marketList();
  if (filter.sort === 'low') list = [...list].sort((a, b) => (a.price ?? 1e9) - (b.price ?? 1e9));
  else if (filter.sort === 'high') list = [...list].sort((a, b) => (b.price ?? -1) - (a.price ?? -1));
  else if (filter.sort === 'featured') list = [...list].sort((a, b) => (b.best || 0) - (a.best || 0));
  $('#count').textContent = `${list.length} piece${list.length === 1 ? '' : 's'}${filter.q.trim() ? ` for "${filter.q.trim()}"` : ''}`;
  $('#grid').innerHTML = list.length ? list.map(productCard).join('') : '<p class="empty">Nothing matches. Try another label, or clear the search.</p>';
  fillAll($('#grid'));
}

/* ---------- bag ---------- */
const scrim = $('#scrim'), drawer = $('#drawer'), modal = $('#modal');
function closeAll() { [scrim, drawer, modal].forEach(e => e.classList.remove('on')); drawer.setAttribute('aria-hidden', 'true'); }
function addToBag(pid, ci, size) {
  const p = P(pid);
  if (!p) return; if (p.soon) { toast(p.name + ' is coming soon. You can try it on for now.'); return; }
  if (soldOut(p, ci)) { toast('That colour is sold out at ' + B(p.brand).name + '.'); return; }
  size = size || (p.style === 'fitted' ? SIZES.fitted : SIZES[p.cat])[0];
  const line = bag.find(l => l.pid === pid && l.ci === ci && l.size === size);
  line ? line.qty++ : bag.push({ pid, ci, size, qty: 1 });
  renderBag(); toast(p.name + ' added to bag');
}
function renderBag() {
  const n = bag.reduce((a, l) => a + l.qty, 0);
  $('#bagN').textContent = $('#bagTabN').textContent = n || '';
  $('#bag').setAttribute('aria-label', `Open bag, ${n} item${n === 1 ? '' : 's'}`);
  $('#items').innerHTML = n ? bag.map((l, k) => {
    const p = P(l.pid);
    return `<div class="it">${media(p, l.ci)}
      <div><b>${esc(p.name)}</b><small>${esc(p.colors[l.ci][0])} · ${l.size}</small>
      <div class="qty"><button data-qk="${k}" data-d="-1" aria-label="One less">−</button>${l.qty}<button data-qk="${k}" data-d="1" aria-label="One more">+</button></div></div>
      <div style="text-align:right"><span class="price">${money(Math.round(p.price * l.qty * 100) / 100)}</span><br><button class="rm" data-rm="${k}">Remove</button></div></div>`;
  }).join('') : '<p class="empty">Your bag is empty. Add a piece and try it on the model.</p>';
  $('#sub').textContent = money(Math.round(bag.reduce((a, l) => a + P(l.pid).price * l.qty, 0) * 100) / 100);
  fillAll($('#items'));
}
function openBag() { closeAll(); drawer.classList.add('on'); scrim.classList.add('on'); drawer.setAttribute('aria-hidden', 'false'); drawer.querySelector('.x').focus(); }
function openProduct(pid, ci) {
  const p = P(pid); if (!p) return;
  const br = B(p.brand), sizes = p.style === 'fitted' ? SIZES.fitted : SIZES[p.cat];
  ci = ci == null ? firstCi(p) : Math.min(+ci, p.colors.length - 1);
  let size = sizes[0], view = 0;
  const draw = () => {
    const so = soldOut(p, ci), photos = p.photos || [];
    const main = view < photos.length ? `<div class="shot photo"><img src="${imgUrl(photos[view])}" alt="${esc(p.name)} photo ${view + 1}"></div>` : `<div class="shot" data-shot="${p.id}-${ci}" role="img" aria-label="${esc(p.name)}, ${esc(p.colors[ci][0])}, 3D view"></div>`;
    const thumbs = photos.length ? `<div class="gal">${photos.map((id, i) => `<button data-gv="${i}" aria-pressed="${view === i}" aria-label="Photo ${i + 1}"><img src="${imgUrl(id)}" alt=""></button>`).join('')}<button data-gv="${photos.length}" aria-pressed="${view >= photos.length}" aria-label="3D view">3D</button></div>` : '';
    modal.innerHTML = `<div class="mleft">${main}${thumbs}</div>
    <div id="mi"><button class="x" data-close aria-label="Close">✕</button>
      <span class="brand">${esc(br.name)}</span><h3>${esc(p.name)}</h3>
      <div>${priceHtml(p)}</div>
      ${p.desc ? `<p class="desc">${esc(p.desc)}</p>` : ''}
      <span class="lbl">Colour · ${esc(p.colors[ci][0])}${so ? ' (sold out)' : ''}</span>
      <div class="sw">${p.colors.map((c, i) => `<button class="dot" style="${swatch(c)}" aria-label="${esc(c[0])}${c[2] ? ', sold out' : ''}" aria-pressed="${i === ci}" data-mci="${i}"></button>`).join('')}</div>
      <span class="lbl">Size</span><div class="sizes">${sizes.map(s => `<button class="chip" aria-pressed="${s === size}" data-ms="${s}">${s}</button>`).join('')}</div>
      <div class="mbtns"><button class="btn" data-try="${p.id}" data-ci="${ci}"><svg class="ic"><use href="#i-cube"/></svg>Try on</button><button class="btn pri" id="mAdd" ${so || p.soon ? 'disabled' : ''}>${p.soon ? 'Coming soon' : so ? 'Sold out' : 'Add to bag'}</button></div>
      ${p.url ? `<p class="src"><a href="${esc(p.url)}" target="_blank" rel="noopener">See this piece on ${esc(br.name)}'s own shop ↗</a> (price checked ${SETTINGS.checked})</p>` : br.url ? `<p class="src">Listed on <a href="${esc(br.url)}" target="_blank" rel="noopener">${esc(br.name)}'s own shop ↗</a> (${SETTINGS.checked})</p>` : ''}
    </div>`;
    fillAll(modal, true);
  };
  modal.onclick = e => {
    const t = e.target.closest('button'); if (!t) return;
    if (t.dataset.mci) { ci = +t.dataset.mci; if ((p.photos || []).length) view = p.photos.length; draw(); }
    else if (t.dataset.gv) { view = +t.dataset.gv; draw(); }
    else if (t.dataset.ms) { size = t.dataset.ms; modal.querySelectorAll('[data-ms]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.ms === size))); }
    else if (t.id === 'mAdd') { addToBag(p.id, ci, size); closeAll(); }
  };
  draw(); closeAll(); modal.classList.add('on'); scrim.classList.add('on');
  modal.querySelector('.x').focus();
}

/* ---------- fitting room stage ---------- */
const stageEl = $('#stage');
let studio = null, renderer, scene, camera, controls, wardrobe = null, onScreen = true, mode = '3d', tween = null, sized = false;
// whole figure in view, for whoever is standing there, with a little room above the head and below the shoes
const TARGET = new THREE.Vector3(0, 0.96, 0), aimAt = () => TARGET.set(0, figHeight(state.fig) / 2 + 0.015, 0);
function fitDist() { const tf = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)), h = figHeight(state.fig) / 2; return Math.max((h + 0.12) / tf, 0.47 / (tf * camera.aspect)); }
function initStage() {
  // phones get fewer blended frames and a smaller shadow picture; the look is the same
  const small = matchMedia('(max-width: 900px)').matches || (navigator.hardwareConcurrency || 8) <= 4;
  studio = new Studio({ samples: small ? 32 : 56, maxRatio: 2, shadow: small ? 1536 : 2048 }); ({ renderer, scene, camera } = studio);
  stageEl.prepend(renderer.domElement); stageEl.classList.add('first', 'loading'); stageEl.style.background = BACKDROP;
  controls = new OrbitControls(camera, renderer.domElement);
  controls.target.copy(TARGET); controls.enableDamping = true; controls.dampingFactor = 0.09;
  controls.minDistance = 0.55; controls.maxDistance = 7; controls.rotateSpeed = 0.8; controls.zoomSpeed = 0.9;
  controls.addEventListener('change', () => { studio.touch(); syncTurn(); clampPan(); });
  controls.addEventListener('start', () => { $('#hint').style.opacity = '0'; tween = null; });
  new ResizeObserver(resize).observe(stageEl);
  new IntersectionObserver(es => { onScreen = es[es.length - 1].isIntersecting; }).observe(stageEl);   // nothing is drawn while the model is scrolled away
  warmup(); resize(); setMode('3d', true);
  requestAnimationFrame(loop);
}
function resize() {
  const w = stageEl.clientWidth, h = stageEl.clientHeight; if (!w || !h) return;
  studio.setSize(w, h);
  if (!sized) { sized = true; controls.target.copy(aimAt()); placeCamera(HOME, fitDist()); }
}
// the model stands a little turned and is seen from slightly above, so a cap reads as a cap
const HOME = 0.47, eye = () => mode === '2d' ? Math.PI / 2 - 0.02 : 1.47;
function placeCamera(az, dist, polar = eye()) {
  const t = controls.target;
  camera.position.set(t.x + Math.sin(polar) * Math.sin(az) * dist, t.y + Math.cos(polar) * dist, t.z + Math.sin(polar) * Math.cos(az) * dist);
  camera.lookAt(t); controls.update(); studio.touch();
}
function loop(now) {
  requestAnimationFrame(loop);
  if (tween) {
    const k = Math.min(1, (now - tween.t0) / tween.ms), e = k < 0.5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2;
    controls.target.lerpVectors(tween.ta, tween.tb, e);
    placeCamera(tween.a + (tween.b - tween.a) * e, tween.da + (tween.db - tween.da) * e);
    if (k >= 1) tween = null;
  }
  controls.update();   // it calls studio.touch() itself when the view changes
  if (onScreen && stageEl.offsetParent && document.visibilityState === 'visible') studio.frame(now);
}
const curDist = () => camera.position.distanceTo(controls.target);
function goTo(azDeg, dist = curDist(), target = controls.target.clone()) {
  let a = controls.getAzimuthalAngle(), b = THREE.MathUtils.degToRad(azDeg);
  while (b - a > Math.PI) b -= Math.PI * 2; while (a - b > Math.PI) b += Math.PI * 2;
  if (reduced) { controls.target.copy(target); placeCamera(b, dist); return; }
  tween = { a, b, da: curDist(), db: dist, ta: controls.target.clone(), tb: target, t0: performance.now(), ms: 550 };
}
function clampPan() {
  const t = controls.target, c = new THREE.Vector3(THREE.MathUtils.clamp(t.x, -0.45, 0.45), THREE.MathUtils.clamp(t.y, 0.05, 1.8), 0);
  if (!c.equals(t)) { const d = c.clone().sub(t); t.add(d); camera.position.add(d); }
}
function setMode(m, instant) {
  mode = m;
  $('#m2d').setAttribute('aria-pressed', String(m === '2d')); $('#m3d').setAttribute('aria-pressed', String(m === '3d'));
  $('#turnRow').hidden = m === '2d';
  const hint = $('#hint'); hint.style.opacity = '1'; clearTimeout(setMode.t); setMode.t = setTimeout(() => { hint.style.opacity = '0'; }, 5000);   // then the shoes are free to see
  if (m === '3d') {
    Object.assign(controls, { enableRotate: true, enablePan: false, zoomToCursor: false, minPolarAngle: 1.2, maxPolarAngle: 1.72 });
    controls.mouseButtons = { LEFT: THREE.MOUSE.ROTATE, MIDDLE: THREE.MOUSE.DOLLY, RIGHT: THREE.MOUSE.ROTATE };
    controls.touches = { ONE: THREE.TOUCH.ROTATE, TWO: THREE.TOUCH.DOLLY_ROTATE };
    hint.textContent = 'Drag left or right to turn the model';
    const t = new THREE.Vector3(0, THREE.MathUtils.clamp(controls.target.y, 0.3, 1.5), 0);
    if (instant) { controls.target.copy(t); placeCamera(controls.getAzimuthalAngle(), curDist()); }
    else goTo(THREE.MathUtils.radToDeg(controls.getAzimuthalAngle()), curDist(), t);
  } else {
    Object.assign(controls, { enableRotate: false, enablePan: true, screenSpacePanning: true, zoomToCursor: true, minPolarAngle: 0, maxPolarAngle: Math.PI });
    controls.mouseButtons = { LEFT: THREE.MOUSE.PAN, MIDDLE: THREE.MOUSE.DOLLY, RIGHT: THREE.MOUSE.PAN };
    controls.touches = { ONE: THREE.TOUCH.PAN, TWO: THREE.TOUCH.DOLLY_PAN };
    hint.textContent = 'Pinch, scroll or use + to zoom. Drag to look around.';
    goTo(0, curDist(), controls.target.clone());
  }
}
function zoomBy(f) { goTo(THREE.MathUtils.radToDeg(controls.getAzimuthalAngle()), THREE.MathUtils.clamp(curDist() * f, controls.minDistance, controls.maxDistance), controls.target.clone()); }
function syncTurn() { const el = $('#turn'); if (document.activeElement !== el) el.value = Math.round(THREE.MathUtils.radToDeg(controls.getAzimuthalAngle())); }
// the model is the mannequin from wardrobe3d.js (Tall for Man, Petite for Woman). A change is loaded in the background and
// put on in one go, so the outfit on screen stays until the new one is ready.
let dressing = 0;
async function syncOutfit() {
  if (!scene || view !== '3d') return; const my = ++dressing;
  if (!wardrobe) { wardrobe = new Wardrobe3D(scene, { onchange: () => studio.changed() }); wardrobe.setSkin(state.skin); }
  const pieces = {}, wait = setTimeout(() => stageEl.classList.add('loading'), 250);
  for (const [k] of SLOTS) { const r = resolve(k); pieces[k] = { r, sig: r ? r.sig : 'none' }; }
  try {
    await Promise.all(Object.values(pieces).map(({ r }) => r && r.p && preload(r.p))); if (my !== dressing) return;
    const res = await wardrobe.dress({ fig: state.fig, hijab: state.hijab, pieces }); if (res.stale || my !== dressing) return; stageEl.classList.remove('first');
    const h = SLOTS.filter(([k]) => res.held[k] && pieces[k].r).map(([k]) => pieces[k].r.label);
    const note = $('#heldNote'); if (note) { note.hidden = !h.length; note.textContent = h.length ? `Not on the 3D model yet: ${h.join(', ')}.` : ''; }
  } catch (err) { console.error(err); toast('That piece didn\'t load. Check your connection and try again.'); }
  finally { clearTimeout(wait); if (my === dressing) stageEl.classList.remove('loading'); }
}
// start loading a piece as soon as someone points at it
document.addEventListener('pointerover', e => {
  if (view !== '3d' || !scene) return; const b = e.target.closest && e.target.closest('[data-pick],[data-owns]'); if (!b) return; const k = b.dataset.slot;
  if (b.dataset.pick) { const p = P(b.dataset.pick); if (p) prefetch(k, pieceOf(p, 0), state.fig); }
  else { const st = STYLES[k].find(x => x[0] === b.dataset.owns); if (st) prefetch(k, { style: st[0].split('-')[0], variant: st[0], fabric: st[2] }, state.fig); }
}, { passive: true });

/* ---------- colour read ---------- */
function hsl(h) {
  const [r, g, b] = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), d = mx - mn, l = (mx + mn) / 2;
  const s = d === 0 ? 0 : d / (1 - Math.abs(2 * l - 1)); let hu = 0;
  if (d) { hu = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4; hu = (hu * 60 + 360) % 360; }
  return { h: hu, s, l };
}
function quickRead(cols) {
  if (cols.length < 2) return 'Add at least two pieces to compare.';
  const acc = cols.map(hsl).filter(c => c.s > 0.25 && c.l > 0.2 && c.l < 0.84);
  if (!acc.length) return 'Colour read: all neutrals, so these go together easily. One colour piece would lift it.';
  if (acc.length === 1) return 'Colour read: one colour against neutrals. This usually looks balanced.';
  const hs = acc.map(a => a.h), sp = Math.max(...hs) - Math.min(...hs);
  if (acc.length === 2 && (sp < 40 || sp > 320)) return 'Colour read: two close colours, so the outfit looks tonal.';
  return 'Colour read: more than one strong colour. Try swapping one piece for a neutral.';
}
let renderStudio = function () {
  const items = SLOTS.map(([k]) => resolve(k)).filter(Boolean);
  $('#palette').innerHTML = items.map(i => `<i style="background:${i.hex || i.color}" title="${esc(i.label)}"></i>`).join('');
  $('#read').textContent = quickRead(items.map(i => i.hex || i.color));
  stageEl.setAttribute('aria-label', 'Model wearing: ' + items.map(i => i.label).join('; '));
  $('#skins').innerHTML = SKIN.map(([n, h]) => `<button class="dot" style="background:${h}" aria-label="${n} skin tone" aria-pressed="${state.skin === h}" data-skin="${h}"></button>`).join('');
  $('#figs').innerHTML = FIGURES.map(([k, n]) => `<button aria-pressed="${state.fig === k}" data-fig="${k}">${n}</button>`).join('');
  $('#hijabs').hidden = state.fig !== 'hijab';
  $('#hijabs').innerHTML = HIJAB.map(([n, h]) => `<button class="dot" style="background:${h}" aria-label="${n} hijab" title="${n}" aria-pressed="${state.hijab === h}" data-hijab="${h}"></button>`).join('');
  const keep = {}; document.querySelectorAll('.picker').forEach(el => keep[el.dataset.slot] = el.scrollLeft);
  $('#slots').innerHTML = SLOTS.map(([k, name, canNone, canShop]) => {
    const s = state.slots[k], r = resolve(k);
    const opts = (canNone ? [['none', 'None']] : []).concat([['own', 'Mine']], canShop ? [['shop', 'Shop']] : []);
    const seg = opts.map(([v, l]) => `<button data-src="${v}" data-slot="${k}" aria-pressed="${s.src === v}">${l}</button>`).join('');
    let panel = '';
    if (s.src === 'none') panel = '<p class="now">Nothing here.</p>';
    if (s.src === 'own') {
      const o = state.own[k];
      panel = `<p class="now">${esc(r.label)}</p><div class="dots" role="group" aria-label="Colour of your ${name.toLowerCase()}">` +
        OWN_COLORS.map(([n, h]) => `<button class="dot" style="background:${h}" aria-label="${n}" aria-pressed="${o.color === h}" data-ownc="${h}" data-slot="${k}"></button>`).join('') +
        `</div><div class="owns">` + STYLES[k].map(([v, l]) => `<button class="chip" data-owns="${v}" data-slot="${k}" aria-pressed="${o.style === v}">${l}</button>`).join('') + '</div>';
    }
    if (s.src === 'shop') {
      panel = `<p class="now">${esc(r.label)}</p><div class="picker" data-slot="${k}">` +
        PRODUCTS.filter(p => SLOT_OF[p.cat] === k).map(p => p.colors.map((c, ci) => `<button class="pick" data-pick="${p.id}" data-ci="${ci}" data-slot="${k}" aria-pressed="${s.pid === p.id && s.ci === ci}" aria-label="${esc(p.name)}, ${esc(c[0])}"><div class="shot" data-shot="${p.id}-${ci}"></div><span>${esc(p.name)}</span><small>${esc(B(p.brand).name)} · ${esc(c[0])}${p.soon ? ' · Coming soon' : ''}</small></button>`).join('')).join('') + '</div>';
    }
    return `<div class="slot"><header><h3>${name}</h3><div class="seg" role="group" aria-label="${name} comes from">${seg}</div></header>${panel}</div>`;
  }).join('');
  document.querySelectorAll('.picker').forEach(el => { if (keep[el.dataset.slot] != null) el.scrollLeft = keep[el.dataset.slot]; });
  fillAll($('#slots'));
  syncOutfit();
}
function tryOn(pid, ci) {
  const p = P(pid); state.slots[SLOT_OF[p.cat]] = { src: 'shop', pid, ci: +ci };
  renderStudio(); closeAll();
  if (location.hash.slice(1) in PAGES) location.hash = 'fitting'; else document.getElementById('fitting').scrollIntoView();
  toast(p.name + ' is in your outfit.');
}

/* ---------- Kota Map (loads when you scroll near it) ---------- */
var kotaWatch = null;
function startKota() {
  const root = $('#kotaRoot'); if (!root) return;
  if (kotaWatch) kotaWatch.disconnect();
  kotaWatch = new IntersectionObserver(async es => {
    if (!es.some(e => e.isIntersecting)) return;
    kotaWatch.disconnect();
    try { const { initKota } = await import('./kota.js'); await initKota({ root, brands: BRANDS, products: PRODUCTS, productCard, esc }); }
    catch (err) { console.error(err); root.innerHTML = '<p class="kload">The map couldn\'t load. Refresh to try again.</p>'; }
  }, { rootMargin: '600px' });
  kotaWatch.observe(root);
}

/* ---------- AI photo try-on ---------- */
const pt = { on: false, who: null, own: null, busy: false, last: {} };
const fitEl = document.querySelector('.fit');
function photoPieces() {
  // pieces from the shop in the Top and Bottoms slots; "Mine" means keep what the person is wearing in the photo
  return ['top', 'bottom'].map(k => state.slots[k]).filter(s => s.src === 'shop').map(s => P(s.pid)).filter(p => p && !p.soon);   // the AI view only knows pieces that are in the shop
}
let view = 'mix';
// the 3D model only loads when someone opens it
let gl = null;
function open3d() {
  if (gl !== null) return gl;
  try { initStage(); gl = true; } catch (err) {
    console.error(err); gl = false;
    stageEl.innerHTML = '<div class="nogl">The 3D model needs WebGL, which this browser has turned off. Mix &amp; match still works.</div>';
  }
  return gl;
}

/* ---------- mix and match ---------- */
const same = (a, b) => a.src === b.src && a.pid === b.pid && a.ci === b.ci && (!a.color || a.color === b.color);
function deckOf(k) {
  if (k === 'shoes') return OWN_COLORS.map(([, h]) => ({ src: 'own', color: h }));
  const shop = PRODUCTS.filter(p => SLOT_OF[p.cat] === k).flatMap(p => p.colors.map((c, ci) => ({ src: 'shop', pid: p.id, ci })));
  return [...shop, { src: 'own' }, ...(k === 'hat' ? [{ src: 'none' }] : [])];
}
const nowAt = k => k === 'shoes' ? { src: 'own', color: state.own.shoes.color } : state.slots[k];
const indexOf = k => Math.max(0, deckOf(k).findIndex(o => same(o, nowAt(k))));
function wear(k, o) { if (o.color) state.own[k].color = o.color; state.slots[k] = o.src === 'shop' ? { src: 'shop', pid: o.pid, ci: o.ci } : { src: o.src }; }
function resolveAt(k, o) {
  const s = state.slots[k], c = state.own[k].color; wear(k, o); const r = resolve(k); state.slots[k] = s; state.own[k].color = c;
  if (r && r.p) preload(r.p); return r;
}
const mix = startMix({ el: $('#mstage'), deckOf, indexOf, resolveAt, pick: (k, o) => { wear(k, o); renderStudio(); }, onLock: (k, on) => toast(on ? 'Kept. Shuffle won\'t change it.' : 'Shuffle can change it again.') });
function shuffle() {
  const strong = o => o.filter(Boolean).filter(r => { const c = hsl(r.hex || r.color); return c.s > 0.25 && c.l > 0.2 && c.l < 0.84; }).length;
  const ks = ['hat', 'top', 'bottom', 'shoes'].filter(k => !mix.locked[k]); if (!ks.length) return toast('Every piece is kept. Unlock one to shuffle.');
  let best = null;
  for (let i = 0; i < 14; i++) {      // a few random outfits, keep the one whose colours sit together
    const o = {}; for (const k of ks) { const d = deckOf(k).filter(x => x.src !== 'shop' || !soldOut(P(x.pid), x.ci)); o[k] = d[Math.random() * d.length | 0]; }
    const n = strong(['hat', 'top', 'bottom', 'shoes'].map(k => o[k] ? resolveAt(k, o[k]) : resolve(k))), moved = ks.filter(k => !same(o[k], nowAt(k))).length, score = -Math.abs(n - 1) * 2 + moved + Math.random();
    if (!best || score > best.score) best = { o, score };
  }
  for (const k of ks) wear(k, best.o[k]); renderStudio();
}
const canBuy = (p, ci) => !p.soon && !soldOut(p, ci);
const shopPieces = () => ['hat', 'top', 'bottom'].map(k => state.slots[k]).filter(s => s.src === 'shop' && P(s.pid));
const saved = () => store.get('outfits', []);
function renderBar() {
  const list = SLOTS.map(([k]) => [k, resolve(k)]).filter(([, r]) => r), buy = shopPieces(), can = buy.filter(s => canBuy(P(s.pid), s.ci));
  $('#mlist').innerHTML = list.map(([k, r]) => { const s = state.slots[k]; return r.p
    ? `<li><button data-open="${r.p.id}" data-ci="${s.ci}"><b>${esc(r.p.name)}</b><small>${esc(B(r.p.brand).name)} · ${esc(r.p.colors[s.ci][0])}${soldOut(r.p, s.ci) ? ' · sold out' : ''}</small></button><span>${r.p.soon ? '<span class="soon">Coming soon</span>' : money(r.p.price)}</span></li>`
    : `<li><div><b>${esc(r.label)}</b></div><span class="own">Yours</span></li>`; }).join('');
  $('#mbag').disabled = !can.length; $('#mbag').textContent = can.length ? `Add ${can.length === 1 ? 'piece' : 'outfit'} to bag · ${money(Math.round(can.reduce((a, s) => a + P(s.pid).price, 0) * 100) / 100)}` : buy.length ? (buy.some(s => P(s.pid).soon) ? 'Coming soon' : 'Sold out') : 'Pick a shop piece';
  const sv = saved(); $('#msaved').hidden = !sv.length;
  $('#msaved').innerHTML = sv.map((o, i) => `<div class="svd"><button data-wear="${i}" aria-label="Wear saved outfit ${i + 1}"><img src="${o.pic}" alt=""></button><button class="rmv" data-unsave="${i}" aria-label="Remove saved outfit ${i + 1}">✕</button></div>`).join('');
}
$('#mshuffle').onclick = shuffle;
$('#mbag').onclick = () => { const can = shopPieces().filter(s => canBuy(P(s.pid), s.ci)); for (const s of can) addToBag(s.pid, s.ci); toast(can.length === 1 ? 'Added to bag. Check the size there.' : `${can.length} pieces added. Check the sizes in your bag.`); };
$('#msave').onclick = async () => {
  const o = {}; for (const [k] of SLOTS) o[k] = resolve(k);
  const it = { slots: JSON.parse(JSON.stringify(state.slots)), own: JSON.parse(JSON.stringify(state.own)), pic: await outfitPicture(o, 260) };
  store.set('outfits', [it, ...saved()].slice(0, 12)); renderBar(); toast('Outfit saved on this device.');
};
$('#msaved').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return; const sv = saved();
  if (b.dataset.unsave) { sv.splice(+b.dataset.unsave, 1); store.set('outfits', sv); return renderBar(); }
  const o = sv[+b.dataset.wear]; if (!o) return;
  state.slots = JSON.parse(JSON.stringify(o.slots)); state.own = { ...state.own, ...JSON.parse(JSON.stringify(o.own)) }; renderStudio();
});
$('#vMix').onclick = () => setView('mix');
function setView(on) {
  view = on === true ? 'photo' : on || '3d'; on = view === 'photo'; pt.on = on;
  fitEl.classList.toggle('photo-mode', on); fitEl.classList.toggle('mix-mode', view === 'mix');
  $('#mstage').hidden = $('#mbar').hidden = view !== 'mix'; $('#vMix').setAttribute('aria-pressed', String(view === 'mix'));
  $('#pstage').hidden = $('#pctl').hidden = !on;
  $('#vPhoto').setAttribute('aria-pressed', String(on)); $('#v3d').setAttribute('aria-pressed', String(view === '3d'));
  if (on) { renderPhoto(); loadQuota(); } else if (view === 'mix') mix.draw(); else if (open3d()) { syncOutfit(); studio.touch(); }
}
function renderPhoto() {
  if (!pt.who) pt.who = MODELS[0] ? MODELS[0].id : 'own';
  $('#pmodels').innerHTML = MODELS.map(m => `<button class="pm" data-who="${m.id}" aria-pressed="${pt.who === m.id}" aria-label="Dress ${esc(m.name)}"><img src="${imgUrl(m.img)}" alt=""></button>`).join('') +
    `<button class="pm own" data-who="own" aria-pressed="${pt.who === 'own'}">${pt.own ? `<img src="${pt.own}" alt="Your photo">` : 'Use my photo'}</button>`;
  const ok = photoPieces();
  const keep = ['top', 'bottom'].filter(k => state.slots[k].src !== 'shop' || (P(state.slots[k].pid) || {}).soon).map(k => k === 'top' ? 'top' : 'bottoms');
  const who = pt.who === 'own' ? 'you' : 'the model';
  $('#pwhat').innerHTML = ok.length
    ? `Dressing ${who} in <b>${ok.map(p => esc(p.name)).join('</b> and <b>')}</b>.${keep.length ? ` Keeping ${who === 'you' ? 'your' : 'their'} own ${keep.join(' and ')} from the photo.` : ''}`
    : 'Pick a top or bottoms from the shop on the right, then make the photo.';
  $('#pnote').textContent = pt.who === 'own' ? 'Your photo is sent to an AI image service (Google Gemini or OpenRouter) to make the picture. MAKA doesn\'t keep it.' : 'Hats and shoes stay in the 3D view. AI pictures can get small details wrong.';
  $('#pgo').disabled = pt.busy || !ok.length || (pt.who === 'own' && !pt.own) || (pq && pq.left <= 0 && !pt.last[resultKey(ok)]);
  renderQuota();
  const key = resultKey(ok);
  const img = $('#pimg'), empty = $('#pempty');
  const show = pt.last[key] || (pt.who === 'own' ? pt.own : (MODELS.find(m => m.id === pt.who) || {}).img && imgUrl(MODELS.find(m => m.id === pt.who).img));
  if (show) { img.src = show; img.alt = pt.last[key] ? 'AI photo of the outfit' : 'Photo to dress'; empty.hidden = true; }
  else { img.removeAttribute('src'); empty.hidden = false; empty.innerHTML = '<b>Use your own photo</b><span>Upload a full-body photo of yourself standing and facing the camera. You\'ll see the pieces on you, next to the clothes you\'re already wearing.</span><button class="btn pri" data-pickown="1" style="justify-self:center;margin-top:8px">Upload a photo</button>'; }
}
const resultKey = ok => (pt.who === 'own' ? 'own:' + (pt.own || '').length : pt.who) + '|' + ok.map(p => p.id).join('+');
async function shrinkPhoto(file) {
  const src = await new Promise((res, rej) => { const im = new Image(); im.onload = () => res(im); im.onerror = () => rej(new Error("That file isn't a photo this browser can open.")); im.src = URL.createObjectURL(file); });
  const k = Math.min(1, 1400 / Math.max(src.naturalWidth, src.naturalHeight));
  const cv = document.createElement('canvas'); cv.width = Math.round(src.naturalWidth * k); cv.height = Math.round(src.naturalHeight * k);
  cv.getContext('2d').drawImage(src, 0, 0, cv.width, cv.height); URL.revokeObjectURL(src.src);
  return cv.toDataURL('image/jpeg', 0.9);
}
// a clean front picture of a 3D piece, used by the AI when a product has no uploaded photo
async function garmentShot(p) {
  const slot = SLOT_OF[p.cat], s = state.slots[slot], ci = s && s.pid === p.id ? Math.min(s.ci || 0, p.colors.length - 1) : 0;
  await preload(p); const flat = await flatPiece(slot, pieceAt(p, ci)).catch(() => null);
  const png = flat ? flat.url : await withShot(async () => {
    const d = await draped(slot, p, ci);
    if (!d) return photo(buildGarment(slot, p.style, colorOf(p, ci), p.fabric, p), 768, 960, 0, 0.04);
    const u = photo(shotHold, 768, 960, 0, 0.04, { c: d.c, half: d.half }, true); d.w.hideBody(false); return u;
  });
  return new Promise(res => { const im = new Image(); im.onload = () => {
    const cv = document.createElement('canvas'); cv.width = im.width; cv.height = im.height; const x = cv.getContext('2d');
    x.fillStyle = '#fff'; x.fillRect(0, 0, cv.width, cv.height); x.drawImage(im, 0, 0); res(cv.toDataURL('image/jpeg', 0.9)); }; im.src = png; });
}
/* ---------- previews: free / account / day pass ---------- */
var pq = null;
async function loadQuota() {
  try { pq = await (await fetch('/api/tryon/quota', { cache: 'no-store' })).json(); } catch { pq = null; }
  if (pt.on) renderPhoto();
}
const inHours = t => { const m = Math.max(1, Math.round((t - Date.now()) / 60000)); return m >= 60 ? `${Math.floor(m / 60)}h ${m % 60}m` : `${m} min`; };
function renderQuota() {
  const el = $('#pquota'); if (!el) return;
  if (!pq || pq.error) { el.innerHTML = ''; return; }
  const who = pq.user ? `<span>Hi ${esc((pq.user.name || pq.user.email).split(' ')[0])} · <button data-acct="out">Sign out</button></span>` : '';
  if (pq.kind === 'pass') el.innerHTML = `<span class="pill">Day pass</span><span>Unlimited previews until <b>${new Date(pq.passUntil).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })}</b></span>${who}`;
  else if (pq.kind === 'account') el.innerHTML = `<span><b>${pq.left} of ${pq.total}</b> previews left${pq.left < pq.total && pq.resetsAt ? ` · next one back in ${inHours(pq.resetsAt)}` : ` every ${pq.windowH} hours`}</span><button data-acct="pass">Unlimited today, ${pq.passPrice}</button>${who}`;
  else el.innerHTML = pq.left > 0 ? `<span><b>1 free preview</b> without an account.</span><button data-acct="up">Sign up for 3 every 5 hours</button>` : `<span>Free preview used.</span><button data-acct="up">Make a free account for more</button><button data-acct="in">Sign in</button>`;
}
function acctSheet(mode) {
  document.getElementById('acct')?.remove();
  const el = document.createElement('div'); el.id = 'acct'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true');
  const close = () => el.remove();
  const tiers = `<div class="tiers"><div class="tier"><span><b>No account</b><small>Try it once</small></span><span class="pr">1 preview</span></div>
    <div class="tier"><span><b>Free account</b><small>Resets every 5 hours</small></span><span class="pr">3 previews</span></div>
    <div class="tier hot"><span><b>Day pass</b><small>Unlimited for 24 hours</small></span><span class="pr">${(pq && pq.passPrice) || 'RM2.00'}</span></div></div>`;
  const form = up => `<div class="tabs"><button data-m="up" aria-pressed="${up}">Sign up</button><button data-m="in" aria-pressed="${!up}">Sign in</button></div>
    <form>${up ? '<label>Name</label><input name="name" autocomplete="name" maxlength="60">' : ''}<label>Email</label><input name="email" type="email" autocomplete="email" required>
    <label>Password</label><input name="password" type="password" autocomplete="${up ? 'new-password' : 'current-password'}" minlength="${up ? 8 : 1}" required>
    <button class="go">${up ? 'Create free account' : 'Sign in'}</button><div class="err" role="alert"></div></form>`;
  const pay = () => `<span class="tag">Preview · payments not live yet</span><h3>Day pass</h3><p>Unlimited AI try-on previews for 24 hours.</p>
    <div class="pay"><button type="button" aria-pressed="true">FPX<small>Online banking</small></button><button type="button" aria-pressed="false">DuitNow<small>QR</small></button><button type="button" aria-pressed="false">Card<small>Visa / Mastercard</small></button></div>
    <div class="sum"><span>Day pass · 24 hours</span><span>${(pq && pq.passPrice) || 'RM2.00'}</span></div>
    <button class="go gold" data-pay="1">Pay ${(pq && pq.passPrice) || 'RM2.00'}</button><div class="err" role="alert"></div>`;
  const draw = m => {
    const signed = pq && pq.signedIn;
    const body = m.startsWith('pass') ? (signed ? pay() : `<h3>Get a day pass</h3><p>Sign in or make a free account first, so the pass is saved to you.</p>${form(m !== 'passin')}`)
      : `<h3>${m === 'in' ? 'Welcome back' : 'More free previews'}</h3><p>Make an account to see the clothes on you more often.</p>${tiers}${form(m !== 'in')}`;
    el.innerHTML = `<div class="box"><button class="x" aria-label="Close">✕</button>${body}</div>`;
    el.querySelector('.x').onclick = close;
    el.querySelectorAll('[data-m]').forEach(b => b.onclick = () => draw(m.startsWith('pass') ? 'pass' + b.dataset.m : b.dataset.m));
    el.querySelectorAll('.pay button').forEach(b => b.onclick = () => el.querySelectorAll('.pay button').forEach(x => x.setAttribute('aria-pressed', String(x === b))));
    const f = el.querySelector('form');
    if (f) f.onsubmit = async e => {
      e.preventDefault(); const err = f.querySelector('.err'), btn = f.querySelector('.go'); err.textContent = ''; btn.disabled = true;
      const up = f.querySelector('input[name=name]') !== null || f.querySelector('[autocomplete=new-password]');
      const d = Object.fromEntries(new FormData(f));
      try {
        const r = await fetch(up ? '/api/signup' : '/api/login', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Maka': '1' }, body: JSON.stringify(d) });
        const j = await r.json().catch(() => ({})); if (!r.ok) throw new Error(j.error || 'That didn\'t work. Try again.');
        await loadQuota(); if (m.startsWith('pass')) draw('pass'); else { close(); toast(up ? 'Account made. Enjoy your previews.' : 'Signed in.'); }
      } catch (x) { err.textContent = x.message; btn.disabled = false; }
    };
    const pb = el.querySelector('[data-pay]');
    if (pb) pb.onclick = async () => {
      const err = el.querySelector('.err'); pb.disabled = true;
      const r = await fetch('/api/pass/checkout', { method: 'POST', headers: { 'X-Maka': '1' } }); const j = await r.json().catch(() => ({}));
      if (r.ok) { await loadQuota(); close(); toast('Day pass on. Unlimited previews for 24 hours.'); }
      else { err.textContent = j.error || 'Payment didn\'t go through.'; pb.disabled = false; }
    };
  };
  draw(mode);
  el.addEventListener('click', e => { if (e.target === el) close(); });
  document.body.appendChild(el);
  el.querySelector('input, .go')?.focus();
}
$('#pquota').addEventListener('click', async e => {
  const b = e.target.closest('[data-acct]'); if (!b) return;
  if (b.dataset.acct === 'out') { await fetch('/api/logout', { method: 'POST', headers: { 'X-Maka': '1' } }); await loadQuota(); toast('Signed out.'); return; }
  acctSheet(b.dataset.acct);
});
async function makePhoto() {
  const ok = photoPieces(); if (!ok.length || pt.busy) return;
  pt.busy = true; $('#pbusy').hidden = false; $('#pgo').disabled = true;
  $('#pbusyT').textContent = ok.length > 1 ? `Dressing ${pt.who === 'own' ? 'you' : 'the model'} in ${ok.length} pieces…` : `Dressing ${pt.who === 'own' ? 'you' : 'the model'}…`;
  try {
    const garments = {};
    for (const p of ok) if (!(p.photos && p.photos.length)) garments[p.id] = await garmentShot(p);
    const body = { items: ok.map(p => p.id), garments, ...(pt.who === 'own' ? { photo: pt.own } : { modelId: pt.who }) };
    const r = await fetch('/api/tryon', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Maka': '1' }, body: JSON.stringify(body) });
    const j = await r.json().catch(() => ({}));
    if (r.status === 402) { await loadQuota(); acctSheet(j.quota === 'guest' ? 'up' : 'pass'); throw new Error(j.error); }
    if (!r.ok) throw new Error(j.error || 'The photo try-on didn\'t work. Try again.');
    pt.last[resultKey(ok)] = j.image;
    if (!j.cached) loadQuota();
  } catch (err) { toast(err.message); }
  pt.busy = false; $('#pbusy').hidden = true; renderPhoto();
}
$('#vPhoto').onclick = () => setView(true);
$('#v3d').onclick = () => setView('3d');
// someone is near the fitting room: fetch the outfit now, so the 3D view is quick to open (skipped when they save data or are on a slow line)
{ const net = navigator.connection || {}, near = new IntersectionObserver(es => {
    if (!es.some(e => e.isIntersecting)) return; near.disconnect(); if (net.saveData || /2g|3g/.test(net.effectiveType || '')) return;
    prefetchLook(state.fig, SLOTS.map(([k]) => [k, resolve(k)]).filter(x => x[1]));
  }, { rootMargin: '300px' }); near.observe($('#v3d')); }
$('#pgo').onclick = makePhoto;
$('#pown').onchange = async e => {
  const f = e.target.files[0]; e.target.value = ''; if (!f) return;
  try { pt.own = await shrinkPhoto(f); pt.who = 'own'; renderPhoto(); } catch (err) { toast(err.message); }
};
$('#pmodels').addEventListener('click', e => {
  const b = e.target.closest('[data-who]'); if (!b) return;
  if (b.dataset.who === 'own' && (!pt.own || pt.who === 'own')) { $('#pown').click(); pt.who = 'own'; renderPhoto(); return; }
  pt.who = b.dataset.who; renderPhoto();
});
$('#pstage').addEventListener('click', e => { if (e.target.closest('[data-pickown]')) $('#pown').click(); });
const _renderStudio = renderStudio;
renderStudio = function () { _renderStudio(); renderBar(); if (pt.on) renderPhoto(); else if (view === 'mix') mix.draw(); };

/* ---------- events ---------- */
const go = id => { if (location.hash.slice(1) in PAGES) location.hash = id; else document.getElementById(id).scrollIntoView(); };
document.addEventListener('click', e => {
  const t = e.target.closest('button, a, .card'); if (!t) { if (e.target === scrim) closeAll(); return; }
  const d = t.dataset;
  if (t.closest('#modal') && !d.try && !t.closest('[data-close]')) return;
  if (d.try) { e.preventDefault(); e.stopPropagation(); return tryOn(d.try, d.ci); }
  if (d.add) { e.stopPropagation(); return addToBag(d.add, +d.ci); }
  if (d.src) { const k = d.slot; state.slots[k] = d.src === 'shop' ? (state.slots[k].src === 'shop' ? state.slots[k] : { src: 'shop', pid: (PRODUCTS.find(p => SLOT_OF[p.cat] === k) || {}).id, ci: 0 }) : { src: d.src }; return renderStudio(); }
  if (d.ownc) { state.own[d.slot].color = d.ownc; return renderStudio(); }
  if (d.owns) { state.own[d.slot].style = d.owns; return renderStudio(); }
  if (d.pick) { state.slots[d.slot] = { src: 'shop', pid: d.pick, ci: +d.ci }; return renderStudio(); }
  if (d.skin) { state.skin = d.skin; store.set('skin', d.skin); renderStudio(); if (wardrobe) { wardrobe.setSkin(d.skin); studio.touch(); } return; }
  if (d.fig) { const whole = studio && Math.abs(curDist() - fitDist()) < 0.05 && Math.abs(controls.target.y - TARGET.y) < 0.02; state.fig = d.fig; if (whole) goTo(THREE.MathUtils.radToDeg(controls.getAzimuthalAngle()), fitDist(), aimAt().clone()); store.set('fig', d.fig); return renderStudio(); }
  if (d.hijab) { state.hijab = d.hijab; store.set('hijab', d.hijab); return renderStudio(); }
  if (d.view) return goTo(+d.view);
  if (d.sc) { const r = document.getElementById(d.sc); return r.scrollBy({ left: d.d * r.clientWidth * 0.8, behavior: reduced ? 'auto' : 'smooth' }); }
  if (d.qk) { const l = bag[d.qk]; l.qty += +d.d; if (l.qty < 1) bag.splice(d.qk, 1); return renderBag(); }
  if (d.rm) { bag.splice(d.rm, 1); return renderBag(); }
  if (d.b) { filter.brand = d.b; filter.cat = 'All'; renderMarket(); if (!t.classList.contains('fopt')) go('marketplace'); return; }
  if (d.c) { filter.cat = d.c; renderMarket(); if (d.go) go('marketplace'); return; }
  if (d.stock) { filter.inStock = !filter.inStock; return renderMarket(); }
  if (d.salef) { filter.sale = !filter.sale; return renderMarket(); }
  if (t.closest('[data-close]')) return closeAll();
  if (d.open) return openProduct(d.open, d.ci);
});
// on a phone the model stays at the top while the rows scroll: after a tap, bring that row out from under it
$('#slots').addEventListener('click', e => {
  const b = e.target.closest('[data-pick],[data-owns],[data-ownc],[data-src]'); if (!b || innerWidth > 900 || view === 'mix') return; const k = b.dataset.slot;
  requestAnimationFrame(() => { const s = [...document.querySelectorAll('#slots .slot')][SLOTS.findIndex(x => x[0] === k)], m = view === 'photo' ? $('#pstage') : stageEl; if (!s) return; const gap = s.getBoundingClientRect().top - m.getBoundingClientRect().bottom - 12; if (gap < 0) scrollBy({ top: gap, behavior: reduced ? 'auto' : 'smooth' }); });
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') closeAll();
  if (e.key === 'Enter' && e.target.classList && e.target.classList.contains('card')) openProduct(e.target.dataset.open);
});
let jumped = false;
$('#q').addEventListener('input', e => { filter.q = e.target.value; renderMarket(); if (!jumped && filter.q.trim().length > 1) { jumped = true; go('marketplace'); } if (!filter.q) jumped = false; });
$('#q').addEventListener('keydown', e => { if (e.key === 'Enter') go('marketplace'); });
$('#sort').onchange = e => { filter.sort = e.target.value; renderMarket(); };
$('#inStock').onchange = e => { filter.inStock = e.target.checked; renderMarket(); };
$('#onSale').onchange = e => { filter.sale = e.target.checked; renderMarket(); };
$('#bag').onclick = openBag; $('#bagTab').onclick = openBag;
$('#co').onclick = () => toast(bag.length ? 'Checkout is not connected yet.' : 'Add something first.');
function bagToModel() {
  if (!bag.length) { toast('Your bag is empty. Add a piece first.'); return; }
  for (const l of bag) state.slots[SLOT_OF[P(l.pid).cat]] = { src: 'shop', pid: l.pid, ci: l.ci };
  renderStudio(); closeAll(); go('fitting'); toast('Your bag is laid out.');
}
$('#tryBag').onclick = bagToModel; $('#bagTry').onclick = bagToModel;
$('#resetStudio').onclick = () => { const i = initial(); state.slots = i.slots; state.own = i.own; renderStudio(); };
$('#m2d').onclick = () => mode !== '2d' && setMode('2d');
$('#m3d').onclick = () => mode !== '3d' && setMode('3d');
$('#zin').onclick = () => zoomBy(0.75); $('#zout').onclick = () => zoomBy(1.33);
$('#zreset').onclick = () => goTo(mode === '2d' ? 0 : 27, fitDist(), aimAt().clone());
$('#turn').addEventListener('input', e => { tween = null; placeCamera(THREE.MathUtils.degToRad(+e.target.value), curDist()); $('#hint').style.opacity = '0'; });

/* ---------- routing: #riwayat and #chetak are their own pages ---------- */
const PAGES = { riwayat: 'pg-riwayat', chetak: 'pg-chetak' };
function route() {
  const hash = location.hash.slice(1), pid = PAGES[hash];
  for (const s of ['#mainSite', '#mainFooter', '#mainWrap', '.tabbar']) $(s).style.display = pid ? 'none' : '';
  document.querySelectorAll('.ppage').forEach(p => p.classList.toggle('on', p.id === pid));
  if (pid) { scrollTo(0, 0); fillAll(document.getElementById(pid)); }
  else {
    const el = hash && document.getElementById(hash);
    if (el && hash !== 'top') requestAnimationFrame(() => el.scrollIntoView());
    if (studio) studio.touch();
  }
}
addEventListener('hashchange', route);

/* ---------- start ---------- */
buildPage(); renderMarket(); renderBag();
$('#adminLink').hidden = !LIVE;
fill(document.querySelector('[data-shot="hero"]'), true); fillAll();
$('#vPhoto').hidden = !TRYON;
setView('mix');
renderStudio();
route();
window.__maka = { ready: () => !queue.length && !pumping, stage: () => studio && { n: studio.n, samples: studio.samples, scale: studio.scale } };
