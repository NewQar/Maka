// MAKA server: serves the shop, the admin page, the catalogue API and images from the database.
import express from 'express';
import crypto from 'node:crypto';
import path from 'node:path';
import { seed, checkPassword, createUser, hashPassword, rows, row, run } from './db.js';
import { tryonEnabled, tryonChain, makeTryOn, TryOnError } from './tryon.js';

const PORT = process.env.PORT || 3000;
const SESSION_DAYS = 14;
const app = express();
app.set('trust proxy', 1);
app.disable('x-powered-by');
app.use(express.json({ limit: '25mb' }));
app.use((req, res, next) => {
  res.set({ 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'strict-origin-when-cross-origin', 'X-Frame-Options': 'SAMEORIGIN' });
  next();
});

/* ---------- helpers ---------- */
const sha = s => crypto.createHash('sha256').update(s).digest('hex');
const now = () => Date.now();
const parse = r => ({ id: r.id, ...JSON.parse(r.data) });
const bad = (res, msg, code = 400) => res.status(code).json({ error: msg });
const A = fn => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(err => { console.error(err); if (!res.headersSent) bad(res, 'Something went wrong on the server. Try again.', 500); });
function cookies(req) {
  const out = {};
  for (const part of (req.headers.cookie || '').split(';')) {
    const i = part.indexOf('='); if (i <= 0) continue;
    // a broken cookie (bad % code) must not take the whole site down: skip it
    try { out[part.slice(0, i).trim()] = decodeURIComponent(part.slice(i + 1).trim()); } catch { }
  }
  return out;
}
function slug(s) { return String(s).toLowerCase().normalize('NFKD').replace(/[^\w\s-]/g, '').trim().replace(/[\s_]+/g, '-').slice(0, 40) || 'piece'; }

/* ---------- sessions ---------- */
app.use(A(async (req, res, next) => {
  const tok = cookies(req).maka_session;
  if (tok) {
    const s = await row('SELECT u.id, u.email, u.name, u.role FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token = ? AND s.expires > ?', sha(tok), now());
    if (s) req.user = { id: Number(s.id), email: s.email, name: s.name, role: s.role };
  }
  next();
}));
// need() = MAKA staff (admin or editor). Shopper accounts (role 'customer') never get into the admin.
const need = role => (req, res, next) => {
  if (!req.user) return bad(res, 'Please sign in.', 401);
  if (!['admin', 'editor'].includes(req.user.role)) return bad(res, 'Only MAKA staff can do that.', 403);
  if (role === 'admin' && req.user.role !== 'admin') return bad(res, 'Only admins can do that.', 403);
  next();
};
// Changes must come from our own pages: this header can't be sent cross-site without a CORS preflight we never allow.
app.use('/api', (req, res, next) => {
  if (req.method !== 'GET' && req.get('X-Maka') !== '1') return bad(res, 'Missing request header.', 403);
  next();
});

