// AI photo try-on: dresses a photo of a person (a MAKA model photo or the shopper's own) in MAKA pieces.
// Uses a chain of image AIs. The first one that works makes the picture; if one is out of free quota,
// busy or fails, the next one is tried. Set these on Vercel (Settings > Environment Variables):
//   GEMINI_API_KEY          Google AI Studio key (free tier first)
//   GEMINI_IMAGE_MODELS     optional, comma list, default: gemini-2.5-flash-image
//   OPENROUTER_API_KEY      OpenRouter key (paid per picture, used when Gemini is out)
//   OPENROUTER_IMAGE_MODELS optional, comma list in order of preference
//   FASHN_API_KEY           optional, FASHN try-on (paid)
//   TRYON_ORDER             optional, default: gemini,openrouter,fashn
//   TRYON_MOCK=1            local testing: returns the person photo without calling any AI
import crypto from 'node:crypto';
import { row, run } from './db.js';

const env = k => (process.env[k] || '').trim();
const list = (k, d) => (env(k) || d).split(',').map(s => s.trim()).filter(Boolean);
const MOCK = () => env('TRYON_MOCK') === '1';
const GEMINI_MODELS = () => list('GEMINI_IMAGE_MODELS', 'gemini-2.5-flash-image');
const OR_MODELS = () => list('OPENROUTER_IMAGE_MODELS', 'google/gemini-2.5-flash-image,bytedance-seed/seedream-4.5,openai/gpt-5-image-mini,black-forest-labs/flux.2-pro');
const PER_DAY = +env('TRYON_DAILY_LIMIT') || 300;                 // new pictures per day for the whole shop (cost cap)

export class TryOnError extends Error { constructor(msg, code = 400) { super(msg); this.code = code; } }
class Skip extends Error { constructor(msg, cool = 0) { super(msg); this.cool = cool; } }   // this AI can't do it now: try the next
const sleep = ms => new Promise(r => setTimeout(r, ms));
const dataUri = im => `data:${im.mime};base64,${Buffer.from(im.bytes).toString('base64')}`;
function parseUri(uri) {
  const m = /^data:(image\/(?:png|jpeg|webp));base64,(.+)$/.exec(uri || '');
  if (!m) throw new TryOnError('Upload a JPG, PNG or WebP photo.');
  return { mime: m[1], bytes: Buffer.from(m[2], 'base64'), b64: m[2] };
}
async function toDataUri(out) {
  if (out.startsWith('data:')) return out;
  const r = await fetch(out); const b = Buffer.from(await r.arrayBuffer());
  return `data:${r.headers.get('content-type') || 'image/png'};base64,${b.toString('base64')}`;
}
async function post(url, headers, body, ms = 90000) {
  const ac = new AbortController(), t = setTimeout(() => ac.abort(), ms);
  try {
    const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json', ...headers }, body: JSON.stringify(body), signal: ac.signal });
    return { status: r.status, j: await r.json().catch(() => ({})) };
  } catch (e) { throw new Skip(e.name === 'AbortError' ? 'timed out' : 'network error: ' + e.message); }
  finally { clearTimeout(t); }
}
const coolOn = s => (s === 429 || s === 402 || s === 403) ? 10 * 60e3 : s >= 500 ? 60e3 : 0;

function prompt(items) {
  const what = items.map((it, i) => `Image ${i + 2}: ${it.category === 'tops' ? 'top' : 'bottoms'}, "${it.product.name}"`).join('; ');
  return `Virtual try-on. Image 1 is a photo of a person. ${what}. ` +
    'Create one photorealistic photo of the SAME person from image 1 wearing these exact clothing pieces. ' +
    'Keep their face, hair, skin tone, body shape, pose, hands, background, lighting and camera framing the same. ' +
    'Copy each garment exactly: colour, fabric, fit, prints, logos and their position. Replace only the matching clothes ' +
    '(a top replaces their top, bottoms replace their bottoms) and keep everything else they are wearing, including any hijab. ' +
    'Natural folds and shadows. No text, no watermark, no extra people. Return only the image.';
}

