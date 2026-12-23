// Writes public/models/v2/index.json: which v2 garments exist, with a short fingerprint so browsers fetch a changed file again.
// Run it after adding or changing anything in public/models/v2:  node tools/v2/stage/manifest.mjs
import fs from 'node:fs'; import path from 'node:path'; import { createHash } from 'node:crypto'; import { fileURLToPath } from 'node:url';
export function build(dir = path.join(path.dirname(fileURLToPath(import.meta.url)), '../../../public/models/v2')) {
  const out = {}, hash = f => createHash('sha1').update(fs.readFileSync(path.join(dir, f))).digest('hex');
  for (const f of fs.readdirSync(dir).filter(f => f.endsWith('.json') && f !== 'index.json').sort()) {
    const k = f.slice(0, -5); let j; try { j = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')); } catch { continue; }
    const need = [(j.glb ? j.glb.replace(/\.glb$/, '') : k) + '.glb', ...Object.values(j.parts || {}).flatMap(p => Object.values(p.maps || {}))].filter(Boolean);
    const gone = need.filter(n => !fs.existsSync(path.join(dir, n))); if (gone.length) { console.warn(k, 'left out, missing', gone.join(', ')); continue; }
    out[k] = createHash('sha1').update([f, ...new Set(need)].map(hash).join('')).digest('hex').slice(0, 8);
  }
  return out;
}
if (process.argv[1] === fileURLToPath(import.meta.url)) { const o = build(), f = path.join(path.dirname(fileURLToPath(import.meta.url)), '../../../public/models/v2/index.json'), s = JSON.stringify(o, null, 1) + '\n'; if (!fs.existsSync(f) || fs.readFileSync(f, 'utf8') !== s) fs.writeFileSync(f, s); }