const attempts = new Map();
app.post('/api/login', A(async (req, res) => {
  const key = req.ip, a = attempts.get(key) || { n: 0, t: now() };
  if (now() - a.t > 15 * 60e3) { a.n = 0; a.t = now(); }
  if (a.n >= 10) return bad(res, 'Too many tries. Wait 15 minutes and try again.', 429);
  const { email, password } = req.body || {};
  const u = await row('SELECT * FROM users WHERE email = ?', String(email || '').trim());
  if (!u || !checkPassword(String(password || ''), u.pass)) { a.n++; attempts.set(key, a); return bad(res, 'That email and password don\'t match.', 401); }
  attempts.delete(key);
  await startSession(req, res, u.id);
  res.json({ user: { email: u.email, name: u.name, role: u.role } });
}));
async function startSession(req, res, uid) {
  const tok = crypto.randomBytes(32).toString('base64url');
  await run('INSERT INTO sessions (token, user_id, expires) VALUES (?, ?, ?)', sha(tok), uid, now() + SESSION_DAYS * 864e5);
  await run('DELETE FROM sessions WHERE expires < ?', now());
  res.cookie('maka_session', tok, { httpOnly: true, sameSite: 'lax', secure: req.secure, maxAge: SESSION_DAYS * 864e5, path: '/' });
}
// shopper accounts: only used for photo try-on previews (and later, orders)
const signups = new Map();
app.post('/api/signup', A(async (req, res) => {
  const a = signups.get(req.ip) || { n: 0, t: now() };
  if (now() - a.t > 3600e3) { a.n = 0; a.t = now(); }
  if (a.n >= 5) return bad(res, 'Too many new accounts from here. Try again in an hour.', 429);
  const { name, email, password } = req.body || {};
  const em = String(email || '').trim();
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(em) || em.length > 120) return bad(res, 'Enter a valid email address.');
  if (String(password || '').length < 8) return bad(res, 'Passwords need at least 8 characters.');
  if (await row('SELECT id FROM users WHERE email = ?', em)) return bad(res, 'There\'s already an account with that email. Sign in instead.', 409);
  const r = await run("INSERT INTO users (email, name, pass, role) VALUES (?, ?, ?, 'customer')", em, String(name || '').trim().slice(0, 60), hashPassword(String(password)));
  a.n++; signups.set(req.ip, a);
  await startSession(req, res, Number(r.lastInsertRowid));
  res.json({ user: { email: em, name: String(name || '').trim(), role: 'customer' } });
}));
app.post('/api/logout', A(async (req, res) => {
  const tok = cookies(req).maka_session; if (tok) await run('DELETE FROM sessions WHERE token = ?', sha(tok));
  res.clearCookie('maka_session', { path: '/' }); res.json({ ok: true });
}));
app.get('/api/me', (req, res) => res.json({ user: req.user || null }));
app.post('/api/me/password', need(), A(async (req, res) => {
  const { current, next: pw } = req.body || {};
  const u = await row('SELECT * FROM users WHERE id = ?', req.user.id);
  if (!checkPassword(String(current || ''), u.pass)) return bad(res, 'Your current password is wrong.');
  if (!pw || pw.length < 10) return bad(res, 'New passwords need at least 10 characters.');
  await run('UPDATE users SET pass = ? WHERE id = ?', hashPassword(pw), u.id);
  res.json({ ok: true });
}));

/* ---------- public catalogue ---------- */
app.get('/api/catalog', A(async (req, res) => {
  res.set('Cache-Control', 'no-cache');
  res.json({
    brands: (await rows('SELECT * FROM brands ORDER BY sort, id')).map(parse),
    products: (await rows('SELECT * FROM products ORDER BY sort, updated_at DESC')).map(parse),
    tryon: tryonEnabled(),
    models: (await rows('SELECT * FROM models ORDER BY sort, created_at')).map(parse)
  });
}));

