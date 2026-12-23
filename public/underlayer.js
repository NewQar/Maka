// What is hidden under what. Finds the part of a body (or of the pants) that another piece really covers, so it can be
// left out: skin can never poke through a shirt, and pants can never poke through the top. Works on any garment.
import * as THREE from 'three';
const CELL = 0.008, O = [-0.62, -0.03, -0.42], D = [156, 254, 106], SIZE = D[0] * D[1] * D[2];
// limbs are kept apart, so an arm isn't called "covered" just because it hangs next to the shirt's side
const LIMB = [1, 1, 1, 1, 1, 33, 2, 2, 2, 8, 8, 8, 33, 4, 4, 4, 16, 16, 16];      // cloth: which limb a bone belongs to (clavicles count for torso and upper arms)
const SEES = [25, 25, 63, 63, 63, 63, 34, 2, 2, 9, 8, 8, 63, 36, 4, 4, 17, 16, 16];  // body: which cloth can cover it
const limbTable = (g, table, joints) => {
  const J = g.attributes.skinIndex, W = g.attributes.skinWeight, n = g.attributes.position.count, o = new Uint8Array(n); if (!J) return o.fill(63);
  for (let i = 0; i < n; i++) { let b = 0, w = -1; for (let k = 0; k < 4; k++) { const v = W.getComponent(i, k); if (v > w) { w = v; b = J.getComponent(i, k); } } o[i] = table[joints ? joints[b] : b] || 63; }
  return o;
};
// what each piece of a garment is, whatever body part it happened to be weighted to: a cuff hanging beside the hip is
// sleeve, the outer thigh of the jeans is leg even though the hand is nearer
function clothLimbs(g) {
  const L = limbTable(g, LIMB), P = g.attributes.position.array, k = g.userData.slot; if (!k) return L;
  for (let i = 0; i < L.length; i++) { const x = P[i * 3], y = P[i * 3 + 1], right = x > 0;
    if (k === 'bottom') { if (L[i] & 38) L[i] = (right ? 8 : 16) | 1; else if (L[i] & 24) L[i] |= y > 0.7 ? 1 : 0; }
    else if (k === 'top' && y < 1.2) { if (Math.abs(x) > 0.245) L[i] = right ? 2 : 4; else if (L[i] & 24) L[i] = 1; } }
  return L;
}
// packed files keep their normals as short integers, so read them through the attribute
const normalsOf = g => { const a = g.attributes.normal, o = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) { o[i * 3] = a.getX(i); o[i * 3 + 1] = a.getY(i); o[i * 3 + 2] = a.getZ(i); } return o; };
const grids = new WeakMap();
function gridOf(g) {
  let G = grids.get(g); if (G) return G; G = new Uint8Array(SIZE); grids.set(g, G);
  const P = g.attributes.position, A = P.array, I = (g.userData.full || g.index).array, L = clothLimbs(g);
  for (let t = 0; t < I.length; t += 3) {
    const a = I[t] * 3, b = I[t + 1] * 3, c = I[t + 2] * 3, m = L[I[t]] | L[I[t + 1]] | L[I[t + 2]];
    const ux = A[b] - A[a], uy = A[b + 1] - A[a + 1], uz = A[b + 2] - A[a + 2], vx = A[c] - A[a], vy = A[c + 1] - A[a + 1], vz = A[c + 2] - A[a + 2];
    const n = Math.min(12, Math.max(1, Math.ceil(Math.sqrt(Math.max(ux * ux + uy * uy + uz * uz, vx * vx + vy * vy + vz * vz)) / (CELL * 0.8))));
    for (let i = 0; i <= n; i++) for (let j = 0; j <= n - i; j++) {
      const s = i / n, r = j / n, x = (A[a] + ux * s + vx * r - O[0]) / CELL | 0, y = (A[a + 1] + uy * s + vy * r - O[1]) / CELL | 0, z = (A[a + 2] + uz * s + vz * r - O[2]) / CELL | 0;
      if (x > 0 && y >= 0 && z > 0 && x < D[0] - 1 && y < D[1] && z < D[2] - 1) { const k = (y * D[2] + z) * D[0] + x; G[k] |= m; G[k + 1] |= m; G[k - 1] |= m; G[k + D[0]] |= m; G[k - D[0]] |= m; }
    }
  }
  return G;
}
const adj = new WeakMap();
function edgesOf(g) {   // neighbours of every point, with points that sit in the same place joined
  let E = adj.get(g); if (E) return E;
  const P = g.attributes.position.array, n = P.length / 3, id = new Uint32Array(n), seen = new Map();
  for (let i = 0; i < n; i++) { const k = Math.round(P[i * 3] * 5000) + ',' + Math.round(P[i * 3 + 1] * 5000) + ',' + Math.round(P[i * 3 + 2] * 5000); const v = seen.get(k); if (v === undefined) { seen.set(k, i); id[i] = i; } else id[i] = v; }
  const I = (g.userData.full || g.index).array, cnt = new Uint32Array(n + 1), add = (f) => { for (let t = 0; t < I.length; t += 3) for (let e = 0; e < 3; e++) f(id[I[t + e]], id[I[t + (e + 1) % 3]]); };
  add((a, b) => { cnt[a + 1]++; cnt[b + 1]++; }); for (let i = 0; i < n; i++) cnt[i + 1] += cnt[i]; const at = cnt.slice(), to = new Uint32Array(cnt[n]); add((a, b) => { to[at[a]++] = b; to[at[b]++] = a; });
  E = { id, cnt, to }; adj.set(g, E); return E;
}
const done = new WeakMap(); let uid = 0; const ids = new WeakMap(), idOf = g => ids.get(g) || (ids.set(g, ++uid), uid);
/* target: geometry to trim. covers: geometries worn over it. margin: how far (metres) the hidden part stays inside the edge of the cover.
   cloth: the target is cloth itself (has an inside and an outside). reach: how far away the cover may hang. */
