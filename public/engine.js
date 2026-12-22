// MAKA fitting engine: procedural human model + garments, rendered with three.js
import * as THREE from 'three';

const Z = new THREE.Vector3(0, 0, 1);
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const sstep = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/* ---------- smooth profile interpolation (cubic Hermite) ---------- */
function herm(keys, t, k) {
  const n = keys.length;
  if (t <= keys[0][0]) return keys[0][k];
  if (t >= keys[n - 1][0]) return keys[n - 1][k];
  let i = 0; while (i < n - 2 && t > keys[i + 1][0]) i++;
  const slope = j => {
    if (j <= 0) return (keys[1][k] - keys[0][k]) / (keys[1][0] - keys[0][0]);
    if (j >= n - 1) return (keys[n - 1][k] - keys[n - 2][k]) / (keys[n - 1][0] - keys[n - 2][0]);
    return (keys[j + 1][k] - keys[j - 1][k]) / (keys[j + 1][0] - keys[j - 1][0]);
  };
  const t0 = keys[i][0], h = keys[i + 1][0] - t0, u = (t - t0) / h, u2 = u * u, u3 = u2 * u;
  const v0 = keys[i][k], v1 = keys[i + 1][k], m0 = slope(i) * h, m1 = slope(i + 1) * h;
  const lo = Math.min(v0, v1), hi = Math.max(v0, v1), sp = (hi - lo) * 0.25 + 0.002;
  const v = (2 * u3 - 3 * u2 + 1) * v0 + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * v1 + (u3 - u2) * m1;
  return Math.min(hi + sp, Math.max(lo - sp, v));
}
// profile keyed by world y on a straight vertical path
const byY = (y0, y1, rows) => rows.map(([y, a, b]) => [(y - y0) / (y1 - y0), a, b]);

function makeCurve(path) {
  return path.length > 2 ? new THREE.CatmullRomCurve3(path, false, 'centripetal') : new THREE.LineCurve3(path[0], path[1]);
}
function frameAt(curve, t) {
  const c = curve.getPointAt(t), T = curve.getTangentAt(t).normalize();
  const S = new THREE.Vector3().crossVectors(T, Z);
  if (S.lengthSq() < 1e-8) S.set(1, 0, 0);
  S.normalize(); if (S.x < 0) S.negate();
  const B = new THREE.Vector3().crossVectors(S, T).normalize(); if (B.z < 0) B.negate();
  return { c, T, S, B };
}

/* ---------- the one shape primitive: an elliptical tube along a path ---------- */
function tube(o) {
  const { path, prof, seg = 48, rings = 60, t0 = 0, t1 = 1, a0 = 0, a1 = Math.PI * 2, off = 0, fold = null, n = 2, decal = false } = o;
  const curve = makeCurve(path), len = curve.getLength();
  const pos = [], uv = [], idx = [], centers = [];
  const full = Math.abs(a1 - a0 - Math.PI * 2) < 1e-6;
  const r = new THREE.Vector3(), rn = new THREE.Vector3();
  for (let i = 0; i <= rings; i++) {
    const t = t0 + (t1 - t0) * i / rings, f = frameAt(curve, t);
    const rx = Math.max(0, herm(prof, t, 1)), rz = Math.max(0, herm(prof, t, 2));
    centers.push(f.c);
    for (let j = 0; j <= seg; j++) {
      const a = a0 + (a1 - a0) * j / seg, ca = Math.cos(a), sa = Math.sin(a);
      const cx = Math.sign(ca) * Math.pow(Math.abs(ca), 2 / n), sz = Math.sign(sa) * Math.pow(Math.abs(sa), 2 / n);
      r.copy(f.S).multiplyScalar(cx * rx).addScaledVector(f.B, sz * rz);
      let d = off + (fold ? fold(t, a) : 0);
      if (d && r.lengthSq() > 1e-10) { rn.copy(f.S).multiplyScalar(ca).addScaledVector(f.B, sa).normalize(); r.addScaledVector(rn, d); }
      pos.push(f.c.x + r.x, f.c.y + r.y, f.c.z + r.z);
      if (decal) uv.push(1 - j / seg, i / rings); else uv.push((a - a0) * (rx + rz) * 0.5, t * len);
    }
  }
  for (let i = 0; i < rings; i++) for (let j = 0; j < seg; j++) {
    const a = i * (seg + 1) + j, b = a + seg + 1;
    idx.push(a, b, a + 1, b, b + 1, a + 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx); g.computeVertexNormals();
  // make normals point outward
  const mi = Math.floor(rings / 2), mj = Math.floor(seg / 2), vi = mi * (seg + 1) + mj;
  const P = new THREE.Vector3().fromBufferAttribute(g.attributes.position, vi), N = new THREE.Vector3().fromBufferAttribute(g.attributes.normal, vi);
  if (N.dot(P.sub(centers[mi])) < 0) {
    for (let k = 0; k < idx.length; k += 3) { const s = idx[k + 1]; idx[k + 1] = idx[k + 2]; idx[k + 2] = s; }
    g.setIndex(idx); g.computeVertexNormals();
  }
  if (full) { // weld the seam's normals
    const nr = g.attributes.normal;
    for (let i = 0; i <= rings; i++) {
      const a = i * (seg + 1), b = a + seg;
      const x = nr.getX(a) + nr.getX(b), y = nr.getY(a) + nr.getY(b), z = nr.getZ(a) + nr.getZ(b), l = Math.hypot(x, y, z) || 1;
      nr.setXYZ(a, x / l, y / l, z / l); nr.setXYZ(b, x / l, y / l, z / l);
    }
  }
  g.userData.curve = curve;
  return g;
}
// thick rolled edge (hem, cuff, collar) at parameter t of a path
function hemRing(path, t, rx, rz, thick) {
  const f = frameAt(makeCurve(path), t);
  const g = new THREE.TorusGeometry(1, thick / ((rx + rz) / 2), 10, 56);
  const m = new THREE.Matrix4().makeBasis(f.S.clone().multiplyScalar(rx), f.B.clone().multiplyScalar(rz), f.T.clone().multiplyScalar((rx + rz) / 2));
  m.setPosition(f.c); g.applyMatrix4(m); g.computeVertexNormals();
  return g;
}
function ellipsoid(rx, ry, rz, opts = {}) {
  const g = new THREE.SphereGeometry(1, opts.w || 48, opts.h || 32, 0, Math.PI * 2, opts.t0 || 0, opts.tl || Math.PI);
  g.scale(rx, ry, rz); return g;
}

/* ---------- procedural fabric textures ---------- */
function hash(x, y) { let h = x * 374761393 + y * 668265263; h = (h ^ (h >> 13)) * 1274126177; return ((h ^ (h >> 16)) & 0xffff) / 0xffff; }
function vnoise(x, y, p) { // tileable value noise, period p
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi;
  const g = (a, b) => hash(((a % p) + p) % p, ((b % p) + p) % p);
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  return (g(xi, yi) * (1 - u) + g(xi + 1, yi) * u) * (1 - v) + (g(xi, yi + 1) * (1 - u) + g(xi + 1, yi + 1) * u) * v;
}
const S = 256;
function canvasTex(fn, color = false) {
  const cv = document.createElement('canvas'); cv.width = cv.height = S;
  const cx = cv.getContext('2d'), im = cx.createImageData(S, S);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const v = fn(x, y), o = (y * S + x) * 4;
    const c = Array.isArray(v) ? v : [v, v, v];
    im.data[o] = c[0] * 255; im.data[o + 1] = c[1] * 255; im.data[o + 2] = c[2] * 255; im.data[o + 3] = 255;
  }
  cx.putImageData(im, 0, 0);
  const t = new THREE.CanvasTexture(cv);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4;
  if (color) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
const fbm = (x, y, sc, oct = 3) => { let v = 0, a = 0.5, f = 1; for (let i = 0; i < oct; i++) { v += a * vnoise(x * f / sc, y * f / sc, Math.round(S * f / sc)); a *= 0.5; f *= 2; } return v / 0.875; };
const PAT = {
  knit: (x, y) => { const col = x % 8, row = Math.floor(y / 6); const vv = Math.abs(col - 4) / 4; const sh = ((y % 6) / 6); return 0.35 + 0.4 * (1 - Math.abs(vv - sh)) + 0.12 * fbm(x, y, 16); },
  slub: (x, y) => 0.45 + 0.22 * Math.sin(x * Math.PI / 3) * Math.sin(y * Math.PI / 3) + 0.3 * (fbm(x, y * 0.08, 8) - 0.5) + 0.1 * fbm(x, y, 4),
  fleece: (x, y) => 0.3 + 0.55 * fbm(x, y, 6, 4),
  twill: (x, y) => 0.5 + 0.32 * Math.sin((x + y) * Math.PI * 2 / 8) + 0.18 * (fbm(x, y, 4) - 0.5),
  canvas: (x, y) => 0.5 + 0.2 * Math.sin(x * Math.PI * 2 / 6) * (y % 12 < 6 ? 1 : -1) + 0.2 * Math.sin(y * Math.PI * 2 / 6) + 0.12 * fbm(x, y, 4),
  cord: (x, y) => 0.5 + 0.48 * Math.sin(x * Math.PI * 2 / 12) + 0.08 * fbm(x, y, 4),
  grain: (x, y) => 0.5 + 0.45 * (fbm(x, y, 5, 4) - 0.5),
  hair: (x, y) => 0.25 + 0.6 * fbm(x * 0.15, y * 3, 6, 3),
  denimColor: (x, y) => { const s = 0.86 + 0.24 * fbm(x * 0.25, y * 2.5, 10, 3) + 0.08 * Math.sin((x + y) * Math.PI * 2 / 8); return [s, s, s]; }
};
const texCache = {};
function tex(kind, rep, color = false) {
  const key = kind + rep;
  if (!texCache[key]) {
    const base = texCache['_' + kind] || (texCache['_' + kind] = canvasTex(PAT[kind], color));
    const t = base.clone(); t.repeat.set(rep, rep); t.needsUpdate = true; texCache[key] = t;
  }
  return texCache[key];
}
const FAB = {
  jersey: { rough: 0.9, sheen: 0.7, bump: 'knit', rep: 24, bs: 1.1 },
  linen: { rough: 0.95, sheen: 0.45, bump: 'slub', rep: 18, bs: 1.4 },
  fleece: { rough: 1, sheen: 1, bump: 'fleece', rep: 14, bs: 1.2 },
  denim: { rough: 0.85, sheen: 0.35, bump: 'twill', rep: 28, bs: 1.6, map: 'denimColor' },
  twill: { rough: 0.9, sheen: 0.5, bump: 'twill', rep: 44, bs: 0.6 },
  canvas: { rough: 0.95, sheen: 0.5, bump: 'canvas', rep: 34, bs: 0.6 },
  leather: { rough: 0.45, sheen: 0, bump: 'grain', rep: 14, bs: 0.5, cc: 0.35 },
  suede: { rough: 1, sheen: 0.9, bump: 'fleece', rep: 30, bs: 0.7 },
  rubber: { rough: 0.7, sheen: 0, bump: 'grain', rep: 40, bs: 0.3 },
  cord: { rough: 1, sheen: 1, bump: 'cord', rep: 12, bs: 1.5 },
  nylon: { rough: 0.5, sheen: 0.25, bump: 'grain', rep: 50, bs: 0.25, cc: 0.2 },
  satin: { rough: 0.35, sheen: 0.6, bump: 'twill', rep: 60, bs: 0.2 }
};
const WHITE = new THREE.Color(1, 1, 1);
// A colour can be a plain hex or { hex, pattern: imageId, patternCm }. While a garment is built,
// PATTERN holds the pattern so the garment's main fabric picks it up.
let PATTERN = null;
export function fabric(hex, kind, extra = {}) {
  const f = FAB[kind] || FAB.jersey, c = new THREE.Color(hex);
  const pat = PATTERN && hex === PATTERN.hex ? texFor(PATTERN.pattern) : null;
  const m = new THREE.MeshPhysicalMaterial({
    color: c, roughness: f.rough, metalness: 0, side: THREE.DoubleSide,
    sheen: f.sheen, sheenRoughness: 0.75, sheenColor: c.clone().lerp(WHITE, 0.35),
    bumpMap: tex(f.bump, f.rep), bumpScale: f.bs, clearcoat: f.cc || 0, clearcoatRoughness: 0.6
  });
  if (f.map) m.map = tex(f.map, f.rep / 8, true);
  if (pat) { // tile the uploaded pattern; garment UVs are in metres
    const t = pat.clone(); t.wrapS = t.wrapT = THREE.RepeatWrapping; const s = 100 / Math.min(80, Math.max(2, +PATTERN.patternCm || 12));
    const cm = Math.min(80, Math.max(2, +PATTERN.patternCm || 12));
    t.repeat.set(s, s); t.offset.set(-(PATTERN.px || 0) / cm, -(PATTERN.py || 0) / cm); t.rotation = (PATTERN.pr || 0) * Math.PI / 180; t.needsUpdate = true; m.map = t; m.color = WHITE.clone(); m.sheenColor = new THREE.Color(0.25, 0.25, 0.25);
  }
  Object.assign(m, extra);
  return m;
}

/* ---------- figures ----------
   FIG is the model the current body / garment is built for. Women are built in the same space with
   narrower shoulders, a waist and wider hips, then the whole figure is scaled to 0.95. */
export const FIGURES = [['man', 'Man'], ['woman', 'Woman'], ['hijab', 'Woman, hijab']];
// the hijab drape's outline (y, half-width, half-depth); tops worn with it stay inside
const DRAPE = [[1.6, 0.082, 0.092], [1.55, 0.09, 0.1], [1.52, 0.104, 0.104], [1.485, 0.152, 0.12], [1.455, 0.204, 0.137], [1.42, 0.236, 0.153], [1.37, 0.25, 0.166], [1.3, 0.254, 0.174], [1.2, 0.252, 0.178]];
const drapeAt = (y, k) => { for (let i = 0; i < DRAPE.length - 1; i++) { const a = DRAPE[i], b = DRAPE[i + 1]; if (y <= a[0] && y >= b[0]) return a[k] + (b[k] - a[k]) * (a[0] - y) / (a[0] - b[0]); } return y > 1.6 ? 9 : DRAPE[DRAPE.length - 1][k]; };
export const HIJAB = [['Sand', '#cdb9a0'], ['Dusty rose', '#bf9590'], ['Sage', '#8e9c84'], ['Navy', '#2b3446'], ['Black', '#1d1d1f'], ['Ivory', '#ece7dc']];
const FIGS = {
  man: { female: false, hijab: false, scale: 1, armDx: 0, legDx: 0, legK: 1, topK: 1, hipK: 1 },
  woman: { female: true, hijab: false, scale: 0.95, armDx: -0.014, legDx: 0.006, legK: 1.04, topK: 0.93, hipK: 1.06 },
  hijab: { female: true, hijab: true, scale: 0.95, armDx: -0.014, legDx: 0.006, legK: 1.04, topK: 0.93, hipK: 1.06 }
};
let FIG = FIGS.man;
const figOf = f => FIGS[f] || FIGS.man;

/* ---------- body ---------- */
const ARM = [V(0.176, 1.383, 0), V(0.222, 1.115, -0.015), V(0.258, 0.86, 0.01)];
const LEG = [V(0.09, 0.97, 0), V(0.112, 0.50, 0.012), V(0.128, 0.085, -0.01)];
const mirror = p => p.map(v => V(-v.x, v.y, v.z));
const armOf = () => ARM.map(v => V(v.x + FIG.armDx, v.y, v.z));
const legOf = () => LEG.map((v, i) => V(v.x + FIG.legDx * (i ? 1.4 : 1), v.y, v.z));
const TORSO_F = byY(0.83, 1.48, [[0.83, 0.07, 0.06], [0.88, 0.178, 0.116], [0.94, 0.192, 0.122], [1.02, 0.168, 0.108], [1.12, 0.128, 0.09], [1.2, 0.14, 0.1], [1.29, 0.15, 0.108], [1.37, 0.163, 0.1], [1.42, 0.146, 0.082], [1.46, 0.07, 0.058], [1.48, 0.048, 0.048]]);
const TORSO = byY(0.83, 1.48, [[0.83, 0.07, 0.06], [0.88, 0.165, 0.11], [0.95, 0.178, 0.115], [1.04, 0.152, 0.1], [1.10, 0.142, 0.095], [1.20, 0.155, 0.105], [1.29, 0.168, 0.115], [1.37, 0.178, 0.105], [1.42, 0.158, 0.085], [1.46, 0.075, 0.06], [1.48, 0.05, 0.05]]);
const ARMP = [[0, 0.05, 0.052], [0.15, 0.048, 0.05], [0.42, 0.039, 0.042], [0.53, 0.035, 0.037], [0.66, 0.039, 0.037], [0.9, 0.028, 0.023], [1, 0.025, 0.02]];
const LEGP = [[0, 0.1, 0.1], [0.12, 0.088, 0.092], [0.3, 0.078, 0.083], [0.5, 0.055, 0.058], [0.62, 0.058, 0.063], [0.85, 0.042, 0.043], [1, 0.033, 0.035]];

function footShape(scale = 1, toe = 0.215, heel = -0.065, w = 0.05) {
  const s = new THREE.Shape(), m = (x, z) => [x * scale, -z * scale];
  s.moveTo(...m(0, heel));
  s.bezierCurveTo(...m(w * 0.9, heel), ...m(w * 0.92, heel + 0.03), ...m(w * 0.9, -0.01));
  s.bezierCurveTo(...m(w * 0.92, 0.05), ...m(w * 1.04, 0.09), ...m(w * 1.0, 0.12));
  s.bezierCurveTo(...m(w * 1.0, toe - 0.02), ...m(w * 0.4, toe), ...m(-w * 0.15, toe - 0.004));
  s.bezierCurveTo(...m(-w * 0.8, toe - 0.01), ...m(-w * 0.92, toe - 0.05), ...m(-w * 0.9, 0.1));
  s.bezierCurveTo(...m(-w * 0.85, 0.05), ...m(-w * 0.82, 0.0), ...m(-w * 0.8, -0.02));
  s.bezierCurveTo(...m(-w * 0.82, heel + 0.03), ...m(-w * 0.8, heel), ...m(0, heel));
  return s;
}
function extrudeUp(shape, depth, bt, bs, segs = 5) {
  const g = new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: true, bevelThickness: bt, bevelSize: bs, bevelSegments: segs, curveSegments: 28 });
  g.rotateX(-Math.PI / 2); g.translate(0, bt, 0);
  return g;
}
// shape the top of a foot/shoe: lower toward the toe, optional extra height at the heel
function sculpt(g, base, toeLow, heelUp = 1, heelZ = 0) {
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const y = p.getY(i), z = p.getZ(i);
    if (y > base) {
      const k = (1 - (1 - toeLow) * sstep(0.02, 0.2, z)) * (1 + (heelUp - 1) * (1 - sstep(heelZ - 0.03, heelZ + 0.05, z)));
      p.setY(i, base + (y - base) * k);
    }
  }
  g.computeVertexNormals(); return g;
}