/* ---------- AI photo try-on ---------- */
// Previews: no account = 1 ever (per browser), account = 3 every 5 hours, day pass = unlimited for 24 hours
// (quietly capped so one person can't run up the AI bill). Pictures MAKA already saved don't count.
const Q = { guest: +process.env.TRYON_GUEST || 1, user: +process.env.TRYON_USER || 3, windowH: +process.env.TRYON_WINDOW_H || 5, passCap: +process.env.TRYON_PASS_CAP || 40, passSen: 200, passH: 24 };
const PASS_DEMO = () => process.env.PASS_DEMO === '1';
function guestId(req, res) {
  let g = cookies(req).maka_gid;
  if (!/^[\w-]{16,40}$/.test(g || '')) { g = crypto.randomBytes(16).toString('base64url'); res.cookie('maka_gid', g, { httpOnly: true, sameSite: 'lax', secure: req.secure, maxAge: 400 * 864e5, path: '/' }); }
  return g;
}
async function quota(req, res) {
  const t = now();
  if (req.user) {
    const pass = await row('SELECT until FROM passes WHERE user_id = ? AND until > ? ORDER BY until DESC LIMIT 1', req.user.id, t);
    if (pass) {
      const used = Number((await row('SELECT COUNT(*) AS n FROM tryon_log WHERE user_id = ? AND cached = 0 AND ts > ?', req.user.id, Number(pass.until) - Q.passH * 3600e3)).n);
      return { kind: 'pass', signedIn: true, left: Math.max(0, Q.passCap - used), total: null, passUntil: Number(pass.until) };
    }
    const since = t - Q.windowH * 3600e3;
    const used = await rows('SELECT ts FROM tryon_log WHERE user_id = ? AND cached = 0 AND ts > ? ORDER BY ts', req.user.id, since);
    return { kind: 'account', signedIn: true, left: Math.max(0, Q.user - used.length), total: Q.user, windowH: Q.windowH, resetsAt: used.length ? Number(used[0].ts) + Q.windowH * 3600e3 : null };
  }
  const gid = guestId(req, res);
  const byGid = Number((await row('SELECT COUNT(*) AS n FROM tryon_log WHERE gid = ? AND cached = 0', gid)).n);
  const byIp = Number((await row('SELECT COUNT(*) AS n FROM tryon_log WHERE ip = ? AND user_id IS NULL AND cached = 0 AND ts > ?', req.ip, t - 864e5)).n);
  return { kind: 'guest', signedIn: false, left: byGid >= Q.guest || byIp >= Q.guest * 5 ? 0 : Q.guest - byGid, total: Q.guest, gid };
}
app.get('/api/tryon/quota', A(async (req, res) => {
  const q = await quota(req, res); delete q.gid;
  res.json({ ...q, passPrice: 'RM' + (Q.passSen / 100).toFixed(2), passHours: Q.passH, payments: PASS_DEMO() ? 'demo' : 'preview', user: req.user ? { name: req.user.name, email: req.user.email } : null });
}));
// Day pass checkout. Real payments aren't connected yet: this only shows the checkout. With PASS_DEMO=1 (testing),
// "paying" gives the pass without charging anything.
app.post('/api/pass/checkout', A(async (req, res) => {
  if (!req.user) return bad(res, 'Sign in first, so the pass is saved to your account.', 401);
  if (!PASS_DEMO()) return bad(res, 'Payments are coming soon. The day pass isn\'t on sale yet.', 501);
  const t = now();
  await run('INSERT INTO passes (user_id, until, amount_sen, ref, created_at) VALUES (?, ?, 0, ?, ?)', req.user.id, t + Q.passH * 3600e3, 'demo-' + crypto.randomBytes(5).toString('hex'), t);
  res.json({ ok: true, demo: true });
}));
app.post('/api/tryon', A(async (req, res) => {
  if (!tryonEnabled()) return bad(res, 'Photo try-on is not switched on yet.', 503);
  const b = req.body || {}, sent = b.garments && typeof b.garments === 'object' ? b.garments : {};
  const ids = (Array.isArray(b.items) ? b.items : []).map(String).slice(0, 2);
  const items = [];
  for (const pid of ids) {
    const r = await row('SELECT * FROM products WHERE id = ?', pid); if (!r) continue;
    const p = parse(r);
    const category = { Shirts: 'tops', Jackets: 'tops', Pants: 'bottoms' }[p.cat];
    if (!category || items.some(i => i.category === category)) continue;   // hats stay in 3D; one top + one bottoms
    // the garment picture: the product photo uploaded in the admin, or else a picture of the 3D piece made in the browser
    let garment = null;
    const photoId = (p.photos || [])[p.tryonPhoto || 0];
    if (photoId) { const im = await row('SELECT mime, bytes FROM images WHERE id = ?', photoId); if (im) garment = `data:${im.mime};base64,${Buffer.from(im.bytes).toString('base64')}`; }
    if (!garment) { const g = String(sent[pid] || ''); if (/^data:image\/(png|jpeg|webp);base64,/.test(g) && g.length < 4e6) garment = g; }
    if (!garment) return bad(res, `${p.name} has no picture to try on yet.`);
    items.push({ product: p, category, garment });
  }
  if (!items.length) return bad(res, 'Pick a top or bottoms from the shop to try on.');
  items.sort((a, b) => (a.category === 'tops' ? 0 : 1) - (b.category === 'tops' ? 0 : 1));
  const model = b.modelId ? { modelId: String(b.modelId) } : b.photo ? { photo: String(b.photo) } : null;
  if (!model) return bad(res, 'Pick a model or upload your photo.');
  const q = await quota(req, res);
  if (q.left <= 0) return res.status(402).json({ error: q.kind === 'guest' ? 'You\'ve used your free preview. Make a free account for 3 more every 5 hours.' : q.kind === 'pass' ? 'You\'ve hit today\'s fair-use limit on your day pass. Try again tomorrow.' : `You've used your ${Q.user} previews. More in a few hours, or get a day pass.`, quota: q.kind });
  try {
    const out = await makeTryOn({ model, items });
    if (!out.cached) await run('INSERT INTO tryon_log (ts, ip, cached, user_id, gid, via) VALUES (?, ?, 0, ?, ?, ?)', now(), req.ip, req.user ? req.user.id : null, req.user ? null : q.gid, out.by);
    res.json({ image: out.image, cached: out.cached });
  } catch (e) { if (e instanceof TryOnError) return bad(res, e.message, e.code); throw e; }
}));
app.get('/api/admin/tryon', need('admin'), A(async (req, res) => res.json({
  chain: tryonChain(),
  today: await rows('SELECT via, COUNT(*) AS n FROM tryon_log WHERE cached = 0 AND ts > ? GROUP BY via', now() - 864e5)
})));
app.get('/img/:id', A(async (req, res) => {
  const im = await row('SELECT mime, bytes FROM images WHERE id = ?', req.params.id);
  if (!im) return res.status(404).end();
  res.set({ 'Content-Type': im.mime, 'Cache-Control': 'public, max-age=31536000, immutable' });
  res.end(Buffer.from(im.bytes));
}));