export function trim(target, covers, { margin = 0.045, cloth = false, reach = 0.13, also = null, tag = '' } = {}) {
  covers = covers.filter(Boolean); if (!covers.length) return target;
  let per = done.get(target); if (!per) done.set(target, per = new Map()); const key = covers.map(idOf).join('+') + ':' + margin + tag; if (per.has(key)) return per.get(key);
  const G = covers.map(gridOf), P = target.attributes.position.array, N = normalsOf(target), n = P.length / 3, S = limbTable(target, SEES), E = edgesOf(target), hid = new Uint8Array(n);
  const hit = (x, y, z, m) => { const a = (x - O[0]) / CELL | 0, b = (y - O[1]) / CELL | 0, c = (z - O[2]) / CELL | 0; if (a < 0 || b < 0 || c < 0 || a >= D[0] || b >= D[1] || c >= D[2]) return false; const k = (b * D[2] + c) * D[0] + a; for (const g of G) if (g[k] & m) return true; return false; };
  const ray = (i, dx, dy, dz, m) => { const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2]; for (let t = -0.012; t < reach; t += 0.006) if (hit(x + dx * t, y + dy * t, z + dz * t, m)) return true; return false; };
  const cov = i => { const x = N[i * 3], y = N[i * 3 + 1], z = N[i * 3 + 2], m = S[i];
    const f = s => { for (const k of [0, 0.45, -0.45]) { const Y = y * s + k, l = Math.hypot(x, Y, z) || 1; if (!ray(i, x * s / l, Y / l, z * s / l, m)) return false; } return true; }; return f(1) || (cloth && f(-1)); };
  for (let i = 0; i < n; i++) if (E.id[i] === i) hid[i] = cov(i) ? 1 : 0;
  // walk inwards from everything that can be seen, and keep a border of `margin`
  const dist = new Float32Array(n).fill(9), q = []; for (let i = 0; i < n; i++) if (E.id[i] === i && !hid[i]) { dist[i] = 0; q.push(i); }
  for (let h = 0; h < q.length; h++) { const i = q[h], d = dist[i]; if (d >= margin) continue; for (let k = E.cnt[i]; k < E.cnt[i + 1]; k++) { const j = E.to[k], e = d + Math.hypot(P[i * 3] - P[j * 3], P[i * 3 + 1] - P[j * 3 + 1], P[i * 3 + 2] - P[j * 3 + 2]); if (e < dist[j] - 1e-5) { dist[j] = e; q.push(j); } } }
  if (also) for (let i = 0; i < n; i++) if (E.id[i] === i && also(i, P[i * 3], P[i * 3 + 1], P[i * 3 + 2])) dist[i] = 9 + margin;
  const I = target.index.array, out = []; for (let t = 0; t < I.length; t += 3) if (!(dist[E.id[I[t]]] > margin && dist[E.id[I[t + 1]]] > margin && dist[E.id[I[t + 2]]] > margin)) out.push(I[t], I[t + 1], I[t + 2]);
  const g = new THREE.BufferGeometry(); for (const k in target.attributes) g.setAttribute(k, target.attributes[k]); g.setIndex(out); per.set(key, g); return g;
}

