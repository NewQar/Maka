// MAKA template human: a realistic CC0 body made with MakeHuman (public/templates/human.glb)
// plus "fit grids" (public/templates/human.json): the outline of the torso, arms and legs at many
// cross-sections. Clothes are cut from those outlines, so every piece fits this exact body and can be
// made slimmer, boxier, longer or shorter, recoloured and printed on.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

export const H = { ready: false, data: null, body: null };
const sstep = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const V3 = a => new THREE.Vector3(a[0], a[1], a[2]);

export async function loadHuman(base = '/templates/') {
  const [data, gltf] = await Promise.all([
    fetch(base + 'human.json').then(r => { if (!r.ok) throw new Error('no template'); return r.json(); }),
    new GLTFLoader().loadAsync(base + 'human.glb')
  ]);
  H.data = data; H.body = gltf.scene; H.ready = true;
  for (const k of ['torso']) prep(data[k], true);
  for (const s of ['L', 'R']) { prep(data.arms[s]); prep(data.legs[s]); }
  return H;
}

/* ---------- grids ----------
   A grid is a list of rings. Each ring has a centre c, a sideways axis S, a forward axis B, an arc position s
   (metres along the limb) and ANG radii, evenly spaced from angle 0 (= +S, the outside of the left limb)
   through PI/2 (= +B, the front). */
function prep(g, vertical) {
  const n = g.c.length;
  g.n = n; g.ang = g.r[0].length;
  g.C = g.c.map(V3);
  g.Sv = vertical ? g.c.map(() => new THREE.Vector3(1, 0, 0)) : g.S.map(V3);
  g.Bv = vertical ? g.c.map(() => new THREE.Vector3(0, 0, 1)) : g.B.map(V3);
  if (vertical) { g.s = g.c.map(c => c[1] - g.c[0][1]); }
  g.len = g.s[n - 1];
}
// index (fractional) of the ring at arc position s, or at height y for the torso
const ringAtS = (g, s) => { const k = g.s.findIndex(v => v >= s); if (k <= 0) return k === 0 ? 0 : g.n - 1; return k - 1 + (s - g.s[k - 1]) / (g.s[k] - g.s[k - 1]); };

/* fitted copy of a grid's radii: ease (m, can vary along the piece), width factor, "hang" (fabric falls straight
   down from the widest point instead of following the body in), and smoothing around each ring. */
function fitted(g, o) {
  const { i0 = 0, i1 = g.n - 1, ease = 0.01, w = 1, hang = 0, hangDown = true, hangFrom = null, smooth = 2, round = 0, flare = 0, gap = 0.004 } = o;
  const A = g.ang, out = [];
  for (let i = i0; i <= i1; i++) {
    const u = (i - i0) / Math.max(1, i1 - i0);
    const r = g.r[i], mx = Math.max(...r), mean = r.reduce((a, b) => a + b, 0) / A;
    const e = typeof ease === 'function' ? ease(u) : ease;
    // round: blend the body outline toward a circle (sleeves and wide legs don't follow muscles)
    const rd = typeof round === 'function' ? round(u) : round;
    out.push(r.map(v => (v * (1 - rd) + (mean * 0.5 + mx * 0.5) * rd + e + flare * u * u) * w));
  }
  // smoothing around the ring (fabric bridges small dips)
  for (let k = 0; k < smooth; k++) for (const r of out) {
    const c = r.slice(); for (let j = 0; j < A; j++) r[j] = (c[(j + A - 1) % A] + 2 * c[j] + c[(j + 1) % A]) / 4;
  }
  // hang: going away from the anchor end, radii may only shrink slowly (cloth drapes, it doesn't hug)
  if (hang > 0) {
    const order = hangDown ? [...out.keys()].reverse() : [...out.keys()];
    let prev = null;
    for (const i of order) {
      const u = i / Math.max(1, out.length - 1);
      if (hangFrom != null && (hangDown ? u > hangFrom : u < hangFrom)) continue;   // above the armpits: fitted, no drape
      if (prev) for (let j = 0; j < A; j++) out[i][j] = Math.max(out[i][j], prev[j] * (1 - (1 - hang) * 0.02));
      prev = out[i];
    }
  }
  // smooth along the piece
  for (let k = 0; k < 2; k++) for (let i = 1; i < out.length - 1; i++) for (let j = 0; j < A; j++) out[i][j] = (out[i - 1][j] + 2 * out[i][j] + out[i + 1][j]) / 4;
  // never closer to the skin than gap (smoothing can pull fabric into the body at bony points)
  for (let i = 0; i < out.length; i++) { const r = g.r[i0 + i], rp = g.r[Math.max(i0, i0 + i - 1)], rn = g.r[Math.min(i1, i0 + i + 1)]; for (let j = 0; j < A; j++) out[i][j] = Math.max(out[i][j], Math.max(r[j], rp[j], rn[j]) + gap); }
  return { g, i0, i1, R: out };
}