/* ---------- validation ---------- */
const CATS = ['Shirts', 'Jackets', 'Pants', 'Hats'];
const STYLES = { Shirts: ['tee', 'lstee', 'longsleeve', 'hoodie'], Jackets: ['coach', 'hoodie', 'longsleeve', 'biker'], Pants: ['straight', 'wide', 'relaxed', 'jeans', 'cargo', 'shorts'], Hats: ['cap', 'fitted', 'bucket'] };
const FABRICS = ['jersey', 'linen', 'fleece', 'nylon', 'cord', 'denim', 'twill', 'canvas', 'leather'];
const FITS = ['slim', 'regular', 'relaxed', 'oversized'];
const PLACES = ['front', 'back', 'left-sleeve', 'right-sleeve', 'left-side', 'right-side', 'left-leg', 'right-leg', 'left', 'right'];
const SHAPE = { sleeveLen: [0.5, 1.8], sleeveW: [0.75, 1.5], legW: [0.8, 1.5], hemW: [0.7, 1.6], crownH: [0.8, 1.25], brimL: [0.6, 1.5], brimCurve: [0, 2.2] };
const BUTTONS = ['none', 'placket', 'henley', 'polo'];
const POS = ['chest', 'center', 'low'];
const HEX = /^#[0-9a-f]{6}$/i, IMG = /^[a-f0-9]{24}$/;
const str = (v, max = 200) => String(v ?? '').trim().slice(0, max);
const num = (v, lo, hi) => { const n = Number(v); return Number.isFinite(n) && n >= lo && n <= hi ? Math.round(n * 100) / 100 : null; };
async function cleanProduct(b) {
  const p = {};
  p.name = str(b.name, 120); if (!p.name) throw new Error('Give the piece a name.');
  p.brand = str(b.brand, 40); if (!(await row('SELECT id FROM brands WHERE id = ?', p.brand))) throw new Error('Pick a label.');
  p.cat = CATS.includes(b.cat) ? b.cat : null; if (!p.cat) throw new Error('Pick a category.');
  p.style = STYLES[p.cat].includes(b.style) ? b.style : STYLES[p.cat][0];
  if (/^[a-z0-9]+(-[a-z0-9]+)*$/.test(b.asset || '') && b.asset.length <= 40) p.asset = b.asset;   // its own 3D file in models/v2, e.g. 'jeans-tecoma'
  p.fabric = FABRICS.includes(b.fabric) ? b.fabric : 'jersey';
  p.fit = FITS.includes(b.fit) ? b.fit : 'relaxed';
  const chest = num(b.chestCm, 35, 80), len = num(b.lengthCm, 50, 95);
  if (chest) p.chestCm = chest; if (len) p.lengthCm = len;
  p.price = num(b.price, 0, 100000); if (p.price == null) throw new Error('Enter a price.');
  const was = num(b.was, 0, 100000); if (was && was > p.price) p.was = was;
  if (b.best) p.best = 1;
  p.desc = str(b.desc, 1200);
  const link = str(b.url, 300); if (link) { if (!/^https?:\/\/\S+$/.test(link)) throw new Error('Shop links must start with http:// or https://'); p.url = link; }   // the piece's page on the label's own shop
  p.colors = (Array.isArray(b.colors) ? b.colors : []).slice(0, 12).map(c => ({ name: str(c.name, 40) || 'Colour', hex: HEX.test(c.hex) ? c.hex.toLowerCase() : '#1b1b1d', soldOut: !!c.soldOut, ...(IMG.test(c.pattern || '') ? { pattern: c.pattern } : {}) }));
  const pcm = num(b.patternCm, 2, 80); if (pcm && p.colors.some(c => c.pattern)) p.patternCm = pcm;
  if (!p.colors.length) throw new Error('Add at least one colour.');
  p.photos = (Array.isArray(b.photos) ? b.photos : []).filter(id => IMG.test(id)).slice(0, 12);
  p.graphics = (Array.isArray(b.graphics) ? b.graphics : []).filter(g => IMG.test(g.img)).slice(0, 8)
    .map(g => { const o = { img: g.img, place: PLACES.includes(g.place) ? g.place : 'front', pos: POS.includes(g.pos) ? g.pos : 'chest', widthCm: num(g.widthCm, 2, 60) || 24 };
      for (const [k, lo, hi] of [['x', -40, 40], ['y', -5, 100], ['rot', -180, 180]]) { const v = num(g[k], lo, hi); if (v != null) o[k] = v; }
      return o; });
  // shape sliders (1 = standard), details, pattern placement
  const shape = {}; for (const [k, [lo, hi]] of Object.entries(SHAPE)) { const v = num(b.shape && b.shape[k], lo, hi); if (v != null && v !== 1) shape[k] = v; }
  if (Object.keys(shape).length) p.shape = shape;
  const d = b.details || {}, det = {};
  if (BUTTONS.includes(d.buttons) && d.buttons !== 'none') det.buttons = d.buttons;
  const bc = num(d.buttonCount, 1, 10); if (bc) det.buttonCount = Math.round(bc);
  if (HEX.test(d.buttonColor || '')) det.buttonColor = d.buttonColor.toLowerCase();
  if (d.pocket) det.pocket = 1; if (d.cuff) det.cuff = 1;
  if (Object.keys(det).length) p.details = det;
  for (const [k, lo, hi] of [['patternX', -100, 100], ['patternY', -100, 100], ['patternRot', -180, 180]]) { const v = num(b[k], lo, hi); if (v && p.colors.some(c => c.pattern)) p[k] = v; }
  const tp = num(b.tryonPhoto, 0, 11); if (tp && tp < p.photos.length) p.tryonPhoto = tp;
  if (b.decal && ['rebung', 'malam', 'tumpal', 'pocket'].includes(b.decal)) p.decal = b.decal;
  if (b.lining && HEX.test(b.lining)) p.lining = b.lining;
  return p;
}
const CITIES = ['kl', 'penang', 'ipoh', 'melaka', 'jb', 'kb', 'kt', 'kuantan', 'alorsetar', 'seremban', 'kuching', 'kk', 'miri'];
// Kota Map: "know a label from this city?" suggestions, read in the admin
const noms = new Map();
app.post('/api/nominate', A(async (req, res) => {
  const a = noms.get(req.ip) || { n: 0, t: now() }; if (now() - a.t > 3600e3) { a.n = 0; a.t = now(); }
  if (a.n >= 5) return bad(res, 'Thanks! That\'s enough suggestions from you for now.', 429);
  const b = req.body || {}, label = str(b.label, 80), link = str(b.link, 200), city = str(b.city, 20), note = str(b.note, 300);
  if (!label) return bad(res, 'Tell us the label\'s name.');
  if (!CITIES.includes(city)) return bad(res, 'Pick a city.');
  await run('INSERT INTO nominations (city, label, link, note, ip, created_at) VALUES (?, ?, ?, ?, ?, ?)', city, label, link, note, req.ip, now());
  a.n++; noms.set(req.ip, a); res.json({ ok: true });
}));
app.get('/api/admin/nominations', need(), A(async (req, res) => res.json({ items: await rows('SELECT id, city, label, link, note, created_at FROM nominations ORDER BY id DESC LIMIT 200') })));
app.delete('/api/admin/nominations/:id', need(), A(async (req, res) => { await run('DELETE FROM nominations WHERE id = ?', req.params.id); res.json({ ok: true }); }));
function cleanBrand(b) {
  const out = { name: str(b.name, 80), type: str(b.type, 80), note: str(b.note, 300) };
  if (!out.name) throw new Error('Give the label a name.');
  const url = str(b.url, 300); if (url) { if (!/^https?:\/\/\S+$/.test(url)) throw new Error('Shop links must start with http:// or https://'); out.url = url; }
  const city = str(b.city, 20); if (CITIES.includes(city)) out.city = city;
  return out;
}
const imagesIn = p => [...(p.photos || []), ...(p.graphics || []).map(g => g.img), ...(p.colors || []).map(c => c.pattern).filter(Boolean)];
async function dropUnusedImages(ids) {
  const all = (await rows('SELECT data FROM products')).map(r => imagesIn(JSON.parse(r.data))).flat();
  for (const id of ids) if (!all.includes(id)) await run('DELETE FROM images WHERE id = ?', id);
}