/* ---------- plain facts about closed tubes ----------
   A top is a closed tube round the torso and trousers are closed tubes round the legs. So whatever is inside them, more than
   a few centimetres from their edges, can't be seen, however thin or folded the cloth is there. */
const NS = 48, round = (x, z) => Math.floor((Math.atan2(z, x) / (2 * Math.PI) + 0.5) * NS) % NS, tubes = new WeakMap();
const spread = (A, w, pick) => A.map((_, s) => { let m = A[s]; for (let k = -w; k <= w; k++) { const v = A[(s + k + NS) % NS]; if (isFinite(v) && (!isFinite(m) || pick(v, m))) m = v; } return m; });
export function topTube(gs) {   // hem height all the way round, and how low the neckline is at the front
  const k = gs[0]; if (!k) return null; const c = tubes.get(k); if (c && c.key === gs.map(idOf).join()) return c;
  const hem = new Array(NS).fill(Infinity); let neck = 0;
  for (const g of gs) { const L = clothLimbs(g), P = g.attributes.position; for (let i = 0; i < L.length; i++) { if (!(L[i] & 1)) continue; const x = P.getX(i), y = P.getY(i), z = P.getZ(i); if (Math.abs(x) > 0.25) continue; const s = round(x, z); if (y < hem[s]) hem[s] = y; if (Math.abs(x) < 0.035 && z > 0.03 && y > neck) neck = y; } }
  const o = { key: gs.map(idOf).join(), hem: spread(hem, 3, (a, b) => a > b), neck }; tubes.set(k, o); return o;
}
export function legTubes(gs) {   // waist height all the way round; for each leg its middle, hem height and width
  const k = gs[0]; if (!k) return null; const c = tubes.get(k); if (c && c.key === gs.map(idOf).join()) return c;
  let low = 9; for (const g of gs) { const P = g.attributes.position; for (let i = 0; i < P.count; i++) if (P.getY(i) < low) low = P.getY(i); }
  const waist = new Array(NS).fill(-Infinity), legs = [1, -1].map(side => { let n = 0, X = 0, Z = 0; for (const g of gs) { const P = g.attributes.position; for (let i = 0; i < P.count; i++) if (P.getX(i) * side > 0 && P.getY(i) < low + 0.16) { n++; X += P.getX(i); Z += P.getZ(i); } } return { x: X / n, z: Z / n, hem: new Array(NS).fill(Infinity), r: new Array(NS).fill(-Infinity) }; });
  for (const g of gs) { const P = g.attributes.position; for (let i = 0; i < P.count; i++) { const x = P.getX(i), y = P.getY(i), z = P.getZ(i); if (y > low + 0.3) { const s = round(x, z); if (y > waist[s]) waist[s] = y; } if (y < low + 0.16) { const l = legs[x > 0 ? 0 : 1], s = round(x - l.x, z - l.z); if (y < l.hem[s]) l.hem[s] = y; const q = Math.hypot(x - l.x, z - l.z); if (q > l.r[s]) l.r[s] = q; } } }
  for (const l of legs) { l.hem = spread(l.hem, 2, (a, b) => a > b); l.r = spread(l.r, 1, (a, b) => a > b); l.top = Math.max(...l.hem.filter(isFinite)); }
  const o = { key: gs.map(idOf).join(), waist: spread(waist, 3, (a, b) => a < b), legs, low }; tubes.set(k, o); return o;
}
const bones = new WeakMap(), boneOf = g => { let b = bones.get(g); if (!b) bones.set(g, b = limbTable(g, LIMB.map((_, i) => i + 1))); return b; };
export function hideBody(body, T, B, margin = 0.05) {   // which body points are inside a tube
  const bone = boneOf(body), torso = b => b === 1 || b === 2 || b === 3, leg = b => (b >= 10 && b <= 12) || (b >= 17 && b <= 19);
  return (i, x, y, z) => { const b = bone[i]; if (!torso(b) && !leg(b)) return false; const s = round(x, z);
    if (B && y > B.low) { const l = B.legs[x > 0 ? 0 : 1]; if (y > l.top + margin && (y < B.waist[s] - margin || (T && y < T.hem[s] + margin + 0.01 && T.hem[s] < B.waist[s] - 0.02))) return true; if (y < l.top + 0.16 && inTube(l, x, y, z)) return true; }
    return !!T && y > T.hem[s] + margin && y < T.neck - margin; };
}
const inTube = (l, x, y, z) => { const s = round(x - l.x, z - l.z), q = Math.hypot(x - l.x, z - l.z); return y > l.hem[s] + 0.014 && q < l.r[s] + 0.014; };
const cutBy = (g, tag, f, need = 3) => { let per = done.get(g); if (!per) done.set(g, per = new Map()); if (per.has(tag)) return per.get(tag); const P = g.attributes.position, I = g.index.array, out = [], hid = new Uint8Array(P.count); for (let i = 0; i < P.count; i++) hid[i] = f(P.getX(i), P.getY(i), P.getZ(i)) ? 1 : 0;
  for (let t = 0; t < I.length; t += 3) if (hid[I[t]] + hid[I[t + 1]] + hid[I[t + 2]] < need) out.push(I[t], I[t + 1], I[t + 2]); const n = new THREE.BufferGeometry(); for (const k in g.attributes) n.setAttribute(k, g.attributes[k]); n.setIndex(out); n.userData = { ...g.userData, full: g.index }; per.set(tag, n); return n; };