export const SKIN = [['Light', '#e6bfa0'], ['Medium', '#c48b66'], ['Tan', '#a26c49'], ['Deep', '#6b432c']];

export function buildBody(skinHex, fig = 'man', hijabHex = HIJAB[0][1]) {
  FIG = figOf(fig);
  try { const g = body(skinHex, hijabHex); g.scale.setScalar(FIG.scale); return g; } finally { FIG = FIGS.man; }
}
function body(skinHex, hijabHex) {
  const grp = new THREE.Group();
  const skin = new THREE.MeshPhysicalMaterial({ color: skinHex, roughness: 0.55, sheen: 0.35, sheenRoughness: 0.6, sheenColor: new THREE.Color(skinHex).lerp(new THREE.Color('#ffd9c4'), 0.5), bumpMap: tex('grain', 60), bumpScale: 0.15 });
  const skinDark = skin.clone(); skinDark.color = new THREE.Color(skinHex).multiplyScalar(0.72);
  const lipM = skin.clone(); lipM.color = new THREE.Color(skinHex).lerp(new THREE.Color('#9a4a42'), 0.2);
  const hairM = new THREE.MeshStandardMaterial({ color: '#17110e', roughness: 0.65, bumpMap: tex('hair', 10), bumpScale: 2 });
  const add = (g, m = skin, name) => { const mesh = new THREE.Mesh(g, m); mesh.castShadow = mesh.receiveShadow = true; if (name) mesh.name = name; grp.add(mesh); return mesh; };
  add(tube({ path: [V(0, 0.83, 0), V(0, 1.48, -0.01)], prof: FIG.female ? TORSO_F : TORSO, n: 2.3, rings: 70 }));
  if (FIG.female) for (const s of [1, -1]) { const b = add(ellipsoid(0.05, 0.048, 0.045)); b.position.set(0.056 * s, 1.268, 0.068); b.rotation.z = 0.25 * s; }
  for (const s of [1, -1]) {
    add(ellipsoid(0.046 * (FIG.female ? 0.88 : 1), 0.046, 0.047 * (FIG.female ? 0.9 : 1)).translate((0.178 + FIG.armDx) * s, 1.382, -0.004));
    const A = armOf(), arm = s > 0 ? A : mirror(A);
    add(tube({ path: arm, prof: FIG.female ? ARMP.map(([t, a, b]) => [t, a * 0.88, b * 0.88]) : ARMP, rings: 60, seg: 32 }));
    const w = arm[2];
    add(tube({ path: [w.clone().add(V(0, 0.01, 0)), w.clone().add(V(0.006 * s, -0.05, 0.008)), w.clone().add(V(0.012 * s, -0.105, 0.014))], prof: [[0, 0.018, 0.028], [0.3, 0.02, 0.043], [0.75, 0.016, 0.038], [0.95, 0.009, 0.022], [1, 0.002, 0.004]], seg: 28, rings: 24 }));
    add(tube({ path: [w.clone().add(V(-0.004 * s, -0.015, 0.025)), w.clone().add(V(-0.008 * s, -0.045, 0.04)), w.clone().add(V(-0.008 * s, -0.07, 0.045))], prof: [[0, 0.012, 0.012], [0.7, 0.009, 0.009], [1, 0.002, 0.002]], seg: 16, rings: 12 }));
    const L2 = legOf(), leg = s > 0 ? L2 : mirror(L2);
    add(tube({ path: leg, prof: FIG.female ? LEGP.map(([t, a, b]) => [t, a * (t < 0.4 ? 1.05 : 0.95), b * (t < 0.4 ? 1.03 : 0.95)]) : LEGP, rings: 70, seg: 36 }));
    const foot = add(sculpt(extrudeUp(footShape(0.93), 0.018, 0.026, 0.016), 0.02, 0.4), skin, 'foot');
    foot.position.set((0.128 + FIG.legDx * 1.4) * s, 0, -0.01); if (FIG.female) foot.scale.set(0.92, 0.92, 0.92); foot.rotation.y = 0.1 * s; if (s < 0) foot.scale.x = -1;
  }
  add(tube({ path: [V(0, 1.455, -0.012), V(0, 1.565, 0)], prof: [[0, 0.058, 0.054], [0.5, 0.052, 0.05], [1, 0.05, 0.05]], seg: 32, rings: 12 }));
  add(tube({ path: [V(0, 1.53, 0.012), V(0, 1.672, -0.005)], prof: byY(1.53, 1.672, [[1.53, 0.03, 0.035], [1.536, 0.048, 0.062], [1.552, 0.058, 0.078], [1.585, 0.068, 0.086], [1.615, 0.074, 0.088], [1.645, 0.077, 0.09], [1.672, 0.078, 0.093]]), seg: 48, rings: 30 }));
  add(ellipsoid(0.079, 0.093, 0.098).translate(0, 1.662, -0.012));
  const nose = add(ellipsoid(0.0095, 0.019, 0.013)); nose.position.set(0, 1.621, 0.083); nose.rotation.x = -0.35;
  for (const s of [1, -1]) { const e = add(ellipsoid(0.009, 0.026, 0.017)); e.position.set(0.079 * s, 1.638, -0.014); }
  const brow = add(ellipsoid(0.056, 0.014, 0.018)); brow.position.set(0, 1.662, 0.07);
  const lips = add(ellipsoid(0.02, 0.007, 0.01), lipM); lips.position.set(0, 1.579, 0.077);

  if (FIG.hijab) { hijab(grp, hijabHex); return grp; }
  const hair = add(ellipsoid(0.0855, 0.103, 0.106, { t0: 0, tl: 1.86 }), hairM, 'hair');
  hair.position.set(0, 1.666, -0.014); hair.rotation.x = -0.42;
  const top = add(ellipsoid(0.082, 0.045, 0.095), hairM, 'hairtop'); top.position.set(0, 1.722, -0.008); top.rotation.x = 0.12;
  if (FIG.female) { // hair pulled back into a low bun
    const bun = add(ellipsoid(0.04, 0.036, 0.034), hairM, 'hairtop'); bun.position.set(0, 1.635, -0.118);
    const back = add(ellipsoid(0.083, 0.085, 0.07), hairM, 'hair'); back.position.set(0, 1.66, -0.05);
  }
  return grp;
}