/* ---------- admin: images ---------- */
app.post('/api/admin/images', need(), A(async (req, res) => {
  const m = /^data:(image\/(?:png|jpeg|webp));base64,([A-Za-z0-9+/=]+)$/.exec(String(req.body?.data || ''));
  if (!m) return bad(res, 'Upload a PNG, JPG or WebP image.');
  const bytes = Buffer.from(m[2], 'base64');
  if (bytes.length > 8 * 1024 * 1024) return bad(res, 'Images must be under 8 MB.');
  const id = crypto.randomBytes(12).toString('hex');
  await run('INSERT INTO images (id, mime, bytes, width, height, created_by) VALUES (?, ?, ?, ?, ?, ?)', id, m[1], bytes, num(req.body.width, 1, 10000), num(req.body.height, 1, 10000), req.user.id);
  res.json({ id, url: '/img/' + id });
}));

/* ---------- admin: pieces ---------- */
app.get('/api/admin/products', need(), A(async (req, res) => res.json((await rows('SELECT p.*, u.email AS by FROM products p LEFT JOIN users u ON u.id = p.updated_by ORDER BY p.sort, p.updated_at DESC')).map(r => ({ ...parse(r), updated_at: r.updated_at, updated_by: r.by })))));
app.post('/api/admin/products', need(), A(async (req, res) => {
  try {
    const p = await cleanProduct(req.body || {});
    let id = slug(p.name); if (await row('SELECT id FROM products WHERE id = ?', id)) id += '-' + crypto.randomBytes(2).toString('hex');
    const sort = Number((await row('SELECT MIN(sort) AS s FROM products')).s ?? 0) - 1;
    await run('INSERT INTO products (id, data, sort, updated_at, updated_by) VALUES (?, ?, ?, CURRENT_TIMESTAMP, ?)', id, JSON.stringify(p), sort, req.user.id);
    res.json({ id, ...p });
  } catch (e) { bad(res, e.message); }
}));
app.put('/api/admin/products/:id', need(), A(async (req, res) => {
  const old = await row('SELECT data FROM products WHERE id = ?', req.params.id);
  if (!old) return bad(res, 'That piece no longer exists.', 404);
  try {
    const p = await cleanProduct(req.body || {});
    await run('UPDATE products SET data = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE id = ?', JSON.stringify(p), req.user.id, req.params.id);
    const gone = imagesIn(JSON.parse(old.data)).filter(i => !imagesIn(p).includes(i));
    await dropUnusedImages(gone);
    res.json({ id: req.params.id, ...p });
  } catch (e) { bad(res, e.message); }
}));
app.delete('/api/admin/products/:id', need(), A(async (req, res) => {
  const old = await row('SELECT data FROM products WHERE id = ?', req.params.id);
  if (!old) return res.json({ ok: true });
  await run('DELETE FROM products WHERE id = ?', req.params.id);
  await dropUnusedImages(imagesIn(JSON.parse(old.data)));
  res.json({ ok: true });
}));