// trousers are cut only well above the top's hem; shoes only where they are up inside a trouser leg
export const underTop = (g, T, margin = 0.045) => T ? cutBy(g, 'top' + T.key + margin, (x, y, z) => y > T.hem[round(x, z)] + margin) : g;
// the inside of a hood that stands up against the nape: left out when a scarf is worn, so no dark lining shows behind the neck
export const openNape = g => cutBy(g, 'nape', (x, y, z) => y > (z < -0.004 ? 1.455 : 1.478) && z < 0.075 && Math.hypot(x, (z - 0.02) * 0.92) < 0.1, 1);
// and the tucked end of that scarf stops inside the collar at the sides and back
export const tuckEnd = g => cutBy(g, 'tuck', (x, y, z) => y < 1.46 && z < 0.062, 1);
export const underLegs = (g, B) => B && B.low < 0.2 ? cutBy(g, 'leg' + B.key, (x, y, z) => inTube(B.legs[x > 0 ? 0 : 1], x, y, z), 2) : g;

/* Pants that are a little too wide for the top's hem would stand outside it. This eases them in: near the waist,
   everything that would lie outside the top (or closer to it than `gap`) moves inwards, and the movement fades out over
   `fade` metres below the hem, the way a hem or rib holds the waist in. The movement is worked out once on a grid round
   the body and used for every layer, so pockets, buttons and belt loops stay where they belong. */