/* ---------- hijab: a wrap around the head with an opening for the face, and a drape over the shoulders ---------- */
function hijab(grp, hex) {
  const m = fabric(hex, 'jersey'), edgeM = fabric(new THREE.Color(hex).multiplyScalar(0.9).getStyle(), 'jersey');
  const add = (g, mat = m) => { const x = new THREE.Mesh(g, mat); x.castShadow = x.receiveShadow = true; x.name = 'hijab'; grp.add(x); return x; };
  // head wrap: an ellipsoid just outside the hair line, minus a face-shaped opening at the front
  const cx = 0, cy = 1.664, cz = -0.012, RX = 0.094, RY = 0.11, RZ = 0.112, fy = 1.612, fw = 0.057, fh = 0.08;
  // fabric inside the face outline is tucked back behind the face, so the opening has a smooth edge
  const seg = 120, rings = 80, pos = [], idx = [];
  for (let i = 0; i <= rings; i++) for (let j = 0; j <= seg; j++) {
    const ph = Math.PI * i / rings, th = 2 * Math.PI * j / seg;
    const y = cy + RY * Math.cos(ph), wide = 1 + 0.4 * Math.max(0, -Math.cos(ph)) ** 2;   // fuller under the jaw
    const x = cx + RX * wide * Math.sin(ph) * Math.cos(th); let z = cz + RZ * wide * Math.sin(ph) * Math.sin(th);
    const e = (x / fw) ** 2 + ((y - fy) / fh) ** 2;
    if (z > 0.0 && e < 1.0) z = cz + (z - cz) * (0.15 + 0.85 * sstep(0.75, 1.0, e));
    pos.push(x, y, z);
  }
  for (let i = 0; i < rings; i++) for (let j = 0; j < seg; j++) { const a = i * (seg + 1) + j, b = a + seg + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  const hg = new THREE.BufferGeometry(); hg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  hg.setAttribute('uv', new THREE.Float32BufferAttribute(pos.map((v, k) => v * 3).filter((_, k) => k % 3 !== 2), 2));
  hg.setIndex(idx); hg.computeVertexNormals(); add(hg);
  // soft rolled edge around the face
  const ring = [];
  for (let k = 0; k <= 80; k++) {
    const a = -Math.PI / 2 + k / 80 * Math.PI * 2, x = Math.cos(a) * fw, y = fy + Math.sin(a) * fh;
    const c = (y - cy) / RY, wide = 1 + 0.4 * Math.max(0, -c) ** 2, u = 1 - ((x - cx) / (RX * wide)) ** 2 - c * c;
    if (u <= 0.02 || y < 1.552) continue;
    ring.push(V(x, y, cz + RZ * wide * Math.sqrt(u) - 0.002));
  }
  add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(ring), 120, 0.0058, 8), edgeM);
  // drape: falls from under the chin over the shoulders; longer at the front and back, shorter over the arms
  const rows = DRAPE;
  const R = (y, k) => { for (let i = 0; i < rows.length - 1; i++) { const [y0, ...a0] = rows[i], [y1, ...a1] = rows[i + 1]; if (y <= y0 && y >= y1) { const u = (y0 - y) / (y0 - y1); return a0[k] + (a1[k] - a0[k]) * u; } } return rows[rows.length - 1][k + 1]; };
  const hemY = th => 1.228 + 0.15 * Math.abs(Math.cos(th)) ** 1.6 - 0.025 * Math.max(0, Math.sin(th));
  const sg = 96, rg = 44, dpos = [], duv = [], didx = [];
  for (let i = 0; i <= rg; i++) for (let j = 0; j <= sg; j++) {
    const t = i / rg, th = j / sg * Math.PI * 2, top = 1.6 - 0.05 * Math.max(0, Math.sin(th)) ** 2, y = top + (hemY(th) - top) * t;
    const ca = Math.cos(th), sa = Math.sin(th), cxv = Math.sign(ca) * Math.abs(ca) ** (2 / 2.2), szv = Math.sign(sa) * Math.abs(sa) ** (2 / 2.2);
    const f = 1 + (0.012 * Math.sin(th * 7 + t * 3) + 0.008 * Math.sin(th * 13 + 1.7)) * sstep(0.35, 1, t);
    dpos.push(R(y, 0) * cxv * f, y, -0.006 + R(y, 1) * szv * f); duv.push(th * 0.25, t * 0.4);
  }
  for (let i = 0; i < rg; i++) for (let j = 0; j < sg; j++) { const a2 = i * (sg + 1) + j, b2 = a2 + sg + 1; didx.push(a2, a2 + 1, b2, b2, a2 + 1, b2 + 1); }
  const dg = new THREE.BufferGeometry(); dg.setAttribute('position', new THREE.Float32BufferAttribute(dpos, 3)); dg.setAttribute('uv', new THREE.Float32BufferAttribute(duv, 2)); dg.setIndex(didx); dg.computeVertexNormals();
  add(dg);
  const hem = []; for (let j = 0; j < sg; j++) { const k = (rg * (sg + 1) + j) * 3; hem.push(V(dpos[k], dpos[k + 1], dpos[k + 2])); }
  add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(hem, true), 128, 0.0035, 6, true), edgeM);
  // a few soft folds on the wrap
  const hp = hg.attributes.position;
  for (let k = 0; k < hp.count; k++) { const x = hp.getX(k), y = hp.getY(k), z = hp.getZ(k), th = Math.atan2(z - cz, x); const d = 0.0025 * Math.sin(th * 6 + y * 40) * sstep(1.72, 1.6, y) * (z < 0.03 ? 1 : 0.3); hp.setXYZ(k, x + Math.cos(th) * d, y, z + Math.sin(th) * d); }
  hg.computeVertexNormals();
}

/* ---------- uploaded images (graphics) ---------- */
let imageFor = () => null;            // id -> loaded HTMLImageElement, set by the page
export function setImageResolver(fn) { imageFor = fn; }
const imgTex = new Map();
function texFor(id) {
  const img = imageFor(id); if (!img) return null;
  if (!imgTex.has(id)) { const t = new THREE.Texture(img); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; t.needsUpdate = true; imgTex.set(id, t); }
  return imgTex.get(id);
}

/* ---------- fit ----------
   fit presets scale the garment around the body. chestCm / lengthCm (size M, laid flat) override them.
   1.0 = the relaxed boxy cut the models were built with (about 56 cm pit to pit, 70 cm long). */
export const FITS = { slim: [0.9, 0.97], regular: [0.95, 1], relaxed: [1, 1], oversized: [1.09, 1.05] };
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export function fitOf(p) {
  const f = FITS[(p && p.fit) || 'relaxed'] || FITS.relaxed;
  const w = p && +p.chestCm ? +p.chestCm / 56 : f[0], l = p && +p.lengthCm ? +p.lengthCm / 70 : f[1];
  return { w: clamp(w, 0.9, 1.3), l: clamp(l, 0.85, 1.25) };
}

/* ---------- garments ---------- */
const decalCache = {};
function graphicDecal() {
  if (decalCache.g) return decalCache.g;
  const cv = document.createElement('canvas'); cv.width = cv.height = 512; const c = cv.getContext('2d');
  c.fillStyle = '#efe4cf'; c.beginPath(); c.arc(256, 210, 130, 0, Math.PI * 2); c.fill();
  c.fillStyle = '#d9a21f'; c.beginPath(); c.arc(256, 210, 100, Math.PI, 0); c.fill();
  c.strokeStyle = '#efe4cf'; c.lineWidth = 10; for (let i = 0; i < 4; i++) { c.beginPath(); c.moveTo(120, 230 + i * 26); c.lineTo(392, 230 + i * 26); c.stroke(); }
  c.fillStyle = '#efe4cf'; c.font = '700 84px Unbounded, Arial Black, sans-serif'; c.textAlign = 'center'; c.fillText('PASAR', 256, 440);
  c.font = '500 28px DM Sans, Arial, sans-serif'; c.fillText('KUALA LUMPUR · EST. 2026', 256, 486);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return (decalCache.g = t);
}

