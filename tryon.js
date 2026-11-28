// AI photo try-on: dresses a real photo of a person in a real product photo, using FASHN (fashn.ai).
// Turned on by setting FASHN_API_KEY. Each new picture costs one FASHN credit; repeats come from the database for free.
import crypto from 'node:crypto';
import { row, run } from './db.js';

const API = 'https://api.fashn.ai/v1';
const KEY = () => process.env.FASHN_API_KEY;
const MOCK = () => process.env.TRYON_MOCK === '1';            // local testing without spending credits
export const tryonEnabled = () => !!KEY() || MOCK();
const PER_IP_HOUR = +process.env.TRYON_PER_HOUR || 10;          // new pictures per visitor per hour
const PER_DAY = +process.env.TRYON_DAILY_LIMIT || 150;          // new pictures per day for the whole shop (cost cap)

export class TryOnError extends Error { constructor(msg, code = 400) { super(msg); this.code = code; } }
const sleep = ms => new Promise(r => setTimeout(r, ms));
const dataUri = im => `data:${im.mime};base64,${Buffer.from(im.bytes).toString('base64')}`;
const FRIENDLY = {
  PoseError: "We couldn't find a full body in that photo. Use a photo where the person stands facing the camera, head to knees or feet.",
  ImageLoadError: "That photo couldn't be opened. Try a JPG or PNG.",
  ContentModerationError: "That photo can't be used. Try a different one.",
  InputValidationError: "That photo couldn't be used. Try a clearer, larger photo."
};

async function fashn(modelImage, garmentImage, category) {
  if (MOCK()) { await sleep(600); return modelImage; }
  const auth = { Authorization: 'Bearer ' + KEY() };
  const r = await fetch(API + '/run', {
    method: 'POST', headers: { 'Content-Type': 'application/json', ...auth },
    body: JSON.stringify({ model_name: 'tryon-v1.6', inputs: { model_image: modelImage, garment_image: garmentImage, category, garment_photo_type: 'auto', mode: 'balanced', output_format: 'jpeg', return_base64: true } })
  });
  const j = await r.json().catch(() => ({}));
  if (!r.ok || !j.id) {
    console.error('FASHN run failed', r.status, j);
    throw new TryOnError(r.status === 401 ? 'Photo try-on is not set up correctly. (Check FASHN_API_KEY.)' : r.status === 402 ? 'Photo try-on is out of credits for now. Try the 3D view.' : 'The try-on service is busy. Try again in a minute.', 503);
  }
  const t0 = Date.now();
  while (Date.now() - t0 < 150000) {
    await sleep(2000);
    const s = await (await fetch(API + '/status/' + j.id, { headers: auth })).json().catch(() => ({}));
    if (s.status === 'completed' && s.output && s.output[0]) return s.output[0];
    if (s.status === 'failed') { const n = s.error && (s.error.name || s.error); console.error('FASHN failed', s.error); throw new TryOnError(FRIENDLY[n] || 'The try-on didn\'t work for this photo. Try another photo or piece.'); }
  }
  throw new TryOnError('The try-on took too long. Try again.', 504);
}
async function fetchAsDataUri(out) {
  if (out.startsWith('data:')) return out;
  const r = await fetch(out); const b = Buffer.from(await r.arrayBuffer());
  return `data:${r.headers.get('content-type') || 'image/jpeg'};base64,${b.toString('base64')}`;
}
function parseUri(uri) {
  const m = /^data:(image\/(?:png|jpeg|webp));base64,(.+)$/.exec(uri || '');
  if (!m) throw new TryOnError('Upload a JPG, PNG or WebP photo.');
  return { mime: m[1], bytes: Buffer.from(m[2], 'base64') };
}

async function checkLimits(ip) {
  const hour = Number((await row('SELECT COUNT(*) AS n FROM tryon_log WHERE ip = ? AND cached = 0 AND ts > ?', ip, Date.now() - 3600e3)).n);
  if (hour >= PER_IP_HOUR) throw new TryOnError(`You've made ${PER_IP_HOUR} try-on pictures this hour. Try again later, or use the 3D view.`, 429);
  const day = Number((await row('SELECT COUNT(*) AS n FROM tryon_log WHERE cached = 0 AND ts > ?', Date.now() - 864e5)).n);
  if (day >= PER_DAY) throw new TryOnError('Photo try-on has reached today\'s limit. Try again tomorrow, or use the 3D view.', 429);
}

/* model: { modelId } for a MAKA model photo, or { photo: dataUri } for the shopper's own photo (never stored).
   items: [{ product, garmentImageId, category }] in the order to apply (tops before bottoms). */
export async function makeTryOn({ model, items, ip }) {
  let current, cacheBase = null;
  if (model.modelId) {
    const m = await row('SELECT data FROM models WHERE id = ?', model.modelId);
    if (!m) throw new TryOnError('That model photo is gone. Pick another.');
    const imgId = JSON.parse(m.data).img;
    const im = await row('SELECT mime, bytes FROM images WHERE id = ?', imgId);
    if (!im) throw new TryOnError('That model photo is missing. Pick another.');
    current = dataUri(im); cacheBase = imgId;
  } else {
    const p = parseUri(model.photo);
    if (p.bytes.length > 6 * 1024 * 1024) throw new TryOnError('Photos must be under 6 MB.');
    current = model.photo;
  }
  let newPictures = 0;
  for (const it of items) {
    const g = await row('SELECT mime, bytes FROM images WHERE id = ?', it.garmentImageId);
    if (!g) throw new TryOnError(`${it.product.name} has no try-on photo yet.`);
    const key = cacheBase && crypto.createHash('sha256').update(`v1|${cacheBase}|${it.garmentImageId}|${it.category}`).digest('hex').slice(0, 24);
    if (key) {
      const hit = await row('SELECT mime, bytes FROM images WHERE id = ?', key);
      if (hit) { current = dataUri(hit); cacheBase = key; await run('INSERT INTO tryon_log (ts, ip, cached) VALUES (?, ?, 1)', Date.now(), ip); continue; }
    }
    await checkLimits(ip);
    const out = await fetchAsDataUri(await fashn(current, dataUri(g), it.category));
    await run('INSERT INTO tryon_log (ts, ip, cached) VALUES (?, ?, 0)', Date.now(), ip);
    newPictures++;
    current = out;
    if (key) { const p = parseUri(out); await run('INSERT OR IGNORE INTO images (id, mime, bytes) VALUES (?, ?, ?)', key, p.mime, p.bytes); cacheBase = key; }
  }
  // MAKA model photos: return a cached image link. Shopper's own photo: send the picture back without saving it.
  return { image: cacheBase && model.modelId ? '/img/' + cacheBase : current, newPictures };
}