/* ---------- the AIs ---------- */
const PROVIDERS = {
  async gemini(model, person, garments, text) {
    const key = env('GEMINI_API_KEY'); if (!key) throw new Skip('no key');
    const parts = [{ text }, ...[person, ...garments].map(u => { const p = parseUri(u); return { inline_data: { mime_type: p.mime, data: p.b64 } }; })];
    const { status, j } = await post(`https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent`,
      { 'x-goog-api-key': key }, { contents: [{ role: 'user', parts }], generationConfig: { responseModalities: ['TEXT', 'IMAGE'] } });
    if (status !== 200) throw new Skip(`HTTP ${status} ${(j.error && j.error.message || '').slice(0, 160)}`, coolOn(status));
    const img = ((j.candidates || [])[0]?.content?.parts || []).find(p => p.inlineData || p.inline_data);
    if (!img) throw new Skip('no image returned (' + ((j.candidates || [])[0]?.finishReason || j.promptFeedback?.blockReason || 'unknown') + ')');
    const d = img.inlineData || img.inline_data;
    return `data:${d.mimeType || d.mime_type || 'image/png'};base64,${d.data}`;
  },
  async openrouter(model, person, garments, text) {
    const key = env('OPENROUTER_API_KEY'); if (!key) throw new Skip('no key');
    const content = [{ type: 'text', text }, ...[person, ...garments].map(url => ({ type: 'image_url', image_url: { url } }))];
    const { status, j } = await post('https://openrouter.ai/api/v1/chat/completions',
      { Authorization: 'Bearer ' + key, 'HTTP-Referer': 'https://maka-delta.vercel.app', 'X-Title': 'MAKA' },
      { model, modalities: /gemini|openai|gpt/.test(model) ? ['image', 'text'] : ['image'], messages: [{ role: 'user', content }] });
    if (status !== 200 || j.error) throw new Skip(`HTTP ${status} ${((j.error && j.error.message) || '').slice(0, 160)}`, coolOn(status === 200 ? (j.error.code || 0) : status));
    const url = j.choices?.[0]?.message?.images?.[0]?.image_url?.url;
    if (!url) throw new Skip('no image returned');
    return toDataUri(url);
  },
  async fashn(_m, person, garments, _t, items) {
    const key = env('FASHN_API_KEY'); if (!key) throw new Skip('no key');
    const auth = { Authorization: 'Bearer ' + key };
    let cur = person;
    for (let i = 0; i < garments.length; i++) {
      const { status, j } = await post('https://api.fashn.ai/v1/run', auth, { model_name: 'tryon-v1.6', inputs: { model_image: cur, garment_image: garments[i], category: items[i].category, garment_photo_type: 'auto', mode: 'balanced', output_format: 'jpeg', return_base64: true } });
      if (status !== 200 || !j.id) throw new Skip('HTTP ' + status, coolOn(status));
      const t0 = Date.now(); let out = null;
      while (!out && Date.now() - t0 < 90000) {
        await sleep(2000);
        const r = await fetch('https://api.fashn.ai/v1/status/' + j.id, { headers: auth }); const s = await r.json().catch(() => ({}));
        if (s.status === 'completed' && s.output?.[0]) out = s.output[0];
        if (s.status === 'failed') throw new Skip('failed: ' + JSON.stringify(s.error).slice(0, 120));
      }
      if (!out) throw new Skip('timed out');
      cur = await toDataUri(out);
    }
    return cur;
  }
};
const chain = () => list('TRYON_ORDER', 'gemini,openrouter,fashn').flatMap(p =>
  p === 'gemini' ? (env('GEMINI_API_KEY') ? GEMINI_MODELS().map(m => [p, m]) : [])
  : p === 'openrouter' ? (env('OPENROUTER_API_KEY') ? OR_MODELS().map(m => [p, m]) : [])
  : p === 'fashn' ? (env('FASHN_API_KEY') ? [[p, 'tryon-v1.6']] : []) : []);
export const tryonEnabled = () => MOCK() || chain().length > 0;
export const tryonChain = () => chain().map(([p, m]) => `${p}:${m}`);

const cooling = new Map();   // "provider:model" -> time it can be tried again
async function generate(person, garments, items) {
  if (MOCK()) { await sleep(700); return { image: person, by: 'mock' }; }
  const text = prompt(items), tried = [], t0 = Date.now();
  for (const [p, m] of chain()) {
    const id = `${p}:${m}`;
    if ((cooling.get(id) || 0) > Date.now()) { tried.push(id + ' (resting)'); continue; }
    if (Date.now() - t0 > 150000) break;
    try {
      const image = await PROVIDERS[p](m, person, garments, text, items);
      parseUri(image);
      return { image, by: id };
    } catch (e) {
      if (e instanceof TryOnError) throw e;
      console.warn('try-on: ' + id + ' failed: ' + e.message);
      if (e.cool) cooling.set(id, Date.now() + e.cool);
      tried.push(id);
    }
  }
  console.error('try-on: every AI failed', tried);
  throw new TryOnError('All our try-on AIs are busy right now. Try again in a few minutes, or use the 3D view.', 503);
}

/* model: { modelId } for a MAKA model photo, or { photo: dataUri } for the shopper's own photo (never stored).
   items: [{ product, category, garment: dataUri }] tops first. Returns { image, cached, by }. */
export async function makeTryOn({ model, items }) {
  let person, base = null;
  if (model.modelId) {
    const m = await row('SELECT data FROM models WHERE id = ?', model.modelId);
    if (!m) throw new TryOnError('That model photo is gone. Pick another.');
    base = JSON.parse(m.data).img;
    const im = await row('SELECT mime, bytes FROM images WHERE id = ?', base);
    if (!im) throw new TryOnError('That model photo is missing. Pick another.');
    person = dataUri(im);
  } else {
    const p = parseUri(model.photo);
    if (p.bytes.length > 6 * 1024 * 1024) throw new TryOnError('Photos must be under 6 MB.');
    person = model.photo;
  }
  const garments = items.map(it => it.garment);
  const key = base && 'tv2' + crypto.createHash('sha256').update(base + '|' + garments.map(g => crypto.createHash('sha256').update(g).digest('hex')).join('|')).digest('hex').slice(0, 22);
  if (key) {
    const hit = await row('SELECT id FROM images WHERE id = ?', key);
    if (hit) return { image: '/img/' + key, cached: true, by: 'saved' };
  }
  const day = Number((await row('SELECT COUNT(*) AS n FROM tryon_log WHERE cached = 0 AND ts > ?', Date.now() - 864e5)).n);
  if (day >= PER_DAY) throw new TryOnError("Photo try-on has reached today's limit for the whole shop. Try again tomorrow, or use the 3D view.", 429);
  const out = await generate(person, garments, items);
  if (key) { const p = parseUri(out.image); await run('INSERT OR IGNORE INTO images (id, mime, bytes) VALUES (?, ?, ?)', key, p.mime, p.bytes); return { image: '/img/' + key, cached: false, by: out.by }; }
  return { image: out.image, cached: false, by: out.by };   // shopper's own photo: sent back, never saved
}