function motifTex(kind, color) {
  const key = kind + color; if (decalCache[key]) return decalCache[key];
  const cv = document.createElement('canvas'), c = cv.getContext('2d');
  if (kind === 'rebung' || kind === 'tumpal') { // row of bamboo-shoot triangles in songket gold
    cv.width = 512; cv.height = 64; c.strokeStyle = color; c.fillStyle = color; c.lineWidth = 3;
    for (let i = 0; i < 8; i++) {
      const x = i * 64;
      c.beginPath(); c.moveTo(x + 6, 54); c.lineTo(x + 32, 6); c.lineTo(x + 58, 54); c.closePath(); c.stroke();
      c.beginPath(); c.moveTo(x + 20, 54); c.lineTo(x + 32, 28); c.lineTo(x + 44, 54); c.closePath(); c.fill();
    }
    c.fillRect(0, 56, 512, 3);
  } else { // pasar malam: tiny lanterns and stars, tone on tone
    cv.width = cv.height = 128; c.fillStyle = color;
    const lantern = (x, y) => { c.beginPath(); c.ellipse(x, y, 7, 9, 0, 0, Math.PI * 2); c.fill(); c.fillRect(x - 1, y - 15, 2, 6); };
    const star = (x, y, r) => { c.beginPath(); for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4, rr = k % 2 ? r * 0.4 : r; c.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); } c.fill(); };
    lantern(30, 36); lantern(94, 100); star(96, 30, 7); star(28, 96, 6); star(64, 66, 4);
  }
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4;
  return (decalCache[key] = t);
}
// xf (optional) places an image of size w x h (m) inside a decal patch of size W x H, rotated by rot (radians);
// anything outside the image is clipped, so the patch can be bigger than the picture.
function decalMat(map, xf) {
  const m = new THREE.MeshStandardMaterial({ map, transparent: true, roughness: 0.7, alphaTest: 0.05, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2 });
  if (xf) {
    const t = map.clone(); t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.center.set(0.5, 0.5);
    t.rotation = xf.rot || 0; t.repeat.set(xf.W / xf.w * (xf.flipU ? -1 : 1), xf.H / xf.h * (xf.flipV ? -1 : 1)); t.needsUpdate = true; m.map = t;
    m.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', '#ifdef USE_MAP\n if (vMapUv.x < 0.0 || vMapUv.x > 1.0 || vMapUv.y < 0.0 || vMapUv.y > 1.0) discard;\n#endif\n#include <map_fragment>'); };
  }
  return m;
}
// size of the patch a graphic needs (rotated pictures need a bigger patch), and its material
function placed(gr) {
  const tx = texFor(gr.img); if (!tx) return null;
  const img = tx.image, w = clamp((+gr.widthCm || 24) / 100, 0.02, 0.6), h = w * (img.naturalHeight || img.height) / (img.naturalWidth || img.width);
  const rot = (+gr.rot || 0) * Math.PI / 180, c = Math.abs(Math.cos(rot)), sn = Math.abs(Math.sin(rot));
  const W = w * c + h * sn, H = w * sn + h * c;
  return { tx, w, h, W, H, rot, x: (+gr.x || 0) / 100, mat: flip => decalMat(tx, { w, h, W, H, rot, ...flip }) };
}
const SH = (p, k, d = 1) => { const v = p && p.shape && +p.shape[k]; return v ? v : d; };
const DT = (p, k) => p && p.details ? p.details[k] : undefined;

const sleevePath = (s, len) => {
  const A = armOf(), a = s > 0 ? A : mirror(A);
  // short sleeves start up at the shoulder seam and angle out from the arm, like a real tee
  if (len === 'short') return [V((0.16 + FIG.armDx) * s, 1.418, -0.003), V((0.205 + FIG.armDx) * s, 1.335, -0.005), V((0.238 + FIG.armDx) * s, 1.25, -0.008)];
  const st = V((0.152 + FIG.armDx) * s, 1.392, -0.002);   // long sleeves follow the arm
  return [st, a[1].clone().add(V(0.004 * s, 0, 0)), a[2].clone().add(V(0.004 * s, 0.012, 0))];
};
const LEGPATH = s => { const L2 = legOf(), l = s > 0 ? L2 : mirror(L2); return [V((0.093 + FIG.legDx) * s, 0.985, 0), l[1], l[2].clone().add(V(0, 0.022, 0.003))]; };   // hem sits on top of the shoe, not inside it

