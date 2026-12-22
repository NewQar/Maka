// Hides the part of the pants or shorts that a top covers, so they can't poke through the cloth.
// The hem is measured all the way round the body, so a curved or uneven hem still works.
import * as THREE from 'three';
const N = 48, cache = new WeakMap();
const sector = (x, z) => Math.floor((Math.atan2(z + 0.01, x) / (2 * Math.PI) + 0.5) * N) % N;
export function tuckUnder(bottom, top, keep = 0.02) {
  let per = cache.get(bottom); if (!per) cache.set(bottom, per = new WeakMap());
  if (per.has(top)) return per.get(top);
  const T = top.attributes.position, B = bottom.attributes.position, hem = new Array(N).fill(Infinity), waist = 0.24;
  for (let i = 0; i < T.count; i++) { const x = T.getX(i), y = T.getY(i), z = T.getZ(i); if (Math.abs(x) > waist) continue; const s = sector(x, z); if (y < hem[s]) hem[s] = y; }
  // the highest hem point nearby decides, so the pants always reach up under the hem
  const cut = hem.map((_, s) => { let m = -Infinity; for (let k = -2; k <= 2; k++) { const h = hem[(s + k + N) % N]; if (h > m) m = h; } return m + keep; });
  const idx = bottom.index.array, out = [];
  const covered = i => B.getY(i) > cut[sector(B.getX(i), B.getZ(i))];
  for (let i = 0; i < idx.length; i += 3) if (!(covered(idx[i]) && covered(idx[i + 1]) && covered(idx[i + 2]))) out.push(idx[i], idx[i + 1], idx[i + 2]);
  const g = new THREE.BufferGeometry(); for (const k in bottom.attributes) g.setAttribute(k, bottom.attributes[k]);
  g.setIndex(out); per.set(top, g); return g;
}
