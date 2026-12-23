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
  if (p.decal === 'pocket' || (p.details && p.details.pocket)) out.push(once('pocket' + main.uuid, () => { let top = 0, zm = 0; for (let i = 0; i < P.count; i++) { if (P.getY(i) > top) top = P.getY(i); if (P.getZ(i) > zm) zm = P.getZ(i); }
    const w = .111, h = .126, tex = canvasTex(888, 1008, c => { c.scale(8000, 8000); c.translate(.003, .003); const W = .105, H = .12, o = i => { c.beginPath(); c.moveTo(i, i); c.lineTo(W - i, i); c.lineTo(W - i, H * .86 - i); c.lineTo(W / 2, H - i); c.lineTo(i, H * .86 - i); c.closePath(); };
      c.strokeStyle = 'rgba(0,0,0,.45)'; c.lineWidth = .0016; o(0); c.stroke(); c.fillStyle = 'rgba(255,255,255,.03)'; c.fill(); c.strokeStyle = 'rgba(255,255,255,.25)'; c.lineWidth = .0007; c.setLineDash([.0028, .0014]); o(.0035); c.stroke(); c.beginPath(); c.moveTo(.003, .018); c.lineTo(W - .003, .018); c.stroke(); });
    return { tex, m: place(.0975, top - .297, zm, w, h, false) }; }));
  return out;
}

/* the rebung line runs round the whole hem. For every direction round the body this measures how high the hem is and how far
   along the hem you have come, so each shoot is the same size at the front, the sides and the back. */
export function makaBand(p, g) {
  if (!p || p.decal !== 'rebung') return null; const main = (g.parts.find(q => q.name === 'cloth') || g.parts[0]).geometry;
  return once('band' + main.uuid, () => {
    const P = main.attributes.position, N = 128, hem = new Array(N).fill(9), rad = new Array(N).fill(0), bin = (x, z) => Math.floor((Math.atan2(z, x) / (2 * Math.PI) + 0.5) * N) % N, fill = A => { for (let i = 0; i < N; i++) if (!isFinite(A[i])) { let l = 1, r = 1; while (!isFinite(A[(i - l + N) % N])) l++; while (!isFinite(A[(i + r) % N])) r++; A[i] = (A[(i - l + N) % N] * r + A[(i + r) % N] * l) / (l + r); } }, soft = (A, n) => { for (let t = 0; t < n; t++) { const o = A.slice(); for (let i = 0; i < N; i++) A[i] = (o[(i + N - 1) % N] + 2 * o[i] + o[(i + 1) % N]) / 4; } };
    let low = 9; for (let i = 0; i < P.count; i++) if (Math.abs(P.getX(i)) < 0.2 && P.getY(i) < low) low = P.getY(i);
    for (let i = 0; i < P.count; i++) { const x = P.getX(i), y = P.getY(i), z = P.getZ(i); if (y > low + 0.14 || Math.abs(x) > 0.3) continue; const b = bin(x, z), r = Math.hypot(x, z); if (y < hem[b]) hem[b] = y; if (r > rad[b]) rad[b] = r; }
    for (let i = 0; i < N; i++) if (hem[i] > 8) { hem[i] = NaN; rad[i] = NaN; } fill(hem); fill(rad); soft(hem, 6); soft(rad, 18);
    const at = i => { const a = ((i + 0.5) / N - 0.5) * 2 * Math.PI, r = rad[(i + N) % N]; return [Math.cos(a) * r, Math.sin(a) * r]; }, arc = [0]; for (let i = 1; i <= N; i++) { const [x0, z0] = at(i - 1), [x1, z1] = at(i); arc.push(arc[i - 1] + Math.hypot(x1 - x0, z1 - z0)); }
    const full = arc[N], n = Math.round(full / 0.0265), d = new Float32Array(N * 4), mean = hem.reduce((a, b) => a + b, 0) / N;   // a whole number of shoots, so the line closes without a cut
    for (let i = 0; i < N; i++) { d[i * 4] = hem[i] - mean; d[i * 4 + 1] = arc[i] / full * n - (i + 0.5) / N * n; }
    const h = new Uint16Array(N * 4); for (let i = 0; i < h.length; i++) h[i] = THREE.DataUtils.toHalfFloat(d[i]); const lut = new THREE.DataTexture(h, N, 1, THREE.RGBAFormat, THREE.HalfFloatType); lut.wrapS = THREE.RepeatWrapping; lut.minFilter = lut.magFilter = THREE.LinearFilter; lut.needsUpdate = true;
    const s = 0.0265, H = 0.034, tex = canvasTex(424, 544, c => { const k = 16000; c.scale(k, k); c.strokeStyle = c.fillStyle = '#c8a24a'; const Y = y => 0.028 - (y - 0.032), b = Y(0.034), a = s / 2; c.lineWidth = 0.0013; c.beginPath(); c.moveTo(-1, Y(0.031)); c.lineTo(1, Y(0.031)); c.stroke(); for (const o of [-s, 0, s]) { c.lineWidth = s * 0.055; c.beginPath(); c.moveTo(a + o - s * .42, b); c.lineTo(a + o, b - s * .78); c.lineTo(a + o + s * .42, b); c.closePath(); c.stroke(); c.beginPath(); c.moveTo(a + o - s * .19, b); c.lineTo(a + o, b - s * .42); c.lineTo(a + o + s * .19, b); c.closePath(); c.fill(); } });
    tex.wrapS = THREE.RepeatWrapping; return { tex, lut, mean, n, from: 0.026, h: H, len: s };
  });
}