function tops(style, color, kind, product) {
  const g = new THREE.Group(), coach = style === 'coach';
  const m = fabric(color, kind, coach ? { side: THREE.FrontSide } : {});
  const lining = coach ? fabric((product && product.lining) || '#4a4a48', 'satin', { side: THREE.BackSide }) : null;
  // the lining is a child of each outer piece, so it moves with it (sleeve heads, collars)
  const add = geo => { const x = new THREE.Mesh(geo, m); x.castShadow = x.receiveShadow = true; g.add(x); if (lining && geo.type !== 'TorusGeometry') x.add(new THREE.Mesh(geo, lining)); return x; };
  const hood = style === 'hoodie' || coach, ls = style === 'longsleeve' || style === 'lstee';
  let yb = coach ? 0.8 : hood ? 0.82 : 0.845; const yt = hood ? 1.494 : 1.486;
  let rows = coach
    ? [[0.8, 0.21, 0.146], [0.84, 0.226, 0.158], [1.1, 0.224, 0.156], [1.28, 0.226, 0.156], [1.36, 0.238, 0.146], [1.40, 0.238, 0.136], [1.445, 0.206, 0.118], [1.474, 0.142, 0.098], [1.494, 0.094, 0.084]]
    : hood
    ? [[0.82, 0.196, 0.132], [0.862, 0.222, 0.152], [1.1, 0.218, 0.15], [1.28, 0.222, 0.15], [1.36, 0.234, 0.142], [1.40, 0.234, 0.132], [1.445, 0.204, 0.116], [1.474, 0.14, 0.096], [1.494, 0.092, 0.082]]
    : ls
      ? [[0.845, 0.203, 0.144], [0.95, 0.202, 0.142], [1.1, 0.19, 0.128], [1.28, 0.198, 0.132], [1.35, 0.214, 0.128], [1.405, 0.218, 0.12], [1.425, 0.21, 0.113], [1.445, 0.184, 0.103], [1.462, 0.152, 0.093], [1.476, 0.115, 0.082], [1.486, 0.082, 0.07]]
      : [[0.845, 0.212, 0.148], [0.95, 0.211, 0.147], [1.1, 0.203, 0.136], [1.28, 0.207, 0.138], [1.35, 0.222, 0.132], [1.405, 0.226, 0.124], [1.425, 0.218, 0.116], [1.445, 0.19, 0.106], [1.462, 0.156, 0.096], [1.476, 0.118, 0.084], [1.486, 0.083, 0.071]];
  const fit = fitOf(product);
  if (FIG.female) rows = rows.map(([y, rx, rz]) => [y, rx * (1 + (FIG.topK - 1) * sstep(1.22, 1.36, y)) * (1 + 0.07 * (1 - sstep(0.95, 1.1, y))), rz + 0.01 * Math.exp(-(((y - 1.26) / 0.07) ** 2))]);
  rows = rows.map(([y, rx, rz]) => {
    const k0 = y < 1.4 ? fit.w : fit.w + (1 - fit.w) * sstep(1.4, yt, y), k = Math.max(k0, 0.98 * sstep(1.26, 1.33, y));   // slim fits never get tighter than the shoulders
    const y2 = y < 1.36 ? yt - (yt - y) * fit.l : y;
    return [y2, rx * k, rz * (1 + (k - 1) * 0.75)];
  });
  if (FIG.hijab) rows = rows.map(([y, rx, rz]) => y < 1.24 ? [y, rx, rz] : [y, Math.min(rx, drapeAt(y, 1) - 0.014), Math.min(rz, drapeAt(y, 2) - 0.014)]);
  yb = rows[0][0];
  const tPath = [V(0, yb, 0), V(0, yt, -0.01)], tProf = byY(yb, yt, rows);
  const drape = (t, a) => {
    const lower = 1 - sstep(0.25, 0.72, t);
    let v = lower * (0.0032 * (1 + Math.sin(a * 7 + 1.3)) + 0.0016 * (1 + Math.sin(a * 13 + 0.4 + t * 3)));
    v += 0.0018 * Math.sin(t * 40 + a * 2) * sstep(0.55, 0.8, t) * Math.abs(Math.cos(a)); // underarm pull
    if (hood && t < 0.065) v = -0.004 + 0.0012 * Math.sin(a * 140);
    if (coach) v = v * 1.4 + 0.0025 * Math.sin(t * 22 + a * 3) * sstep(0.1, 0.6, t);
    return v;
  };
  add(tube({ path: tPath, prof: tProf, n: 2.2, rings: 80, seg: 64, fold: drape }));
  if (!hood) add(hemRing(tPath, 0.004, rows[0][1] + 0.001, rows[0][2] + 0.001, 0.0035));
  add(hemRing(tPath, 0.985, rows[rows.length - 1][1] - 0.002, rows[rows.length - 1][2] - 0.002, hood ? 0.012 : 0.0065));
  const long = hood || ls;
  const sleeve = s => {
    const sp0 = sleevePath(s, long ? 'long' : 'short'), kL = clamp(SH(product, 'sleeveLen'), 0.5, long ? 1.05 : 1.8);
    const sp = sp0.map(p => sp0[0].clone().lerp(p, kL));   // longer / shorter sleeve along its own direction
    const sProf = (hood ? [[0, 0.08, 0.084], [0.2, 0.084, 0.084], [0.5, 0.07, 0.07], [0.9, 0.06, 0.058], [1, 0.05, 0.048]]
      : ls ? [[0, 0.072, 0.076], [0.2, 0.074, 0.074], [0.5, 0.06, 0.062], [0.92, 0.05, 0.048], [1, 0.044, 0.041]]
        : [[0, 0.058, 0.062], [0.3, 0.07, 0.071], [0.8, 0.075, 0.072], [1, 0.079, 0.074]]).map(([t, a, b]) => [t, Math.max(a * fit.w, t < 0.5 ? 0.058 : 0.04), Math.max(b * fit.w, t < 0.5 ? 0.056 : 0.038)])
      .map(([t, a, b]) => { const k = 1 + (clamp(SH(product, 'sleeveW'), 0.75, 1.5) - 1) * sstep(0, 0.4, t); return [t, a * k, b * k]; })
      .map(([t, a, b]) => FIG.hijab && t < 0.3 ? [t, Math.min(a, 0.058 + t * 0.05), Math.min(b, 0.058 + t * 0.05)] : [t, a, b]);
    const sf = long
      ? (t, a) => 0.003 * Math.exp(-(((t - 0.53) / 0.1) ** 2)) * (1 + Math.sin(t * 90 + a * 2 + Math.sin(a * 3 + t * 20))) + 0.004 * sstep(0.78, 1, t) * Math.sin(t * 150 + Math.sin(a * 3) * 2) + 0.002 * Math.sin(a * 5 + t * 9)
      : (t, a) => 0.0022 * (1 + Math.sin(a * 5 + 0.7 + t * 2)) * t;
    return { sp, sProf, sf };
  };
  for (const s of [1, -1]) {
    const { sp, sProf, sf } = sleeve(s);
    add(tube({ path: sp, prof: sProf, rings: long ? 70 : 24, seg: 40, fold: sf }));
    // sleeve head: closes the top of the sleeve so no shoulder shows through the seam
    const h0 = sProf[0], cap = add(ellipsoid(h0[1] * 1.01, 0.04, h0[2] * 1.01)); cap.position.copy(sp[0]).add(V(-0.004 * s, 0.004, 0));
    const e = sProf[sProf.length - 1];
    if (long) add(tube({ path: [sp[2].clone().add(V(0.003 * s, 0.04, -0.002)), sp[2].clone().add(V(0.004 * s, -0.012, 0.001))], prof: [[0, e[1] - 0.004, e[2] - 0.004], [1, e[1] - 0.008, e[2] - 0.008]], seg: 36, rings: 10, fold: hood ? (t, a) => 0.0011 * Math.sin(a * 70) : null }));
    add(hemRing(sp, 0.995, e[1], e[2], 0.0045));
  }
  if (coach) {
    const col = add(new THREE.TorusGeometry(0.1, 0.02, 14, 64)); col.rotation.x = Math.PI / 2 + 0.25; col.scale.set(1.04, 0.95, 0.55); col.position.set(0, 1.488, -0.006);
    const dark = fabric(new THREE.Color(color).multiplyScalar(0.8).getStyle(), kind);
    const plk = new THREE.Mesh(tube({ path: tPath, prof: tProf, t0: 0.02, t1: 0.95, a0: Math.PI / 2 - 0.05, a1: Math.PI / 2 + 0.05, off: 0.006, n: 2.2, rings: 60, seg: 4, fold: drape }), dark);
    plk.castShadow = true; g.add(plk);
    const snapM = fabric(/^#[0-9a-f]{6}$/i.test(DT(product, 'buttonColor') || '') ? DT(product, 'buttonColor') : '#b9b3a6', 'leather', { metalness: 0.8, roughness: 0.3 });
    const curve = makeCurve(tPath);
    const nS = clamp(Math.round(+DT(product, 'buttonCount') || 5), 2, 8);
    for (let i = 0; i < nS; i++) {
      const t = 0.12 + i * (0.72 / (nS - 1)), c = curve.getPointAt(t), rz = herm(tProf, t, 2) + 0.006 + drape(t, Math.PI / 2) + 0.004;
      const sn = new THREE.Mesh(new THREE.CylinderGeometry(0.0065, 0.0065, 0.004, 20), snapM); sn.rotation.x = Math.PI / 2; sn.position.set(c.x, c.y, c.z + rz); g.add(sn);
    }
  } else if (hood) {
    if (!FIG.hijab) {
      const hb = add(ellipsoid(0.125, 0.07, 0.075)); hb.position.set(0, 1.45, -0.125); hb.rotation.x = -0.35;
      const rim = add(new THREE.TorusGeometry(0.098, 0.026, 16, 60)); rim.rotation.x = Math.PI / 2 + 0.12; rim.scale.set(1, 0.85, 1); rim.position.set(0, 1.482, -0.018);
    }
    { const pk = new THREE.Mesh(tube({ path: tPath, prof: tProf, t0: 0.12, t1: 0.36, a0: Math.PI / 2 - 0.75, a1: Math.PI / 2 + 0.75, off: 0.006, n: 2.2, rings: 20, seg: 30, fold: drape }), fabric(new THREE.Color(color).multiplyScalar(0.9).getStyle(), kind)); pk.castShadow = true; g.add(pk); }
    const cord = fabric('#efefea', 'twill');
    for (const s of [1, -1]) {
      const c = new THREE.Mesh(tube({ path: [V(0.03 * s, 1.47, 0.084), V(0.034 * s, 1.41, 0.136), V(0.037 * s, 1.3, 0.152)], prof: [[0, 0.0035, 0.0035], [1, 0.0035, 0.0035]], seg: 10, rings: 20 }), cord);
      c.castShadow = true; g.add(c);
      const tip = new THREE.Mesh(new THREE.CylinderGeometry(0.0045, 0.0045, 0.022, 12), fabric('#c9c9c4', 'leather')); tip.position.set(0.037 * s, 1.29, 0.152); g.add(tip);
    }
  }
  // graphics: x = cm to the right as you look at that face, y = cm down from the collar (or the shoulder seam on sleeves)
  for (const gr of (product && product.graphics) || []) {
    const P = placed(gr); if (!P) continue;
    const place = gr.place || 'front';
    if (place.endsWith('sleeve')) {
      const s = place === 'left-sleeve' ? 1 : -1, { sp, sProf, sf } = sleeve(s);
      const len = makeCurve(sp).getLength(), yS = gr.y != null && gr.y !== '' ? +gr.y / 100 : len * (long ? 0.25 : 0.5);
      const tc = clamp(yS / len, 0.03, 0.97), th = P.H / 2 / len;
      const out = s > 0 ? 0 : Math.PI, r = herm(sProf, tc, 2), ac = out - P.x / r, ha = Math.min(P.W / 2 / r, 2.6);
      g.add(new THREE.Mesh(tube({ path: sp, prof: sProf, t0: Math.max(0.0, tc - th), t1: Math.min(1, tc + th), a0: ac - ha, a1: ac + ha, off: 0.0018, rings: 18, seg: 24, decal: true, fold: (t, a) => Math.max(0, sf(t, a)) }), P.mat({ flipV: true })));
    } else {
      const yc = gr.y != null && gr.y !== '' ? yt - +gr.y / 100 : ({ chest: 1.29, center: 1.15, low: 0.99 }[gr.pos || 'chest'] || 1.29), H = yt - yb;
      const tc = clamp((yc - yb) / H, 0.02, 0.98), th = P.H / 2 / H;
      const base = { front: Math.PI / 2, back: Math.PI * 1.5, 'left-side': 0, 'right-side': Math.PI }[place] ?? Math.PI / 2;
      const side = place.endsWith('side'), rad = herm(tProf, tc, side ? 2 : 1), ac = base - P.x / rad, ha = Math.min(P.W / 2 / rad, 2.8);
      g.add(new THREE.Mesh(tube({ path: tPath, prof: tProf, t0: Math.max(0.0, tc - th), t1: Math.min(0.99, tc + th), a0: ac - ha, a1: ac + ha, off: 0.0016, n: 2.2, rings: 28, seg: 40, decal: true, fold: drape }), P.mat()));
    }
  }
  // details: buttons / placket and chest pocket
  const btn = DT(product, 'buttons');
  if (btn && btn !== 'none' && !coach && !hood) {
    const span = { placket: [0.04, 0.975], henley: [0.7, 0.975], polo: [0.78, 0.975] }[btn] || [0.7, 0.975];
    const dark = fabric(new THREE.Color(color).multiplyScalar(0.88).getStyle(), kind);
    const pl = new THREE.Mesh(tube({ path: tPath, prof: tProf, t0: span[0], t1: span[1], a0: Math.PI / 2 - 0.085, a1: Math.PI / 2 + 0.085, off: 0.0025, n: 2.2, rings: 40, seg: 6, fold: drape }), dark); pl.castShadow = true; g.add(pl);
    const bm = fabric(/^#[0-9a-f]{6}$/i.test(DT(product, 'buttonColor') || '') ? DT(product, 'buttonColor') : '#efece4', 'leather', { roughness: 0.35 });
    const n = clamp(Math.round(+DT(product, 'buttonCount') || (btn === 'placket' ? 6 : btn === 'henley' ? 3 : 2)), 1, 10), curve = makeCurve(tPath);
    for (let i = 0; i < n; i++) {
      const t = span[1] - 0.03 - (span[1] - 0.03 - span[0] - 0.02) * (n > 1 ? i / (n - 1) : 0), c = curve.getPointAt(t), rz = herm(tProf, t, 2) + 0.0035 + drape(t, Math.PI / 2);
      const b = new THREE.Mesh(new THREE.CylinderGeometry(0.0058, 0.0058, 0.0028, 20), bm); b.rotation.x = Math.PI / 2; b.position.set(c.x, c.y, c.z + rz); g.add(b);
    }
    if (btn === 'polo') { const col = add(new THREE.TorusGeometry(0.092, 0.017, 12, 64)); col.rotation.x = Math.PI / 2 + 0.3; col.scale.set(1.05, 0.95, 0.45); col.position.set(0, yt - 0.004, -0.004); }
  }
  if (DT(product, 'pocket') && !(product && product.decal === 'pocket')) {
    const pk = new THREE.Mesh(tube({ path: tPath, prof: tProf, t0: 0.62, t1: 0.74, a0: Math.PI / 2 - 0.78, a1: Math.PI / 2 - 0.36, off: 0.004, n: 2.2, rings: 8, seg: 10, fold: drape }), fabric(new THREE.Color(color).multiplyScalar(0.94).getStyle(), kind));
    pk.castShadow = true; g.add(pk);
  }
  const dec = product && product.decal;
  if (dec === 'rebung') { // one line of bamboo shoots at the hem
    const tx = motifTex('rebung', '#c8a24a').clone(); tx.repeat.set(7, 1); tx.needsUpdate = true;
    g.add(new THREE.Mesh(tube({ path: tPath, prof: tProf, t0: 0.03, t1: 0.075, off: 0.0014, n: 2.2, rings: 6, seg: 96, decal: true, fold: drape }), decalMat(tx)));
  }
  if (dec === 'pocket') { // chest pocket on the wearer's left
    const pk = new THREE.Mesh(tube({ path: tPath, prof: tProf, t0: 0.62, t1: 0.74, a0: Math.PI / 2 - 0.78, a1: Math.PI / 2 - 0.36, off: 0.004, n: 2.2, rings: 8, seg: 10, fold: drape }), fabric(new THREE.Color(color).multiplyScalar(0.94).getStyle(), kind));
    pk.castShadow = true; g.add(pk);
  }
  if (dec === 'malam') { // night-market print, only visible up close
    const tx = motifTex('malam', new THREE.Color(color).lerp(WHITE, 0.085).getStyle()).clone(); tx.repeat.set(16, 11); tx.needsUpdate = true;
    g.add(new THREE.Mesh(tube({ path: tPath, prof: tProf, t0: 0.02, t1: 0.96, off: 0.0012, n: 2.2, rings: 80, seg: 64, decal: true, fold: drape }), decalMat(tx)));
  }
  return g;
}

function bottoms(style, color, kind, product) {
  const fw = clamp(fitOf(product).w, 0.95, 1.3);
  const g = new THREE.Group(), m = fabric(color, kind);
  const seamM = fabric(kind === 'denim' ? '#c49a45' : new THREE.Color(color).multiplyScalar(0.72).getStyle(), 'twill');
  const add = (geo, mat = m) => { const x = new THREE.Mesh(geo, mat); x.castShadow = x.receiveShadow = true; g.add(x); return x; };
  const cPath = [V(0, 0.745, 0), V(0, 1.058, 0)];
  const cProf = byY(0.745, 1.058, [[0.745, 0.01, 0.01], [0.8, 0.03, 0.025], [0.835, 0.16, 0.106], [0.87, 0.19, 0.125], [0.95, 0.193, 0.129], [1.058, 0.168, 0.113]])
    .map(([t, a, b]) => FIG.female ? [t, a * (1 + (FIG.hipK - 1) * (1 - sstep(0.75, 1, t))) * (t > 0.9 ? 0.94 : 1), b * (1 + (FIG.hipK - 1) * 0.6)] : [t, a, b]);
  add(tube({ path: cPath, prof: cProf, n: 2.1, rings: 30, seg: 64 }));
  add(tube({ path: cPath, prof: cProf, t0: 0.875, t1: 1, off: 0.004, n: 2.25, rings: 6, seg: 64 }));
  add(hemRing(cPath, 0.995, 0.172, 0.117, 0.004));
  const P = {
    straight: { prof: [[0, 0.098, 0.104], [0.15, 0.096, 0.103], [0.5, 0.081, 0.086], [0.64, 0.08, 0.085], [0.85, 0.076, 0.079], [1, 0.075, 0.077]], t1: 1, fold: (t, a) => 0.0012 * Math.exp(-(((t - 0.5) / 0.09) ** 2)) * (1 + Math.sin(t * 60 + a * 2)) + 0.004 * sstep(0.84, 1, t) * (1 + Math.sin(t * 55 + a * 2 + Math.sin(a * 3) * 1.5)) + 0.0012 * (1 + Math.sin(t * 34 + a * 2)) * sstep(0.08, 0.2, t) * (1 - sstep(0.2, 0.32, t)) },
    wide: { prof: [[0, 0.098, 0.106], [0.15, 0.094, 0.11], [0.5, 0.106, 0.113], [0.88, 0.118, 0.122], [1, 0.122, 0.127]], t1: 1, fold: (t, a) => 0.008 * sstep(0.25, 1, t) * (Math.sin(a * 6 + t * 2) + 0.5 * Math.sin(a * 11 + 1)) + 0.004 * sstep(0.88, 1, t) * Math.sin(t * 80 + a) },
    relaxed: { prof: [[0, 0.098, 0.106], [0.15, 0.096, 0.108], [0.5, 0.092, 0.098], [0.85, 0.09, 0.095], [1, 0.09, 0.095]], t1: 1, fold: (t, a) => 0.004 * sstep(0.5, 1, t) * (1 + Math.sin(a * 5 + t * 3)) + 0.004 * sstep(0.9, 1, t) * (1 + Math.sin(t * 70 + a * 2)) },
    shorts: { prof: [[0, 0.098, 0.106], [0.15, 0.098, 0.108], [0.42, 0.102, 0.106]], t1: 0.42, fold: (t, a) => 0.004 * sstep(0.15, 0.42, t) * Math.sin(a * 6 + 0.8) }
  }[style];
  const legs = {};
  for (const s of [1, -1]) {
    const lp = LEGPATH(s);
    const legW = clamp(SH(product, 'legW'), 0.8, 1.5), hemW = clamp(SH(product, 'hemW'), 0.7, 1.6);
    const prof = P.prof.map(([t, a, b]) => { const k = (1 + (fw - 1) * sstep(0.12, 0.35, t)) * (t < 0.4 ? FIG.legK : 1) * (1 + (legW - 1) * sstep(0.1, 0.35, t)) * (1 + (hemW - 1) * sstep(0.35, 1, t / P.t1)); return [t, a * k, b * k]; });
    const lg = { path: lp, prof, t1: P.t1, rings: Math.round(80 * P.t1), seg: 44, fold: P.fold };
    add(tube(lg));
    const e = prof[prof.length - 1];
    add(hemRing(lp, P.t1 - 0.004, e[1] + 0.002, e[2] + 0.002, 0.005));
    if (DT(product, 'cuff')) { add(tube({ ...lg, t0: P.t1 - 0.06, t1: P.t1 - 0.002, off: 0.006, rings: 8 })); add(hemRing(lp, P.t1 - 0.06, e[1] + 0.006, e[2] + 0.006, 0.004)); }
    legs[s] = lg;
    if (style === 'relaxed') add(tube({ ...lg, t0: 0.4, t1: 0.64, a0: Math.PI / 2 - 1.0, a1: Math.PI / 2 + 1.0, off: 0.004, rings: 16, seg: 24 }));
    if (style === 'wide') { // cargo pocket + flap on the outer thigh
      const out = s > 0 ? 0 : Math.PI;
      add(tube({ ...lg, t0: 0.34, t1: 0.5, a0: out - 0.6, a1: out + 0.6, off: 0.007, rings: 12, seg: 18 }));
      add(tube({ ...lg, t0: 0.325, t1: 0.36, a0: out - 0.64, a1: out + 0.64, off: 0.011, rings: 4, seg: 18 }));
    }
    if (style === 'straight') { // back pocket
      const cp = { path: cPath, prof: cProf, n: 2.25, rings: 10, seg: 14 };
      add(tube({ ...cp, t0: 0.48, t1: 0.8, a0: (s > 0 ? -Math.PI / 2 + 0.25 : -Math.PI / 2 - 0.95), a1: (s > 0 ? -Math.PI / 2 + 0.95 : -Math.PI / 2 - 0.25), off: 0.003 }));
    }
    // outer side seam, and the inside-leg seam
    const out = s > 0 ? 0 : Math.PI;
    for (const a of [out, out + Math.PI]) add(tube({ ...lg, t0: 0.02, t1: P.t1 - 0.012, a0: a - 0.03, a1: a + 0.03, off: 0.0011, rings: Math.round(60 * P.t1), seg: 2 }), seamM);
    // front pocket opening: a curved stitched edge from the waistband to the side
    const pk = [];
    for (let i = 0; i <= 12; i++) {
      const u = i / 12, t = 0.97 - 0.27 * u, a = Math.PI / 2 - s * (0.75 + 0.7 * Math.sin(u * Math.PI / 2)) * 1;
      const c = makeCurve(cPath).getPointAt(t), rx = herm(cProf, t, 1) + 0.0035, rz = herm(cProf, t, 2) + 0.0035;
      const ca = Math.cos(a), sa = Math.sin(a), cx = Math.sign(ca) * Math.pow(Math.abs(ca), 2 / 2.1), sz = Math.sign(sa) * Math.pow(Math.abs(sa), 2 / 2.1);
      pk.push(V(c.x + cx * rx, c.y, c.z + sz * rz));
    }
    add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pk), 24, 0.0016, 6), seamM);
  }
  // fly: a J of stitching on the front
  const fl = [];
  for (let i = 0; i <= 14; i++) {
    const u = i / 14, y = 1.03 - u * 0.15, x = 0.032 * (u < 0.75 ? 1 : 1 - (u - 0.75) / 0.25 * 0.9);
    const t = (y - 0.745) / (1.058 - 0.745), a = Math.PI / 2 - x / 0.19;
    const rz = herm(cProf, t, 2) + 0.0032, rx = herm(cProf, t, 1) + 0.0032, ca = Math.cos(a), sa = Math.sin(a);
    fl.push(V(Math.sign(ca) * Math.pow(Math.abs(ca), 2 / 2.1) * rx, y, Math.sign(sa) * Math.pow(Math.abs(sa), 2 / 2.1) * rz));
  }
  add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(fl), 24, 0.0014, 6), seamM);
  // belt loops
  for (const a of [Math.PI / 2 - 0.55, Math.PI / 2 + 0.55, -0.15, Math.PI + 0.15, -Math.PI / 2 - 0.5, -Math.PI / 2 + 0.5, -Math.PI / 2]) {
    if (style === 'shorts' && Math.abs(Math.sin(a)) < 0.2) continue;
    const t = 0.94, c = makeCurve(cPath).getPointAt(t), rx = herm(cProf, t, 1) + 0.0075, rz = herm(cProf, t, 2) + 0.0075;
    const lp = add(new THREE.BoxGeometry(0.011, 0.04, 0.004));
    lp.position.set(Math.cos(a) * rx, c.y, Math.sin(a) * rz); lp.rotation.y = Math.PI / 2 - a;
  }
  // graphics: front/back of the seat, or the outer side of a leg. y = cm down from the waistband
  for (const gr of (product && product.graphics) || []) {
    const P = placed(gr); if (!P) continue;
    const place = gr.place || 'front', yc = 1.058 - (gr.y != null && gr.y !== '' ? +gr.y : place.endsWith('leg') ? 30 : 12) / 100;
    if (place.endsWith('leg')) {
      const s = place === 'left-leg' ? 1 : -1, lg = legs[s], L = makeCurve(lg.path), top = lg.path[0].y, bot = lg.path[lg.path.length - 1].y;
      const tc = clamp((top - yc) / (top - bot), 0.02, lg.t1 - 0.02), th = P.H / 2 / L.getLength(), r = herm(lg.prof, tc, 1), out = s > 0 ? 0 : Math.PI, ac = out - P.x / r, ha = Math.min(P.W / 2 / r, 2.6);
      g.add(new THREE.Mesh(tube({ ...lg, t0: Math.max(0, tc - th), t1: Math.min(lg.t1, tc + th), a0: ac - ha, a1: ac + ha, off: 0.0016, rings: 18, seg: 24, decal: true }), P.mat({ flipV: true })));
    } else {
      const H = 1.058 - 0.745, tc = clamp((yc - 0.745) / H, 0.3, 0.98), th = P.H / 2 / H, base = place === 'back' ? Math.PI * 1.5 : Math.PI / 2, rad = herm(cProf, tc, 1), ac = base - P.x / rad, ha = Math.min(P.W / 2 / rad, 2.8);
      g.add(new THREE.Mesh(tube({ path: cPath, prof: cProf, t0: Math.max(0, tc - th), t1: Math.min(1, tc + th), a0: ac - ha, a1: ac + ha, off: 0.0045, n: 2.1, rings: 18, seg: 30, decal: true }), P.mat()));
    }
  }
  return g;
}