/* ---------- admin: labels ---------- */
app.post('/api/admin/brands', need(), A(async (req, res) => {
  try {
    const b = cleanBrand(req.body || {});
    let id = slug(b.name); if (await row('SELECT id FROM brands WHERE id = ?', id)) id += '-' + crypto.randomBytes(2).toString('hex');
    await run('INSERT INTO brands (id, data, sort, updated_at) VALUES (?, ?, (SELECT COALESCE(MAX(sort), 0) + 1 FROM brands), CURRENT_TIMESTAMP)', id, JSON.stringify(b));
    res.json({ id, ...b });
  } catch (e) { bad(res, e.message); }
}));
app.put('/api/admin/brands/:id', need(), A(async (req, res) => {
  try {
    const b = cleanBrand(req.body || {});
    const r = await run('UPDATE brands SET data = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?', JSON.stringify(b), req.params.id);
    if (!r.rowsAffected) return bad(res, 'That label no longer exists.', 404);
    res.json({ id: req.params.id, ...b });
  } catch (e) { bad(res, e.message); }
}));
app.delete('/api/admin/brands/:id', need('admin'), A(async (req, res) => {
  const used = (await rows('SELECT data FROM products')).filter(r => JSON.parse(r.data).brand === req.params.id).length;
  if (used) return bad(res, `This label still has ${used} piece${used > 1 ? 's' : ''}. Move or delete them first.`);
  await run('DELETE FROM brands WHERE id = ?', req.params.id); res.json({ ok: true });
}));