// radius / frame at fractional ring f (0..R.length-1) and angle a
function sampleR(F, f, a) {
  const A = F.g.ang, R = F.R, n = R.length;
  f = Math.min(n - 1, Math.max(0, f));
  const i = Math.min(n - 2, Math.floor(f)), u = f - i;
  let ja = ((a / (Math.PI * 2)) % 1 + 1) % 1 * A; const j = Math.floor(ja) % A, v = ja - Math.floor(ja), j2 = (j + 1) % A;
  const r0 = R[i][j] * (1 - v) + R[i][j2] * v, r1 = R[i + 1][j] * (1 - v) + R[i + 1][j2] * v;
  return r0 * (1 - u) + r1 * u;
}
function frameAtF(F, f) {
  const g = F.g, gi = F.i0 + f, i = Math.min(g.n - 2, Math.max(0, Math.floor(gi))), u = Math.min(1, Math.max(0, gi - i));
  const c = g.C[i].clone().lerp(g.C[i + 1], u), S = g.Sv[i].clone().lerp(g.Sv[i + 1], u).normalize(), B = g.Bv[i].clone().lerp(g.Bv[i + 1], u).normalize();
  const s = g.s[i] * (1 - u) + g.s[i + 1] * u;
  return { c, S, B, s };
}

/* the mesh primitive: like engine.js tube(), but following the body.
   t runs 0..1 over the fitted range (0 = ring i0). */