const eased = new WeakMap(), NA = 144, HC = 0.006, NH = 110, Y0 = 0.66;
export function ease(targets, covers, { gap = 0.007, fade = 0.15 } = {}) {
  covers = covers.filter(Boolean); if (!covers.length || !targets.length) return targets;
  const key = covers.map(idOf).join('+') + '<' + targets.map(idOf).join('+'); let per = eased.get(targets[0]); if (!per) eased.set(targets[0], per = new Map()); if (per.has(key)) return per.get(key);
  const at = (x, z) => ((Math.atan2(z, x) / (2 * Math.PI) + 0.5) * NA) % NA, wrap = a => (a + NA) % NA;
  const scan = (g, ok, f) => { const P = g.attributes.position.array, I = g.index.array; for (let t = 0; t < I.length; t += 3) { if (!ok(I[t])) continue; const a = I[t] * 3, b = I[t + 1] * 3, c = I[t + 2] * 3; if (P[a + 1] < Y0 && P[b + 1] < Y0) continue;
    for (let i = 0; i <= 3; i++) for (let j = 0; j <= 3 - i; j++) { const u = i / 3, v = j / 3, w = 1 - u - v, y = P[a + 1] * w + P[b + 1] * u + P[c + 1] * v, h = (y - Y0) / HC | 0; if (y < Y0 || h >= NH) continue; const x = P[a] * w + P[b] * u + P[c] * v, z = P[a + 2] * w + P[b + 2] * u + P[c + 2] * v; f(h * NA + (at(x, z) | 0), Math.hypot(x, z)); } } };
  const inn = new Float32Array(NA * NH), out = new Float32Array(NA * NH);   // the top's nearest side, the pants' farthest side
  for (const g of covers) { const L = clothLimbs(g); scan(g, i => L[i] & 1, (k, r) => { if (!inn[k] || r < inn[k]) inn[k] = r; }); }
  for (const g of targets) scan(g, () => true, (k, r) => { if (r > out[k]) out[k] = r; });
  const near = (A, h, a, pick) => { let m = 0; for (let i = -1; i <= 1; i++) { if (h + i < 0 || h + i >= NH) continue; for (let j = -1; j <= 1; j++) { const v = A[(h + i) * NA + wrap(a + j)]; if (v && (!m || pick(v, m))) m = v; } } return m; };
  let need = new Float32Array(NA * NH), any = false;
  for (let h = 0; h < NH; h++) for (let a = 0; a < NA; a++) { const i = near(inn, h, a, (p, q) => p < q), o = near(out, h, a, (p, q) => p > q); if (i && o && o > i - gap) { need[h * NA + a] = Math.min(0.06, o - i + gap); any = true; } }
  if (!any) { per.set(key, targets); return targets; }
  let D = need.slice(); for (let h = NH - 2; h >= 0; h--) for (let a = 0; a < NA; a++) { const up = D[(h + 1) * NA + a], k = h * NA + a; D[k] = Math.max(D[k], up - Math.max(up, 0.008) * HC / fade); }
  for (let h = 1; h < NH; h++) for (let a = 0; a < NA; a++) D[h * NA + a] = Math.max(D[h * NA + a], D[(h - 1) * NA + a] * 0.985);
  for (let it = 0; it < 16; it++) { const B = new Float32Array(NA * NH); for (let h = 0; h < NH; h++) for (let a = 0; a < NA; a++) { const k = h * NA + a, u = Math.min(NH - 1, h + 1) * NA + a, d = Math.max(0, h - 1) * NA + a; B[k] = (D[k] * 2 + D[u] + D[d] + D[h * NA + wrap(a - 1)] + D[h * NA + wrap(a + 1)]) / 6; if (it < 13 && need[k]) B[k] = Math.max(B[k], need[k]); } D = B; }
  const get = (h, a) => D[Math.min(NH - 1, Math.max(0, h)) * NA + wrap(a)], res = targets.map(g => {
    const o = g.attributes.position.array.slice(), n = new THREE.BufferGeometry(); for (const k in g.attributes) n.setAttribute(k, g.attributes[k]); n.setIndex(g.index); n.userData = { ...g.userData };
    for (let i = 0; i < o.length; i += 3) { const y = o[i + 1]; if (y < Y0) continue; const x = o[i], z = o[i + 2], r = Math.hypot(x, z) || 1e-6, f = at(x, z) - 0.5, a = Math.floor(f), u = f - a, q = (y - Y0) / HC - 0.5, h = Math.floor(q), v = q - h;
      const d = (get(h, a) * (1 - u) + get(h, a + 1) * u) * (1 - v) + (get(h + 1, a) * (1 - u) + get(h + 1, a + 1) * u) * v; if (d <= 0) continue; const R = near(out, Math.min(NH - 1, Math.max(0, Math.round(q))), wrap(Math.round(f)), (p, s) => p > s) || r, s = 1 - d * Math.min(1, (r / R) ** 2) / r; o[i] = x * s; o[i + 2] = z * s; }
    n.setAttribute('position', new THREE.BufferAttribute(o, 3)); return n; });
  per.set(key, res); return res;
}
// a calmer surface: shading normals averaged over their neighbours, so light runs over the body without fine lines
export function calm(g, rounds = 10) {
  const E = edgesOf(g), N = normalsOf(g), n = N.length / 3; let A = N, B = new Float32Array(N.length);
  for (let i = 0; i < n; i++) { const j = E.id[i]; if (j !== i) { A[j * 3] += A[i * 3]; A[j * 3 + 1] += A[i * 3 + 1]; A[j * 3 + 2] += A[i * 3 + 2]; } }
  for (let t = 0; t < rounds; t++) { for (let i = 0; i < n; i++) { if (E.id[i] !== i) continue; let x = A[i * 3], y = A[i * 3 + 1], z = A[i * 3 + 2]; for (let k = E.cnt[i]; k < E.cnt[i + 1]; k++) { const j = E.to[k] * 3; x += A[j]; y += A[j + 1]; z += A[j + 2]; } const l = Math.hypot(x, y, z) || 1; B[i * 3] = x / l; B[i * 3 + 1] = y / l; B[i * 3 + 2] = z / l; } [A, B] = [B, A]; }
  for (let i = 0; i < n; i++) { const j = E.id[i]; if (j !== i) for (let k = 0; k < 3; k++) A[i * 3 + k] = A[j * 3 + k]; }
  g.setAttribute('normal', new THREE.BufferAttribute(A.slice(), 3)); return g;
}