/* ---------- admin: model photos for photo try-on ---------- */
app.post('/api/admin/models', need(), A(async (req, res) => {
  const img = String(req.body?.img || ''), name = str(req.body?.name, 60) || 'Model';
  if (!IMG.test(img) || !(await row('SELECT id FROM images WHERE id = ?', img))) return bad(res, 'Upload the photo first.');
  const id = crypto.randomBytes(6).toString('hex');
  await run('INSERT INTO models (id, data, sort) VALUES (?, ?, (SELECT COALESCE(MAX(sort), 0) + 1 FROM models))', id, JSON.stringify({ img, name }));
  res.json({ id, img, name });
}));
app.delete('/api/admin/models/:id', need(), A(async (req, res) => {
  const m = await row('SELECT data FROM models WHERE id = ?', req.params.id);
  if (m) { await run('DELETE FROM models WHERE id = ?', req.params.id); await run('DELETE FROM images WHERE id = ?', JSON.parse(m.data).img); }
  res.json({ ok: true });
}));

/* ---------- admin: people ---------- */
app.get('/api/admin/users', need('admin'), A(async (req, res) => res.json((await rows('SELECT id, email, name, role, created_at FROM users ORDER BY id')).map(u => ({ ...u, id: Number(u.id) })))));
app.post('/api/admin/users', need('admin'), A(async (req, res) => {
  try { const id = await createUser(req.body || {}); res.json({ id }); }
  catch (e) { bad(res, /UNIQUE/.test(e.message) ? 'Someone already uses that email.' : e.message); }
}));
app.delete('/api/admin/users/:id', need('admin'), A(async (req, res) => {
  if (+req.params.id === req.user.id) return bad(res, 'You can\'t remove your own account.');
  await run('DELETE FROM sessions WHERE user_id = ?', +req.params.id);
  await run('DELETE FROM users WHERE id = ?', +req.params.id); res.json({ ok: true });
}));

/* ---------- pages ---------- */
const pub = path.join(process.cwd(), 'public');
app.get(['/admin', '/admin/'], (req, res) => res.redirect(302, '/admin.html'));
// 3D files are asked for with a fingerprint (?v=...), so a browser may keep them for good
app.use('/models/v2', (req, res, next) => { if (req.query.v) { const set = res.setHeader.bind(res); res.setHeader = (k, v) => set(k, /^cache-control$/i.test(k) && res.statusCode < 400 ? 'public, max-age=31536000, immutable' : v); } next(); });
app.use(express.static(pub, { extensions: ['html'], maxAge: '1h' }));
app.use('/api', (req, res) => bad(res, 'Not found.', 404));
// anything else that isn't a page: a friendly "not found" page instead of Express's bare text
app.use((req, res) => res.status(404).sendFile(path.join(pub, '404.html'), err => { if (err && !res.headersSent) res.type('text').send('Page not found.'); }));

await seed();
// On Vercel the app runs as a function; everywhere else it listens on a port.
if (!process.env.VERCEL) app.listen(PORT, () => console.log(`MAKA is running on http://localhost:${PORT}  (admin: /admin)`));
export default app;
