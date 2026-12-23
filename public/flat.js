// Flat cut-out pictures of every piece, used by the mix-and-match view and the shop cards.
// Each picture in /flat was rendered once in a studio setup (tools/flat). It holds the light, the shine, which parts take the
// colour, and the outline. The browser adds the colour, pattern and print, so one picture serves every colourway.
const INFO = fetch('/flat/flat.json').then(r => r.json());
export let META = {};
export const flatReady = INFO.then(j => { META = j; }).catch(() => { META = {}; });
const raw = new Map(), made = new Map();
let imageFor = () => null;
export const setFlatImages = fn => { imageFor = fn; };

// which picture a piece uses
export function flatKey(slot, r) {
  if (!r) return null;
  const f = r.fabric || '', v = r.variant || '', st = r.style, own = (r.p && r.p.asset) || v;
  if (own && META['3d-' + own]) return '3d-' + own;   // a ready picture of this exact piece, taken in the 3D studio (tools/v2/stage/flatshots.py)
  if (slot === 'hat') return ['cap', 'fitted', 'bucket'].includes(st) ? st : 'cap';
  if (slot === 'shoes') return st === 'slide' && META.slide ? 'slide' : 'sneaker';
  if (slot === 'top') {
    if (st === 'biker') return 'biker';
    if (st === 'lstee') return 'lstee';
    if (st === 'knit' || (st === 'hoodie' && f === 'knit')) return 'knit';
    if (st === 'hoodie') return 'hoodie';
    if (st === 'coach' || st === 'longsleeve') return f === 'denim' ? 'denim' : f === 'cord' ? 'cord' : 'jacket';
    const fit = r.p && (r.p.fit || (r.p.shape && r.p.shape.fit));
    return v === 'tee-classic' || fit === 'slim' || fit === 'regular' ? 'tee-classic' : 'tee';
  }
  if (st === 'shorts') return 'shorts';
  if (f === 'denim' || st === 'jeans') return 'jeans';
  if (st === 'cargo') return 'cargo';
  if (st === 'wide') return r.p ? 'cargo' : 'wide';
  return st === 'relaxed' ? 'relaxed' : 'straight';
}

function load(key) {
  if (!raw.has(key)) raw.set(key, new Promise((res, rej) => {
    const im = new Image();
    im.onload = () => {
      const w = im.naturalWidth / 2, h = im.naturalHeight / 2, cv = document.createElement('canvas'); cv.width = w * 2; cv.height = h * 2;
      const c = cv.getContext('2d', { willReadFrequently: true }); c.drawImage(im, 0, 0);
      const get = (x, y) => { const d = c.getImageData(x, y, w, h).data, o = new Uint8Array(w * h); for (let i = 0; i < o.length; i++) o[i] = d[i * 4]; return o; };
      res({ w, h, light: get(0, 0), shine: get(w, 0), mask: get(0, h), edge: get(w, h) });
    };
    im.onerror = () => { raw.delete(key); rej(new Error('Missing picture: ' + key)); };
    im.src = '/flat/' + key + '.webp';
  }));
  return raw.get(key);
}
const LIN = new Float32Array(256).map((_, i) => Math.pow(i / 255, 2.2));
const OUT = new Uint8ClampedArray(2049).map((_, i) => Math.round(255 * Math.pow(i / 2048, 1 / 2.2)));