export function shell(F, o = {}) {
  const { t0 = 0, t1 = 1, a0 = 0, a1 = Math.PI * 2, off = 0, fold = null, rings = 60, seg = 64, decal = false, flip = false } = o;
  const n = F.R.length - 1, pos = [], uv = [], idx = [];
  const full = Math.abs(a1 - a0 - Math.PI * 2) < 1e-6;
  const s0 = frameAtF(F, 0).s;
  for (let i = 0; i <= rings; i++) {
    const t = t0 + (t1 - t0) * i / rings, f = t * n, fr = frameAtF(F, f);
    for (let j = 0; j <= seg; j++) {
      const a = a0 + (a1 - a0) * j / seg, ca = Math.cos(a), sa = Math.sin(a);
      const r = sampleR(F, f, a) + off + (fold ? fold(t, a) : 0);
      pos.push(fr.c.x + (fr.S.x * ca + fr.B.x * sa) * r, fr.c.y + (fr.S.y * ca + fr.B.y * sa) * r, fr.c.z + (fr.S.z * ca + fr.B.z * sa) * r);
      if (decal) uv.push(1 - j / seg, i / rings); else uv.push((a - a0) * r, Math.abs(fr.s - s0));
    }
  }
  for (let i = 0; i < rings; i++) for (let j = 0; j < seg; j++) {
    const a = i * (seg + 1) + j, b = a + seg + 1;
    if (flip) idx.push(a, a + 1, b, b, a + 1, b + 1); else idx.push(a, b, a + 1, b, b + 1, a + 1);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geo.setIndex(idx); geo.computeVertexNormals();
  // outward normals: check the middle vertex
  const mi = Math.floor(rings / 2), mj = Math.floor(seg / 2), vi = mi * (seg + 1) + mj;
  const P = new THREE.Vector3().fromBufferAttribute(geo.attributes.position, vi), N = new THREE.Vector3().fromBufferAttribute(geo.attributes.normal, vi);
  if (N.dot(P.sub(frameAtF(F, (t0 + (t1 - t0) * mi / rings) * n).c)) < 0) {
    for (let k = 0; k < idx.length; k += 3) { const s = idx[k + 1]; idx[k + 1] = idx[k + 2]; idx[k + 2] = s; }
    geo.setIndex(idx); geo.computeVertexNormals();
  }
  if (full) { const nr = geo.attributes.normal; for (let i = 0; i <= rings; i++) { const a = i * (seg + 1), b = a + seg; const x = nr.getX(a) + nr.getX(b), y = nr.getY(a) + nr.getY(b), z = nr.getZ(a) + nr.getZ(b), l = Math.hypot(x, y, z) || 1; nr.setXYZ(a, x / l, y / l, z / l); nr.setXYZ(b, x / l, y / l, z / l); } }
  return geo;
}
// rolled edge (hem, cuff, collar) at t
export const edge = (F, t, thick, o = {}) => shell(F, { ...o, t0: t - (o.w || 0.012), t1: t + (o.w || 0.012), rings: 8, seg: o.seg || 64, fold: (u, a) => thick * Math.sin(Math.PI * (u - t + (o.w || 0.012)) / (2 * (o.w || 0.012))) + (o.fold ? o.fold(u, a) : 0) });

/* ---------- convenience: fitted pieces ---------- */
const D = () => H.data;
export const T = {
  // torso rings between heights y0..y1
  torso(y0, y1, o) { const g = D().torso, i0 = Math.max(0, Math.floor(ringAtS(g, y0 - g.c[0][1]))), i1 = Math.min(g.n - 1, Math.ceil(ringAtS(g, y1 - g.c[0][1]))); return fitted(g, { ...o, i0, i1 }); },
  arm(side, s0, s1, o) { const g = D().arms[side], i0 = Math.max(0, Math.floor(ringAtS(g, s0))), i1 = Math.min(g.n - 1, Math.ceil(ringAtS(g, s1))); return fitted(g, { ...o, i0, i1, hangDown: false }); },
  leg(side, s0, s1, o) { const g = D().legs[side], i0 = Math.max(0, Math.floor(ringAtS(g, s0))), i1 = Math.min(g.n - 1, Math.ceil(ringAtS(g, s1))); return fitted(g, { ...o, i0, i1, hangDown: false }); },
  y(F, t) { return frameAtF(F, t * (F.R.length - 1)).c.y; },
  tAtY(F, y) { const n = F.R.length - 1; let best = 0, bd = 1e9; for (let i = 0; i <= n * 4; i++) { const d = Math.abs(frameAtF(F, i / 4).c.y - y); if (d < bd) { bd = d; best = i / 4 / n; } } return best; },
  frame: (F, t) => frameAtF(F, t * (F.R.length - 1)),
  r: (F, t, a) => sampleR(F, t * (F.R.length - 1), a)
};

/* ---------- the body ---------- */
function eyeTex() {
  const cv = document.createElement('canvas'); cv.width = 256; cv.height = 128; const c = cv.getContext('2d');
  c.fillStyle = '#ddd2c8'; c.fillRect(0, 0, 256, 128);
  const g = c.createLinearGradient(0, 0, 0, 18); g.addColorStop(0, '#120b07'); g.addColorStop(0.35, '#2a170d'); g.addColorStop(0.8, '#4a2c18'); g.addColorStop(1, '#3a2316');
  c.fillStyle = g; c.fillRect(0, 0, 256, 18); c.fillStyle = '#ddd2c8'; c.globalAlpha = 0.25; c.fillRect(0, 17, 256, 3);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function browTex() {
  const cv = document.createElement('canvas'); cv.width = 512; cv.height = 96; const c = cv.getContext('2d');
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  c.lineCap = 'round';
  for (let k = 0; k < 900; k++) {
    const t = rnd(), v = 0.5 + (rnd() - 0.5) * (0.95 - 0.5 * t);
    const fade = Math.min(1, t / 0.08) * (1 - Math.max(0, t - 0.82) / 0.18);
    if (rnd() > fade) continue;
    const x = t * 512, y = v * 96, len = 14 + rnd() * 14, ang = (t < 0.25 ? -1.2 : -0.35) + (rnd() - 0.5) * 0.35;
    c.strokeStyle = `rgba(20,14,10,${0.35 + rnd() * 0.4})`; c.lineWidth = 1.4 + rnd() * 1.4;
    c.beginPath(); c.moveTo(x, y); c.lineTo(x + Math.cos(ang) * len, y + Math.sin(ang) * len); c.stroke();
  }
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
let eyeT = null, browT = null;
export function humanBody(skinHex, tex) {
  const grp = new THREE.Group(), skin = new THREE.Color(skinHex);
  const brow = skin.clone().multiplyScalar(0.22).lerp(new THREE.Color('#140d09'), 0.6);
  const mat = new THREE.MeshPhysicalMaterial({ color: skin, roughness: 0.52, vertexColors: true, sheen: 0.4, sheenRoughness: 0.55, sheenColor: skin.clone().lerp(new THREE.Color('#ffd5c2'), 0.5), bumpMap: tex ? tex('grain', 90) : null, bumpScale: 0.12 });
  mat.onBeforeCompile = sh => {
    sh.uniforms.browCol = { value: brow };
    sh.fragmentShader = 'uniform vec3 browCol;\n' + sh.fragmentShader.replace('#include <color_fragment>',
      '#if defined( USE_COLOR_ALPHA )\n diffuseColor.rgb *= mix(vec3(1.0), vColor.rgb, 0.9);\n diffuseColor.rgb = mix(diffuseColor.rgb, browCol, 1.0 - vColor.a);\n#endif');
  };
  const lash = new THREE.MeshStandardMaterial({ color: '#3a2a20', roughness: 0.8, side: THREE.DoubleSide, transparent: true, opacity: 0.55 });
  browT = browT || browTex();
  const browM = new THREE.MeshStandardMaterial({ map: browT, transparent: true, depthWrite: false, roughness: 0.9, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2 });
  const hair = new THREE.MeshStandardMaterial({ color: '#15100d', roughness: 0.75, vertexColors: true, transparent: true, bumpMap: tex ? tex('hair', 30) : null, bumpScale: 1.5 });
  H.body.traverse(o => {
    if (!o.isMesh) return;
    const kind = o.name.startsWith('lash') ? 'lash' : o.name.startsWith('hair') ? 'hair' : o.name.startsWith('brow') ? 'brow' : 'body';
    const m = new THREE.Mesh(o.geometry.clone(), { lash, hair, brow: browM, body: mat }[kind]);
    m.castShadow = m.receiveShadow = kind === 'body'; m.name = kind === 'hair' ? 'hairshort' : kind; grp.add(m);
  });
  eyeT = eyeT || eyeTex();
  for (const e of D().eyes) {
    const g = new THREE.SphereGeometry(e.r * 0.98, 32, 16); g.rotateX(Math.PI / 2);
    const m = new THREE.Mesh(g, new THREE.MeshPhysicalMaterial({ map: eyeT, roughness: 0.15, clearcoat: 1 }));
    m.position.copy(V3(e.c)); m.rotation.y = -Math.sign(e.c[0]) * 0.05; grp.add(m);
  }
  return grp;
}

/* where the procedural hats and shoes go on this body */
// procedural hats were made for a head whose hair shell is centred at (0,1.666,-0.014), radii 0.0855 x 0.101 x 0.106
// (the procedural eyes sit at 1.638, 0.129 below the top of its hair)
// (its brim line is at y 1.664, the crown top at 1.778, crown radii 0.089 x 0.108)
export function hatFit() {
  const h = D().head, brow = D().eyes[0].c[1] + 0.036, top = h.top + 0.016;
  const sy = (top - brow) / 0.114, sx = (h.rx + 0.013) / 0.089, sz = (h.rz + 0.012) / 0.108;
  return { pos: new THREE.Vector3(0, brow - 1.664 * sy, h.c[2] + 0.014 * sz), scale: new THREE.Vector3(sx, sy, sz) };
}
// procedural shoes: sole heel 0.08 behind the origin, toes along +z, sized for a 0.262 m foot
export function shoeFit(side) {
  const f = D().feet[side], k = f.len / 0.262;
  return { pos: new THREE.Vector3(f.heel[0], 0, f.back + 0.08 * k - 0.012), rotY: f.rotY + Math.sign(f.heel[0]) * 0.06, scale: k };
}