/* ---------- shoes ----------
   Built as lofts along the foot (z from heel to toe): every slice is a rounded arch, so the sole, upper,
   toe cap, mudguard and tongue all share one shape and line up. */
function loft(z0, z1, n, slice, { seg = 28, closed = false, a0 = 0, a1 = Math.PI } = {}) {
  const pos = [], idx = [], uv = [];
  for (let i = 0; i <= n; i++) {
    const z = z0 + (z1 - z0) * i / n, S = slice(z);
    for (let j = 0; j <= seg; j++) {
      const t = closed ? j / seg * Math.PI * 2 : a0 + (a1 - a0) * j / seg, c = Math.cos(t), sn = Math.sin(t);
      const ex = 2 / (S.n || 2.6), x = Math.sign(c) * Math.abs(c) ** ex * S.w, h = sn >= 0 ? S.top : S.bot, y = Math.sign(sn) * Math.abs(sn) ** ex * h;
      pos.push(S.cx + x, S.cy + y, z); uv.push(j / seg, i / n);
    }
  }
  for (let i = 0; i < n; i++) for (let j = 0; j < seg; j++) { const p = i * (seg + 1) + j, q = p + seg + 1; idx.push(p, q, p + 1, q, q + 1, p + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
  return g;
}
const keys = (pts, z) => herm(pts, z, 1);   // pts: [[z, value], ...]
const widen = (pts, z, d) => { const w = Math.max(0, keys(pts, z)); return Math.max(0.0005, w + d * Math.min(1, w / 0.018)); };   // offset that closes to a point at the tips
function footwear(style, color, kind) {
  const g = new THREE.Group(), boot = style === 'boot';
  const L = new THREE.Color(color).getHSL({}).l, light = L > 0.7;
  const up = fabric(color, kind), soleM = fabric(boot ? '#2a1f18' : '#f3f1ea', 'rubber');
  const outM = fabric(boot ? '#1c1511' : light ? '#d9d3c4' : '#e9e5da', 'rubber');
  const laceM = fabric(light ? '#d7d4cc' : L < 0.3 ? '#2c2c2e' : '#f1f1ec', 'twill');
  const accM = fabric(boot ? new THREE.Color(color).multiplyScalar(0.75).getStyle() : light ? '#c9c3b5' : new THREE.Color(color).multiplyScalar(0.72).getStyle(), boot ? kind : 'suede');
  const Z0 = -0.088, Z1 = 0.25;
  // plan view half-width, toe drifts a little toward the big toe
  const W = [[-0.088, 0.0], [-0.082, 0.03], [-0.06, 0.041], [0, 0.043], [0.08, 0.049], [0.15, 0.052], [0.2, 0.045], [0.232, 0.03], [0.25, 0.0]];
  const cx = z => -0.006 * sstep(0.05, 0.25, z);
  const lift = z => 0.016 * sstep(0.16, 0.25, z) ** 2 + 0.004 * (1 - sstep(Z0, -0.04, z));      // toe spring, rounded heel
  const thick = z => boot ? 0.03 : herm([[-0.09, 0.034], [0, 0.032], [0.15, 0.024], [0.25, 0.02]], z, 1);
  const H = boot ? [[-0.088, 0.03], [-0.083, 0.14], [-0.05, 0.15], [-0.01, 0.148], [0.03, 0.125], [0.07, 0.08], [0.12, 0.056], [0.18, 0.042], [0.235, 0.026], [0.25, 0.004]]
    : [[-0.088, 0.02], [-0.08, 0.066], [-0.045, 0.072], [-0.01, 0.07], [0.04, 0.064], [0.09, 0.05], [0.15, 0.037], [0.2, 0.03], [0.235, 0.02], [0.25, 0.003]];
  for (const s of [1, -1]) {
    const pair = new THREE.Group();
    const add = (geo, mat) => { const x = new THREE.Mesh(geo, mat); x.castShadow = x.receiveShadow = true; pair.add(x); return x; };
    const top = z => lift(z) + thick(z);
    // midsole + outsole
    add(loft(Z0, Z1, 60, z => ({ cx: cx(z), cy: lift(z) + thick(z) / 2, w: widen(W, z, 0.006), top: thick(z) / 2, bot: thick(z) / 2, n: 5 }), { closed: true, seg: 40 }), soleM);
    add(loft(Z0 + 0.004, Z1 - 0.004, 60, z => ({ cx: cx(z), cy: lift(z) + 0.003, w: widen(W, z, 0.0065), top: 0.0035, bot: 0.0035, n: 6 }), { closed: true, seg: 40 }), outM);
    // upper
    const upperS = (z, off = 0) => ({ cx: cx(z), cy: top(z) - 0.002, w: widen(W, z, off), top: Math.max(0.001, keys(H, z) + off), bot: 0.003, n: 2.4 });
    add(loft(Z0 + 0.004, Z1 - 0.004, 60, z => upperS(z)), up);
    // toe cap, mudguard band and heel counter in the accent colour
    add(loft(0.17, Z1 - 0.006, 16, z => upperS(z, 0.0015)), accM);
    add(loft(Z0 + 0.006, 0.17, 50, z => ({ ...upperS(z, 0.0013), top: Math.min(keys(H, z), 0.014) + 0.0013 }), { a0: -0.05, a1: Math.PI + 0.05 }), accM);
    add(loft(Z0 + 0.005, -0.035, 14, z => upperS(z, 0.0016), { a0: 0.15, a1: Math.PI - 0.15 }), accM);
    // padded collar: a soft roll along the top of the heel
    add(loft(Z0 + 0.008, -0.02, 14, z => ({ ...upperS(z, 0.0035), top: keys(H, z) + 0.0035 }), { a0: Math.PI / 2 - 1.1, a1: Math.PI / 2 + 1.1, seg: 16 }), boot ? accM : up);
    // tongue rising out of the throat
    add(loft(-0.03, 0.085, 20, z => ({ cx: cx(z), cy: top(z) + keys(H, z) - 0.003 + 0.012 * (1 - sstep(-0.03, 0.02, z)), w: 0.021, top: 0.0045, bot: 0.003, n: 3 }), { closed: true, seg: 20 }), up);
    // laces across the throat
    const rows = boot ? 6 : 5;
    for (let i = 0; i < rows; i++) {
      const z = (boot ? -0.01 : 0.004) + i * (boot ? 0.017 : 0.017), y = top(z) + keys(H, z) + 0.002, slope = Math.atan2(top(z + 0.01) + keys(H, z + 0.01) - top(z - 0.01) - keys(H, z - 0.01), 0.02);
      const l = add(new THREE.BoxGeometry(0.04, 0.0032, 0.0045), laceM); l.position.set(cx(z), y, z); l.rotation.x = -slope;
    }
    // heel pull tab
    const tab = add(new THREE.BoxGeometry(0.02, 0.028, 0.004), accM); tab.position.set(cx(-0.08), top(-0.08) + keys(H, -0.08) - 0.004, -0.0855); tab.rotation.x = 0.1;
    pair.position.set((0.128 + FIG.legDx * 1.4) * s, 0, -0.012); pair.rotation.y = 0.08 * s; if (FIG.female) pair.scale.setScalar(0.92); if (s < 0) pair.scale.x *= -1;
    g.add(pair);
  }
  return g;
}

// a structured 6-panel crown: taller and more upright at the front, lower at the back,
// squarer than a half sphere. at(theta, h, off) gives a point on it (theta PI/2 = front, h 0..1 = band..button).
function capCrown(fit, kH = 1) {
  const y0 = 1.657, z0 = -0.015, rx = 0.095, rz = 0.112, hF = (fit ? 0.127 : 0.119) * kH, hB = (fit ? 0.118 : 0.112) * kH, tiltB = 0.014;
  const at = (th, h, off = 0) => {
    const f = (Math.sin(th) + 1) / 2, phi = h * Math.PI / 2;
    const cr = Math.pow(Math.cos(phi), 0.62), top = Math.pow(Math.sin(phi), 0.95);
    const hh = (hB + (hF - hB) * f) * (1 - top ** 4) + (hB + hF) / 2 * top ** 4;
    const base = y0 - tiltB * (1 - f);
    const lean = 0.012 * f * Math.sin(phi * 2) * (1 - top);            // front panels push forward a little
    const p = V(rx * cr * Math.cos(th), base + hh * top, z0 + rz * cr * Math.sin(th) + lean);
    if (off) { const n = V(Math.cos(th) * cr / rx, (top + 0.2) / (hh || 1), Math.sin(th) * cr / rz).normalize(); p.addScaledVector(n, off); }
    return p;
  };
  const seg = 72, rings = 30, pos = [], uv = [], idx = [];
  for (let i = 0; i <= rings; i++) for (let j = 0; j <= seg; j++) {
    const th = j / seg * Math.PI * 2, p = at(th, i / rings); pos.push(p.x, p.y, p.z); uv.push(th * 0.1, i / rings * 0.15);
  }
  for (let i = 0; i < rings; i++) for (let j = 0; j < seg; j++) { const a = i * (seg + 1) + j, b = a + seg + 1; idx.push(a, a + 1, b, b, a + 1, b + 1); }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); geo.setIndex(idx); geo.computeVertexNormals();
  const nr = geo.attributes.normal; for (let i = 0; i <= rings; i++) { const a = i * (seg + 1), b = a + seg; const x = nr.getX(a) + nr.getX(b), y = nr.getY(a) + nr.getY(b), z = nr.getZ(a) + nr.getZ(b), l = Math.hypot(x, y, z) || 1; nr.setXYZ(a, x / l, y / l, z / l); nr.setXYZ(b, x / l, y / l, z / l); }
  const meridian = (th, off) => { const pts = []; for (let i = 0; i <= 24; i++) pts.push(at(th, 0.03 + 0.95 * i / 24, off)); return pts; };
  return { geo, at, meridian };
}

function hats(style, color, kind, product) {
  const g = new THREE.Group(), m = fabric(color, kind);
  const add = (geo, mat = m) => { const x = new THREE.Mesh(geo, mat); x.castShadow = x.receiveShadow = true; g.add(x); return x; };
  let crown = null;
  if (style === 'cap' || style === 'fitted') {
    const fit = style === 'fitted', dark = fabric(new THREE.Color(color).multiplyScalar(0.62).getStyle(), kind);
    const C = crown = capCrown(fit, clamp(SH(product, 'crownH'), 0.8, 1.25)), curveK = clamp(SH(product, 'brimCurve'), 0, 2.2);
    const cr = add(C.geo);
    // six panel seams from the button down to the band
    for (let k = 0; k < 6; k++) add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(C.meridian(Math.PI / 2 + k * Math.PI / 3, 0.0012)), 32, 0.0011, 5), dark);
    // stitched eyelets, one per panel (none on the front two)
    for (let k = 1; k < 6; k++) {
      if (k === 3) continue;
      const th = Math.PI / 2 + Math.PI / 6 + k * Math.PI / 3, p = C.at(th, 0.62, 0.0008), n = C.at(th, 0.62, 0.01).sub(p).normalize();
      const e = add(new THREE.CircleGeometry(0.0034, 14), dark); e.position.copy(p); e.lookAt(p.clone().add(n));
    }
    const btn = add(ellipsoid(0.0085, 0.0045, 0.0085)); btn.position.copy(C.at(0, 1, 0.001));
    // band at the bottom of the crown
    const band = []; for (let i = 0; i <= 64; i++) band.push(C.at(i / 64 * Math.PI * 2, 0.012, 0.0012));
    add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(band, true), 96, 0.0016, 6, true), dark);
    // brim: its back edge follows the curve of the crown so it sits flush on the forehead.
    // curved for a dad cap / snapback, flat for a fitted cap
    const front = C.at(Math.PI / 2, 0, 0), BW = 0.092, BL = 0.074 * clamp(SH(product, 'brimL'), 0.6, 1.5);
    const zIn = x => C.at(Math.acos(Math.max(-1, Math.min(1, x / 0.095))), 0, 0).z - 0.004;   // crown front at this x
    const bendY = (x, z) => { const d = Math.max(0, z - zIn(x)); return -(fit ? 0.35 : 2.4) * curveK * x * x * Math.min(1, d / 0.035) - d * (fit ? 0.05 : 0.16) - (fit ? 0 : 0.5) * d * d; };   // the back edge stays on the crown; the curve grows toward the front
    // brim as a smooth grid: u across (-1..1), v from the crown (0) to the front edge (1); top, underside and edge
    const NU = 48, NV = 16, TH = 0.0045, bp = (u, v, dy = 0) => { const x = u * BW, z = zIn(x) + v * BL * Math.sqrt(Math.max(0, 1 - u * u)) ** 0.9; return [x, bendY(x, z) + dy, z]; };
    const pos = [], uvs = [], idx = [];
    const sheet = (dy, flip) => { const o = pos.length / 3; for (let j = 0; j <= NV; j++) for (let i = 0; i <= NU; i++) { pos.push(...bp(-1 + 2 * i / NU, j / NV, dy)); uvs.push(i / NU, j / NV); }
      for (let j = 0; j < NV; j++) for (let i = 0; i < NU; i++) { const p = o + j * (NU + 1) + i, q = p + NU + 1; flip ? idx.push(p, p + 1, q, q, p + 1, q + 1) : idx.push(p, q, p + 1, q, q + 1, p + 1); } };
    sheet(0, false); sheet(-TH, true);
    { const o = pos.length / 3; for (let i = 0; i <= NU; i++) { const u = -1 + 2 * i / NU; pos.push(...bp(u, 1, 0), ...bp(u, 1, -TH)); uvs.push(i / NU, 1, i / NU, 1); }
      for (let i = 0; i < NU; i++) { const p = o + i * 2; idx.push(p, p + 1, p + 2, p + 2, p + 1, p + 3); } }
    const bg = new THREE.BufferGeometry(); bg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); bg.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2)); bg.setIndex(idx); bg.computeVertexNormals();
    const brim = add(bg); brim.position.set(0, front.y - 0.001, 0);   // joins the very bottom edge of the crown
    // rows of stitching on the brim, following its outline
    for (const k of [0.84, 0.64, 0.44]) {
      const pts = []; for (let i = 0; i <= 40; i++) { const u = -0.94 + 1.88 * i / 40, x = u * BW * (0.55 + 0.4 * k), z = zIn(x) + BL * k * Math.sqrt(Math.max(0, 1 - (x / BW) ** 2)) ** 0.9; pts.push(V(x, 0.0007 + bendY(x, z), z)); }
      const st = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 40, 0.00055, 4), dark);
      st.position.copy(brim.position); g.add(st);
    }
    if (product && product.decal === 'tumpal') {   // songket motif under the brim
      const up2 = [], uv2 = [], ix2 = [];
      for (let j = 0; j <= 6; j++) for (let i = 0; i <= NU; i++) { const u = -0.95 + 1.9 * i / NU, v = 0.1 + 0.6 * j / 6; up2.push(...bp(u, v, -TH - 0.0008)); uv2.push(u * 1.5 + 0.5, j / 6); }
      for (let j = 0; j < 6; j++) for (let i = 0; i < NU; i++) { const p = j * (NU + 1) + i, q = p + NU + 1; ix2.push(p, p + 1, q, q, p + 1, q + 1); }
      const ug = new THREE.BufferGeometry(); ug.setAttribute('position', new THREE.Float32BufferAttribute(up2, 3)); ug.setAttribute('uv', new THREE.Float32BufferAttribute(uv2, 2)); ug.setIndex(ix2); ug.computeVertexNormals();
      const tx = motifTex('tumpal', '#c8a24a').clone(); tx.wrapT = THREE.ClampToEdgeWrapping; tx.needsUpdate = true;
      const under = new THREE.Mesh(ug, decalMat(tx)); under.position.copy(brim.position); g.add(under);
    }
    if (!fit) { // snapback: an arched opening and a strap at the back, laid on the crown
      const back = -Math.PI / 2, W = 0.34, pos = [], idx = [], nu = 16, nv = 10;
      for (let i = 0; i <= nu; i++) for (let j = 0; j <= nv; j++) {
        const u = i / nu * 2 - 1, hTop = 0.2 * Math.sqrt(Math.max(0, 1 - u * u)) + 0.02;
        const p = C.at(back + u * W, hTop * j / nv, 0.0009); pos.push(p.x, p.y, p.z);
      }
      for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) { const a = i * (nv + 1) + j, b2 = a + nv + 1; idx.push(a, b2, a + 1, b2, b2 + 1, a + 1); }
      const og = new THREE.BufferGeometry(); og.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); og.setIndex(idx); og.computeVertexNormals();
      g.add(new THREE.Mesh(og, new THREE.MeshStandardMaterial({ color: '#15110f', roughness: 0.95, side: THREE.DoubleSide })));
      const sp = []; for (let i = 0; i <= 12; i++) sp.push(C.at(back + (i / 12 * 2 - 1) * (W + 0.04), 0.06, 0.0025));
      add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(sp), 24, 0.0045, 6), dark);
      const snap = add(ellipsoid(0.004, 0.004, 0.002), fabric('#b9b3a6', 'leather', { metalness: 0.8, roughness: 0.3 })); snap.position.copy(C.at(back - 0.12, 0.06, 0.007));
    }
  } else {
    const cp = [V(0, 1.64, -0.012), V(0, 1.779, -0.016)];
    add(tube({ path: cp, prof: byY(1.64, 1.779, [[1.64, 0.098, 0.112], [1.74, 0.09, 0.104], [1.768, 0.08, 0.093], [1.776, 0.05, 0.06], [1.779, 0.0, 0.0]]), seg: 56, rings: 30, fold: (t, a) => 0.002 * Math.sin(a * 4 + 1) * (1 - t) }));
    const bp = [V(0, 1.648, -0.012), V(0, 1.648 - 0.04 * clamp(SH(product, 'brimL'), 0.6, 1.5), -0.012)];
    add(tube({ path: bp, prof: [[0, 0.096, 0.11], [0.5, 0.128, 0.143], [1, 0.158, 0.172]], seg: 64, rings: 14, fold: (t, a) => 0.006 * t * Math.sin(a * 5 + 0.5) }));
    add(hemRing(bp, 0.995, 0.158, 0.172, 0.003));
    // stitched rings on the brim
    for (const t of [0.45, 0.75]) add(hemRing(bp, t, 0.096 + 0.062 * t, 0.11 + 0.062 * t, 0.0012), fabric(new THREE.Color(color).lerp(WHITE, 0.15).getStyle(), kind));
  }
  // graphics on the crown: front/back/left/right, x = cm to the right as you look at it, y = cm up from the band
  for (const gr of (product && product.graphics) || []) {
    const P = placed(gr); if (!P) continue;
    const base = { front: Math.PI / 2, back: -Math.PI / 2, left: 0, right: Math.PI }[gr.place] ?? Math.PI / 2, R = 0.1, ARC = 0.16;
    const yc = (gr.y != null && gr.y !== '' ? +gr.y : 4.5) / 100, thc = base - P.x / R, dth = P.W / 2 / R;
    if (crown) {
      const hc = clamp(yc / ARC, 0.05, 0.95), dh = P.H / 2 / ARC, NU = 24, NV = 16, pos = [], uv = [], idx = [];
      for (let j = 0; j <= NV; j++) for (let i = 0; i <= NU; i++) {
        const th = thc - dth + 2 * dth * i / NU, h = clamp(hc - dh + 2 * dh * j / NV, 0.005, 0.99), p = crown.at(th, h, 0.0015);
        pos.push(p.x, p.y, p.z); uv.push(1 - i / NU, j / NV);
      }
      for (let j = 0; j < NV; j++) for (let i = 0; i < NU; i++) { const p = j * (NU + 1) + i, q = p + NU + 1; idx.push(p, p + 1, q, q, p + 1, q + 1); }
      const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); geo.setIndex(idx); geo.computeVertexNormals();
      g.add(new THREE.Mesh(geo, P.mat()));
    } else {   // bucket hat crown
      const cp = [V(0, 1.64, -0.012), V(0, 1.779, -0.016)], prof = byY(1.64, 1.779, [[1.64, 0.098, 0.112], [1.74, 0.09, 0.104], [1.768, 0.08, 0.093], [1.776, 0.05, 0.06], [1.779, 0.0, 0.0]]);
      const tc = clamp(yc / 0.139, 0.05, 0.85), th = P.H / 2 / 0.139;
      g.add(new THREE.Mesh(tube({ path: cp, prof, t0: Math.max(0, tc - th), t1: Math.min(0.9, tc + th), a0: thc - dth, a1: thc + dth, off: 0.0025, seg: 24, rings: 16, decal: true }), P.mat()));
    }
  }
  return g;
}