/* ---------- prints ---------- */
function shoot(c, x, y, s) {   // one bamboo shoot, s wide
  c.lineWidth = s * 0.055; c.beginPath(); c.moveTo(x - s * .42, y); c.lineTo(x, y - s * .78); c.lineTo(x + s * .42, y); c.closePath(); c.stroke();
  c.beginPath(); c.moveTo(x - s * .19, y); c.lineTo(x, y - s * .42); c.lineTo(x + s * .19, y); c.closePath(); c.fill();
}
function lighter(hex, k) { const n = parseInt(hex.slice(1), 16); return `rgb(${[16, 8, 0].map(s => { const v = (n >> s) & 255; return Math.round(v + (255 - v) * k); }).join(',')})`; }
function paint(c, key, m, slot, r) {   // c is in metres: x across from the middle, y down from the top of the picture
  const p = r.p, hex = r.hex || r.color, X = -m.x;
  const pat = p && r.color && r.color.pattern ? imageFor(r.color.pattern) : null;
  if (pat) { const s = (p.patternCm || 20) / 100, h = s * pat.naturalHeight / pat.naturalWidth; for (let y = 0; y < m.h / m.pxm; y += h) for (let x = X - Math.ceil(X / s) * s; x < m.w / m.pxm; x += s) c.drawImage(pat, x, y, s, h); }
  if (!p) return;
  if (p.decal === 'rebung' && m.hem) {
    c.strokeStyle = c.fillStyle = '#c8a24a'; const s = 0.0265, up = 0.034, y = x => { const q = m.hem; let i = 0; while (i < q.length - 2 && q[i + 1][0] < x) i++; const t = (x - q[i][0]) / (q[i + 1][0] - q[i][0]); return m.y - (q[i][1] + (q[i + 1][1] - q[i][1]) * t); };
    c.lineWidth = 0.0013; c.beginPath(); for (let x = -.19; x <= .19; x += .01) c.lineTo(X + x, y(x) - up + .003); c.stroke();
    for (let x = -s * 7; x <= s * 7.01; x += s) shoot(c, X + x, y(x) - up, s);
  }
  if (p.decal === 'malam') {
    c.fillStyle = lighter(hex, .11); const s = .05;
    for (let j = 0, y = 0; y < m.h / m.pxm; y += s, j++) for (let i = 0, x = -s; x < m.w / m.pxm + s; x += s, i++) {
      const ox = x + (j % 2) * s / 2, oy = y + s / 2;
      if ((i + j) % 2) { c.beginPath(); c.ellipse(ox, oy, .0062, .008, 0, 0, 7); c.fill(); c.fillRect(ox - .0008, oy - .013, .0016, .005); c.fillRect(ox - .003, oy + .0085, .006, .0015); }
      else { c.beginPath(); for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4, q = k % 2 ? .0024 : .0062; c.lineTo(ox + Math.cos(a) * q, oy + Math.sin(a) * q); } c.fill(); }
    }
  }
  if (p.decal === 'tumpal') { /* the songket stitching sits under the brim, so it doesn't show from the front */ }
  if (p.decal === 'pocket' || (p.details && p.details.pocket && slot === 'top')) {
    const w = .105, h = .12, x = X + .045, y = .235; const out = i => { c.beginPath(); c.moveTo(x + i, y + i); c.lineTo(x + w - i, y + i); c.lineTo(x + w - i, y + h * .86 - i); c.lineTo(x + w / 2, y + h - i); c.lineTo(x + i, y + h * .86 - i); c.closePath(); };
    c.strokeStyle = 'rgba(0,0,0,.42)'; c.lineWidth = .0024; out(0); c.stroke(); c.fillStyle = 'rgba(255,255,255,.035)'; c.fill();
    c.strokeStyle = 'rgba(255,255,255,.22)'; c.lineWidth = .0009; c.setLineDash([.0035, .0018]); out(.004); c.stroke(); c.beginPath(); c.moveTo(x + .003, y + .018); c.lineTo(x + w - .003, y + .018); c.stroke(); c.setLineDash([]);
  }
  for (const g of (p.graphics || [])) {   // uploaded artwork on the front, sized in cm
    if ((g.place || 'front') !== 'front') continue;
    const im = imageFor(g.img); if (!im) continue;
    const w = Math.max(.02, (+g.widthCm || 24) / 100), h = w * im.naturalHeight / im.naturalWidth, top = slot === 'top' ? .055 : .02;
    const y = top + (g.y != null && g.y !== '' ? +g.y / 100 : slot === 'top' ? ({ chest: .16, center: .3, low: .46 }[g.pos || 'chest'] || .16) : .12);
    c.save(); c.translate(X + (+g.x || 0) / 100, y); c.rotate((+g.rot || 0) * Math.PI / 180); c.drawImage(im, -w / 2, -h / 2, w, h); c.restore();
  }
}

/* ---------- colour ---------- */
// returns { url, w, h, x, y } with sizes in metres, or null when there is no picture for this piece
export async function flatPiece(slot, r) {
  await flatReady;
  const key = flatKey(slot, r), m = META[key]; if (!m) return null;
  if (m.full) return { url: '/flat/' + m.full, w: m.w / m.pxm, h: m.h / m.pxm, x: m.x, y: m.y, key };
  const hex = r.hex || (typeof r.color === 'string' ? r.color : r.color.hex), id = key + '|' + (r.p ? r.sig : hex);
  if (!made.has(id)) made.set(id, (async () => {
    const { w, h, light, shine, mask, edge } = await load(key);
    const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const c = cv.getContext('2d', { willReadFrequently: true });
    c.fillStyle = hex; c.fillRect(0, 0, w, h); c.save(); c.scale(m.pxm, m.pxm); paint(c, key, m, slot, { ...r, hex }); c.restore();
    const im = c.getImageData(0, 0, w, h), d = im.data;
    for (let i = 0, j = 0; i < edge.length; i++, j += 4) {
      const a = edge[i]; if (!a) { d[j + 3] = 0; continue; }
      const L = LIN[light[i]] * 1.5 * .93, S = LIN[shine[i]] * .7, k = mask[i] / 255, n = 1 - k;
      d[j] = OUT[Math.min(2048, ((LIN[d[j]] * k + n) * L + S) * 2048 | 0)]; d[j + 1] = OUT[Math.min(2048, ((LIN[d[j + 1]] * k + n) * L + S) * 2048 | 0)]; d[j + 2] = OUT[Math.min(2048, ((LIN[d[j + 2]] * k + n) * L + S) * 2048 | 0)]; d[j + 3] = a;
    }
    c.putImageData(im, 0, 0);
    const blob = await new Promise(res => cv.toBlob(res, 'image/png'));
    return { url: URL.createObjectURL(blob), w: w / m.pxm, h: h / m.pxm, x: m.x, y: m.y, key };
  })().catch(e => { made.delete(id); throw e; }));
  return made.get(id);
}
