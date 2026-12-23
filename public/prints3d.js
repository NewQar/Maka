// MAKA's own marks on the 3D clothes, matching the flat pictures (flat.js): the bamboo-shoot line along the hem (rebung),
// the night-market print (malam) and the chest pocket. Drawn once, then printed into the cloth by fabrics.js.
import * as THREE from 'three';
const canvasTex = (w, h, draw, wrap) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d')); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16; if (wrap) t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; };
const place = (x, y, z, w, h, back) => new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, back ? Math.PI : 0, 0)), new THREE.Vector3(w, h, 0.16)).invert();
const kept = new Map(), once = (k, f) => kept.get(k) || (kept.set(k, f()), kept.get(k));
export function makaPattern(p, hex) {
  if (!p || p.decal !== 'malam') return null;
  return once('malam' + hex, () => ({ cm: 10, tex: canvasTex(512, 512, c => {
    const k = 512 / 0.1, s = 0.05, col = new THREE.Color(hex).lerp(new THREE.Color('#fff'), 0.05); c.scale(k, k); c.fillStyle = '#' + col.getHexString();
    for (let j = -1; j < 4; j++) for (let i = -2; i < 4; i++) { const x = i * s + (((j % 2) + 2) % 2) * s / 2, y = j * s + s / 2;
      if ((i + j) & 1) { c.beginPath(); c.ellipse(x, y, .0062, .008, 0, 0, 7); c.fill(); c.fillRect(x - .0008, y - .013, .0016, .005); c.fillRect(x - .003, y + .0085, .006, .0015); }
      else { c.beginPath(); for (let a = 0; a < 8; a++) { const t = a * Math.PI / 4, q = a % 2 ? .0024 : .0062; c.lineTo(x + Math.cos(t) * q, y + Math.sin(t) * q); } c.fill(); } }
  }, true) }));
}
export function makaPrints(p, g) {
  if (!p) return []; const main = (g.parts.find(q => q.name === 'cloth') || g.parts[0]).geometry, P = main.attributes.position, out = [];
  if (p.decal === 'rebung') for (const back of [false, true]) out.push(once('rebung' + main.uuid + back, () => {
    // follow the real hem, so the line stays level with it
    const N = 24, W = 0.46, hem = new Array(N).fill(9); let zm = 0; for (let i = 0; i < P.count; i++) { const x = P.getX(i), y = P.getY(i), z = P.getZ(i); if ((z > 0.02) === back || Math.abs(x) > 0.23) continue; if (y < 1.2 && Math.abs(z) > zm) zm = Math.abs(z); const b = Math.floor((x / W + 0.5) * N); if (b >= 0 && b < N && y < hem[b]) hem[b] = y; }
    const ok = hem.filter(v => v < 9), lo = Math.min(...ok); for (let i = 0; i < N; i++) if (hem[i] > 8) hem[i] = hem[i < N / 2 ? hem.findIndex(v => v < 9) : N - 1 - [...hem].reverse().findIndex(v => v < 9)];
    const mid = [...hem].sort((a, b) => a - b)[N >> 1]; for (let i = 0; i < N; i++) { const x = Math.abs((i + 0.5) / N - 0.5) * W; hem[i] = Math.min(Math.max(hem[i], mid - 0.03), mid + (x > 0.13 ? 0.006 : 0.02)); }
    for (let t = 0; t < 4; t++) { const o = hem.slice(); for (let i = 1; i < N - 1; i++) hem[i] = (o[i - 1] + 2 * o[i] + o[i + 1]) / 4; }
    const hi = Math.max(...hem) + 0.075, H = hi - lo, at = x => { const f = Math.max(0, Math.min(N - 1.001, (x / W + 0.5) * N - 0.5)), i = f | 0; return hem[i] + (hem[i + 1] - hem[i]) * (f - i); }, px = 2048;
    const tex = canvasTex(px, Math.round(px * H / W), c => { const k = px / W, s = 0.0265, X = x => (back ? -x : x) + W / 2, Y = y => hi - y, up = 0.034; c.scale(k, k); c.strokeStyle = c.fillStyle = '#c8a24a'; c.lineWidth = 0.0013; c.beginPath(); for (let x = -W / 2; x <= W / 2; x += 0.005) c.lineTo(X(x), Y(at(x) + up - 0.003)); c.stroke();
      for (let x = -s * 8; x <= s * 8.01; x += s) { const a = X(x), b = Y(at(x) + up); c.lineWidth = s * 0.055; c.beginPath(); c.moveTo(a - s * .42, b); c.lineTo(a, b - s * .78); c.lineTo(a + s * .42, b); c.closePath(); c.stroke(); c.beginPath(); c.moveTo(a - s * .19, b); c.lineTo(a, b - s * .42); c.lineTo(a + s * .19, b); c.closePath(); c.fill(); } });
    return { tex, m: place(0, lo + H / 2, (back ? -1 : 1) * zm, W, H, back) };
  }));
  if (p.decal === 'pocket' || (p.details && p.details.pocket)) out.push(once('pocket' + main.uuid, () => { let top = 0, zm = 0; for (let i = 0; i < P.count; i++) { if (P.getY(i) > top) top = P.getY(i); if (P.getZ(i) > zm) zm = P.getZ(i); }
    const w = .111, h = .126, tex = canvasTex(888, 1008, c => { c.scale(8000, 8000); c.translate(.003, .003); const W = .105, H = .12, o = i => { c.beginPath(); c.moveTo(i, i); c.lineTo(W - i, i); c.lineTo(W - i, H * .86 - i); c.lineTo(W / 2, H - i); c.lineTo(i, H * .86 - i); c.closePath(); };
      c.strokeStyle = 'rgba(0,0,0,.45)'; c.lineWidth = .0016; o(0); c.stroke(); c.fillStyle = 'rgba(255,255,255,.03)'; c.fill(); c.strokeStyle = 'rgba(255,255,255,.25)'; c.lineWidth = .0007; c.setLineDash([.0028, .0014]); o(.0035); c.stroke(); c.beginPath(); c.moveTo(.003, .018); c.lineTo(W - .003, .018); c.stroke(); });
    return { tex, m: place(.0975, top - .297, zm, w, h, false) }; }));
  return out;
}