// the hijab on its own (for the rigged mannequins in wardrobe3d.js), sized for the woman figure
export function buildHijabOnly(hex = HIJAB[0][1]) {
  FIG = FIGS.hijab;
  try { const g = new THREE.Group(); hijab(g, hex); g.scale.setScalar(FIG.scale); return g; } finally { FIG = FIGS.man; }
}
export { texFor as graphicTexture };
export function buildGarment(cat, style, color, kind, product, fig = 'man') {
  FIG = figOf(fig);
  try {
    const g = garment(cat, style, color, kind, product);
    if (cat === 'hat' && FIG.hijab) { // over the hijab: a little bigger and higher
      const h = new THREE.Group(); g.position.set(0, -1.664 * 1.1 + 1.664 + 0.012, 0.012 * 1.1 - 0.012); g.scale.setScalar(1.1); h.add(g); h.scale.setScalar(FIG.scale); return h;
    }
    g.scale.multiplyScalar(FIG.scale); return g;
  } finally { FIG = FIGS.man; }
}
function garment(cat, style, color, kind, product) {
  if (color && typeof color === 'object') {
    PATTERN = color.pattern ? { hex: color.hex, pattern: color.pattern, patternCm: product && product.patternCm, px: product && +product.patternX || 0, py: product && +product.patternY || 0, pr: product && +product.patternRot || 0 } : null;
    try { return garment(cat, style, color.hex, kind, product); } finally { PATTERN = null; }
  }
  if (cat === 'top') return tops(style, color, kind, product);
  if (cat === 'bottom') return bottoms(style, color, kind, product);
  if (cat === 'shoes') return footwear(style, color, kind);
  return hats(style, color, kind, product);
}
export function disposeTree(obj) {
  obj.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material) [].concat(o.material).forEach(m => m.dispose()); });
}