/* the older hem-height rule, still used by the 3D lab page (motion.html) */
const cache = new WeakMap();
const sector = (x, z) => Math.floor((Math.atan2(z + 0.01, x) / (2 * Math.PI) + 0.5) * NS) % NS;
export function tuckUnder(bottom, top, keep = 0.02) {
  let per = cache.get(bottom); if (!per) cache.set(bottom, per = new WeakMap());
  if (per.has(top)) return per.get(top);
  const T = top.attributes.position, B = bottom.attributes.position, hem = new Array(NS).fill(Infinity), waist = 0.24;
  for (let i = 0; i < T.count; i++) { const x = T.getX(i), y = T.getY(i), z = T.getZ(i); if (Math.abs(x) > waist) continue; const s = sector(x, z); if (y < hem[s]) hem[s] = y; }
  // the highest hem point nearby decides, so the pants always reach up under the hem
  const cut = hem.map((_, s) => { let m = -Infinity; for (let k = -2; k <= 2; k++) { const h = hem[(s + k + NS) % NS]; if (h > m) m = h; } return m + keep; });
  const idx = bottom.index.array, out = [];
  const covered = i => B.getY(i) > cut[sector(B.getX(i), B.getZ(i))];
  for (let i = 0; i < idx.length; i += 3) if (!(covered(idx[i]) && covered(idx[i + 1]) && covered(idx[i + 2]))) out.push(idx[i], idx[i + 1], idx[i + 2]);
  const g = new THREE.BufferGeometry(); for (const k in bottom.attributes) g.setAttribute(k, bottom.attributes[k]);
  g.setIndex(out); per.set(top, g); return g;
}