/* ---------- lighting rig shared by stage and product shots ---------- */
export function rig(scene, shadows) {
  scene.add(new THREE.HemisphereLight('#ffffff', '#8c8478', 0.55));
  const key = new THREE.DirectionalLight('#fff4ea', 2.4); key.position.set(1.6, 3.2, 2.6);
  if (shadows) {
    key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
    Object.assign(key.shadow.camera, { left: -1.1, right: 1.1, top: 2.1, bottom: -0.3, near: 0.5, far: 8 });
    key.shadow.bias = -0.0004; key.shadow.normalBias = 0.015; key.shadow.radius = 4;
  }
  scene.add(key);
  const fill = new THREE.DirectionalLight('#e6efff', 0.7); fill.position.set(-2.4, 1.6, 1.4); scene.add(fill);
  const rim = new THREE.DirectionalLight('#ffffff', 1.3); rim.position.set(-0.6, 2.4, -3); scene.add(rim);
}
export { THREE };

/* ---------- where on a piece a point is (used by the admin to drag graphics onto the 3D preview) ----------
   p is a point on the garment in its own space. Returns { place, x, y } in the same units the engine uses. */
const wrapA = a => Math.atan2(Math.sin(a), Math.cos(a));
const r05 = v => Math.round(v * 2) / 2;
export function graphicAt(slot, style, p) {
  if (slot === 'hat') {
    const th = Math.atan2(p.z + 0.015, p.x), place = Math.abs(wrapA(th - Math.PI / 2)) < Math.PI / 4 ? 'front' : Math.abs(wrapA(th + Math.PI / 2)) < Math.PI / 4 ? 'back' : Math.abs(th) < Math.PI / 2 ? 'left' : 'right';
    const base = { front: Math.PI / 2, back: -Math.PI / 2, left: 0, right: Math.PI }[place], h = (2 / Math.PI) * Math.asin(clamp((p.y - 1.657) / 0.118, 0, 1));
    return { place, x: r05(-wrapA(th - base) * 10), y: r05(h * 16) };
  }
  if (slot === 'bottom') {
    const y = r05((1.058 - p.y) * 100);
    if (p.y > 0.86) { const a = Math.atan2(p.z, p.x), place = p.z >= 0 ? 'front' : 'back', base = place === 'front' ? Math.PI / 2 : -Math.PI / 2; return { place, x: r05(-wrapA(a - base) * 19), y }; }
    const s = p.x >= 0 ? 1 : -1, a = Math.atan2(p.z, p.x - s * 0.105), out = s > 0 ? 0 : Math.PI;
    return { place: s > 0 ? 'left-leg' : 'right-leg', x: r05(-wrapA(a - out) * 8.5), y };
  }
  const long = style !== 'tee', yt = style === 'hoodie' || style === 'coach' ? 1.494 : 1.486;
  if (Math.abs(p.x) > 0.205 && p.y < 1.44) {
    const s = p.x >= 0 ? 1 : -1, st = long ? V(0.152 * s, 1.392, 0) : V(0.16 * s, 1.418, 0);
    const cx = st.x + s * (st.y - p.y) * (long ? 0.12 : 0.45), a = Math.atan2(p.z, p.x - cx), out = s > 0 ? 0 : Math.PI;
    return { place: s > 0 ? 'left-sleeve' : 'right-sleeve', x: r05(-wrapA(a - out) * 7), y: r05(Math.hypot(p.x - st.x, p.y - st.y) * 100) };
  }
  const a = Math.atan2(p.z + 0.005, p.x);
  const place = Math.abs(wrapA(a - Math.PI / 2)) < Math.PI / 4 ? 'front' : Math.abs(wrapA(a + Math.PI / 2)) < Math.PI / 4 ? 'back' : Math.abs(a) < Math.PI / 2 ? 'left-side' : 'right-side';
  const base = { front: Math.PI / 2, back: -Math.PI / 2, 'left-side': 0, 'right-side': Math.PI }[place], rad = place.endsWith('side') ? 14 : 21;
  return { place, x: r05(-wrapA(a - base) * rad), y: r05((yt - p.y) * 100) };
}
