// The fitting room's 3D model: the rigged mannequins (Tall = man, Petite = woman) and the clothes they wear.
// Clothes are files in /models/v2 (one .glb with the shape, one .json saying which fabric each part is made of, and the
// baked maps); the list of what exists is /models/v2/index.json (tools/v2/stage/manifest.mjs writes it).
// A style without a v2 file falls back to the older draped file in /models, and hats and shoes to the drawn engine.
import { THREE, buildGarment, buildHijabOnly, graphicTexture } from './engine.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { cloth, skin, map, tile, FABRIC } from './fabrics.js';
import { makaPrints, makaPattern, makaBand } from './prints3d.js';
import { adopt } from './studio.js';
import { makeLeather, leatherReady } from './leather.js';
import { trim, ease, calm, topTube, legTubes, hideBody, underTop, underLegs, openNape, tuckEnd } from './underlayer.js';

// head and feet of each mannequin (metres), measured from tools/rig/rig*.npz
const FIGS = {
  man: { file: 'mannequin-rigged.min', suf: 'made', v2: 'tall', head: { top: 1.903, w: 0.169, dz: 0.03 }, foot: { len: 0.275, x: 0.166, z: 0.035 } },
  woman: { file: 'mannequin-petite.min', suf: 'petite', v2: 'petite', head: { top: 1.752, w: 0.145, dz: 0.0565 }, foot: { len: 0.238, x: 0.171, z: 0.035 } }
};
const figKey = f => (f === 'man' || f === 'tall' ? 'man' : 'woman');
export const figHeight = f => (figKey(f) === 'man' ? 1.903 : 1.752);

// an old garment draped with the arms in a set pose brings that pose with it (radians)
const BASEPOSE = {
  man: { 'hoodie-knit': { upperR: [-0.192, 0, -0.1047], upperL: [-0.192, 0, 0.1047], clavR: [0, -0.2094, 0], clavL: [0, 0.2094, 0], foreR: [0.4051, 0.1018, 0.0545], foreL: [0.4051, -0.1018, -0.0545] } }
};

/* ---------- which file stands in for a product style ---------- */
export function topAsset(style, p, variant, fig) {
  if (variant === 'tee-classic') return 'tee-classic';
  if (style === 'lstee') return 'lstee';
  if (style === 'tee') return p && /slim|regular|fitted/i.test(p.fit || '') ? 'tee-classic' : 'tee-clo';
  if (style === 'hoodie') return fig === 'woman' ? 'hoodie-knit' : 'hoodie-clo-down';
  if (style === 'knit') return 'hoodie-knit';
  if (style === 'longsleeve' || style === 'coach') return 'jacket';
  if (style === 'biker') return 'biker';
  return null;
}
export function bottomAsset(style) {
  if (style === 'shorts') return 'shorts';
  if (['straight', 'wide', 'relaxed', 'denim', 'cargo', 'jogger', 'jeans'].includes(style) || /^jeans/.test(style || '')) return 'pants';
  return null;
}
export const onHold = (slot, style) => (slot === 'top' ? !topAsset(style) : slot === 'bottom' ? !bottomAsset(style) : false);
// the v2 files that could be used, best first
const CLO = { 'hoodie-clo-down': ['hoodie-clo', 'hoodie'], 'hoodie-knit': ['hoodie-knit', 'knit'], 'tee-clo': ['tee-clo', 'tee-boxy', 'tee'] };
export function candidates(slot, r) {
  const { style, fabric, p } = r, variant = r.variant === 'jeans-plain' ? 'jeans' : r.variant, own = [r.asset, p && p.asset, variant, style].filter(Boolean), denim = fabric === 'denim' || /denim|jeans/.test(variant || '');
  if (slot === 'bottom') return [...(p && style === 'wide' && /cargo/i.test(p.name || '') ? ['cargo'] : []), ...[r.asset, p && p.asset].filter(Boolean), ...own.filter(x => /^jeans/.test(x)), ...(style === 'denim' || style === 'jeans' || /^jeans/.test(style) || denim ? ['jeans'] : []), ...own, ...(style === 'cargo' || style === 'relaxed' ? ['wide'] : []), ...(style === 'shorts' ? [] : ['pants', 'straight', 'trousers'])];
  if (slot === 'top') {
    const a = topAsset(style, p, variant, 'man');
    return [r.asset, p && p.asset, ...(denim ? ['jacket-denim', 'denim-jacket'] : []), ...(style === 'longsleeve' && !denim ? ['overshirt', 'shirt'] : []), ...(style === 'coach' ? ['coach', 'jacket-coach'] : []), ...(style === 'hoodie' ? ['hoodie'] : []), ...(style === 'tee' ? [] : own), a, ...(CLO[a] || [])].filter(Boolean);
  }
  if (slot === 'hijab') return r.over ? ['hijab-over'] : ['hijab-' + r.top, 'hijab-tee-clo'];   // each tee has its own drape
  if (slot === 'hat') return [r.asset, p && p.asset, ...(p && p.decal === 'tumpal' ? ['cap-tumpal'] : []), ...own, ...(style === 'bucket' ? [] : ['cap'])].filter(Boolean);
  return [...own, 'sneaker'];
}

/* ---------- loading ---------- */
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), V2 = '/models/v2/', files = {};
let index = null;
const manifest = () => index || (index = fetch(V2 + 'index.json', { cache: 'no-cache' }).then(r => (r.ok ? r.json() : {})).catch(() => ({})));
const once = (k, f) => files[k] || (files[k] = f().catch(e => { delete files[k]; throw e; }));
const parts = g => { const o = []; g.scene.traverse(m => { if (m.isMesh) { if (!m.geometry.attributes.normal) m.geometry.computeVertexNormals(); m.geometry.userData.name = m.name; o.push({ name: (m.material && m.material.name) || m.name, geometry: m.geometry, inverses: m.skeleton && m.skeleton.boneInverses }); } }); return o; };
const glb = url => once(url, () => loader.loadAsync(url).then(parts));
// how many metres one step of an old file's cloth coordinates is (each file used its own scale)
function uvScale(g) {
  if (g.userData.uvScale) return g.userData.uvScale;
  const P = g.attributes.position, U = g.attributes.uv, I = g.index.array, r = [], a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  for (let t = 0; t < I.length; t += 3 * Math.max(1, I.length / 9000 | 0)) { a.fromBufferAttribute(P, I[t]); b.fromBufferAttribute(P, I[t + 1]).sub(a); c.fromBufferAttribute(P, I[t + 2]).sub(a); const A = b.cross(c).length();
    const u0 = U.getX(I[t]), v0 = U.getY(I[t]), d = Math.abs((U.getX(I[t + 1]) - u0) * (U.getY(I[t + 2]) - v0) - (U.getX(I[t + 2]) - u0) * (U.getY(I[t + 1]) - v0)); if (A > 1e-10 && d > 1e-14) r.push(Math.sqrt(A / d)); }
  r.sort((x, y) => x - y); return (g.userData.uvScale = r[r.length >> 1] || 1);
}
/* returns { name, v2, parts:[{name, geometry, inverses}], json, maps } */
async function garment(slot, r, fig) {
  const list = await manifest(), F = FIGS[fig];
  for (const a of candidates(slot, r)) {
    const key = `${a}-${F.v2}`, ver = list[key]; if (!ver) continue;
    try { return await once('v2:' + key, async () => {
      const json = await fetch(`${V2}${key}.json?v=${ver}`).then(x => { if (!x.ok) throw new Error(key + '.json'); return x.json(); }), gl = json.glb ? json.glb.replace(/\.glb$/, '') : key;
      const pc = await glb(`${V2}${gl}.glb?v=${list[gl] || ver}`), maps = {};
      await Promise.all(pc.map(async q => { const d = (json.parts || {})[q.name] || {}, M = maps[q.name] = {}; await Promise.all(Object.entries(d.maps || {}).filter(e => e[1]).map(async ([k, f]) => { M[k] = await map(`${V2}${f}?v=${ver}`, k === 'color'); })); }));
      return { name: a, v2: true, parts: pc, json, maps };
    }); } catch (e) { console.warn('v2 file skipped:', key, e); }
  }
  const old = slot === 'top' ? topAsset(r.style, r.p, r.variant, fig) : slot === 'bottom' ? bottomAsset(r.style) : null;
  if (!old) return null;
  return { name: old, v2: false, parts: await glb(`/models/${old}-${F.suf}.glb`), json: { parts: {} }, maps: {} };
}

/* ---------- materials ---------- */
const HAVE = k => k && FABRIC[k];
const PARTFAB = { rib: 'rib', trim: 'plastic', lining: 'jersey', sole: 'rubber', laces: 'canvas', metal: 'metal' };
const LEGACY = { 'tee-classic': 'jersey', 'tee-clo': 'jersey', lstee: 'jersey', 'hoodie-clo-down': 'fleece', jacket: 'twill', pants: 'twill', shorts: 'twill' };
let knitTex = null;
const oldKnit = () => knitTex || (knitTex = Promise.all([map('/models/knit-detail.jpg', true), map('/models/knit-normal.jpg')]).then(t => { t.forEach(x => { x.flipY = true; x.wrapS = x.wrapT = THREE.RepeatWrapping; x.needsUpdate = true; }); return t; }));
async function materialFor(g, part, r, pat, prints, band) {
  const hex = typeof r.color === 'object' ? r.color.hex : r.color, p = r.p || {}, d = (g.json.parts || {})[part.name] || {}, at = part.geometry.attributes, M = g.maps[part.name] || {};
  if (!g.v2 && g.name === 'biker') { await leatherReady(); return makeLeather(hex); }
  if (!g.v2 && g.name === 'hoodie-knit') { const [a, b] = await oldKnit(); return new THREE.MeshPhysicalMaterial({ color: hex, map: a, normalMap: b, normalScale: new THREE.Vector2(0.9, 0.9), roughness: 0.95, specularIntensity: 0.15, sheen: 0.4, sheenRoughness: 0.6, sheenColor: new THREE.Color(hex).lerp(new THREE.Color(1, 1, 1), 0.2).multiplyScalar(0.5), side: THREE.DoubleSide }); }
  const main = part.name === 'cloth' || !g.v2, tint = g.v2 ? d.tint !== false && !(d.color && d.tint == null) : true;
  let fab = HAVE(d.fabric) ? d.fabric : PARTFAB[part.name] || LEGACY[g.name] || 'jersey';
  // the product says what it's made of; keep the file's own fabric where its shape depends on it
  if (main && HAVE(r.fabric) && !['knit', 'leather', 'denim'].includes(fab) && !M.color && d.weave !== false) fab = r.fabric;
  const nylon = fab === 'nylon' || fab === 'satin' || fab === 'leather';
  return cloth({
    fabric: fab, color: tint ? hex : d.color || '#ffffff', tinted: tint, rough: main && fab !== d.fabric ? undefined : d.rough, sheen: main && fab !== d.fabric ? undefined : d.sheen, maps: M, metric: g.v2, scale: g.v2 ? 1 : uvScale(part.geometry), nrm: d.nrmScale, shade: d.shade, grain: d.grain,
    bump: d.weave === false ? 0 : 1, plain: d.weave === false, ao: !!at._ao, trim: !!at._trim, trimColor: /^#[0-9a-f]{6}$/i.test(p.buttonColor || '') ? p.buttonColor : nylon || fab === 'denim' ? '#b9b3a6' : '#e6e1d6',
    inside: main ? p.lining : undefined, pattern: tint && (main || part.name === 'rib') ? pat : null, prints: main ? prints : null, band: main || part.name === 'rib' ? band : null
  });
}

/* ---------- mannequins ---------- */
const skinMat = skin(0xd29a75);
const loadFig = f => once('fig:' + f, async () => { const g = await loader.loadAsync(`/models/${FIGS[f].file}.glb`), o = { root: g.scene, bone: {}, body: null };
  o.root.traverse(c => { if (c.isBone) o.bone[c.name] = c; if (c.isSkinnedMesh) { c.frustumCulled = false; o.body = c; } }); o.full = calm(o.body.geometry); return o; });
// load what the fitting room will need next, without touching what is on screen
export const prefetch = (slot, r, fig) => garment(slot, r, figKey(fig)).catch(() => null);
// the figure and a whole outfit, fetched quietly before anyone opens the 3D view
export const prefetchLook = (fig, look) => { warmup(); loadFig(figKey(fig)).catch(() => null); look.forEach(([k, r]) => prefetch(k, r, fig)); };
export const warmup = () => { manifest(); ['jersey', 'macro'].forEach(tile); };

const REST = new WeakMap();
export class Wardrobe3D {
  // opts.clone: a private copy (for still pictures), so the live stage is untouched
  constructor(parent, opts = {}) {
    this.root = new THREE.Group(); parent.add(this.root); this.group = this.root; this.slots = {}; this.hijab = null; this.seq = 0; this.sig = {};
    this.own = !!opts.clone; this.skin = this.own ? skin(0xd29a75) : skinMat; this.fig = null; this.onchange = opts.onchange || (() => {});
  }
  setSkin(hex) { this.skin.color.set(hex); }
  hideBody(on = true) { this.bodyHidden = on; if (this.fig) this.fig.body.visible = !on; }
  async makeFig(f) {   // a light copy of the body: a plain mesh while it stands still, the rigged one when a garment brings a pose
    const s = await loadFig(f), bones = {}, root = s.root.clone(true); root.traverse(o => { if (o.isBone) bones[o.name] = o; });
    const list = s.body.skeleton.bones.map(b => bones[b.name]), body = new THREE.Mesh(s.full, this.skin); let dead = null; root.traverse(o => { if (o.isSkinnedMesh) dead = o; }); dead.parent.remove(dead);
    body.castShadow = body.receiveShadow = true; body.frustumCulled = false; const grp = new THREE.Group(); grp.add(root, body);
    return { name: f, grp, bones, list, body, full: s.full, inverses: s.body.skeleton.boneInverses, bind: s.body.bindMatrix };
  }
  /* put on a whole outfit in one go: { fig, hijab, pieces: { top: { r, sig }, ... } }. What is on screen stays until
     everything new is ready, so nobody ever sees a half-dressed model. */
  async dress({ fig, hijab, pieces }) {
    const my = ++this.seq, f = figKey(fig), same = this.fig && this.fig.name === f, held = {}, next = {};
    const F = same ? this.fig : await this.makeFig(f);
    const hj = fig === 'hijab' ? hijab || '#cdb9a0' : null; const topR = pieces.top ? pieces.top.r : null, over = pieces.top ? /hoodie|knit|longsleeve|coach|biker/.test((topR && topR.style) || '') : !!this.over, tee = topR ? topAsset(topR.style, topR.p, topR.variant || topR.asset, f) : 'tee-clo';
    const keep = same && this.hijabHex === hj && this.over === over && this.veilTop === tee; let scarf = keep ? this.hijab : null;
    const veil = hj && !keep ? this.veil(hj, F, over, tee).then(o => { scarf = o; }) : null;
    await Promise.all(Object.entries(pieces).map(async ([k, { r, sig }]) => {
      if (same && this.sig[k] === sig && sig != null) { next[k] = this.slots[k] || null; held[k] = this.held && this.held[k]; return; }
      if (!r) { next[k] = null; return; }
      const o = await this.make(k, r, F, fig === 'hijab'); next[k] = o; if (!o) held[k] = true;
    }));
    await veil;
    if (my !== this.seq) { if (!keep && scarf) scarf.dispose(); for (const k in next) if (next[k] && next[k] !== this.slots[k]) next[k].dispose(); return { stale: true, held: {} }; }
    if (!same) { if (this.fig) this.root.remove(this.fig.grp); this.fig = F; this.figName = f; this.root.add(F.grp); }
    for (const k in next) { const old = this.slots[k]; if (old && old !== next[k]) { this.root.remove(old.obj); old.dispose(); } this.slots[k] = next[k]; if (next[k] && next[k] !== old) this.root.add(next[k].obj); this.sig[k] = pieces[k].sig; }
    if (!same) for (const k in this.slots) if (!(k in next) && this.slots[k]) this.clear(k);
    this.held = held;
    if (this.hijab !== scarf) { if (this.hijab) { this.root.remove(this.hijab.obj); this.hijab.dispose(); } this.hijab = scarf; if (scarf) this.root.add(scarf.obj); } this.hijabHex = hj; this.over = over; this.veilTop = tee;
    this.settle(); return { ok: true, held };
  }
  // the older one-by-one calls, for still pictures
  async setFigure(fig, hijabHex) { this.sig = {}; return this.dress({ fig, hijab: hijabHex, pieces: {} }); }
  async wear(k, r, sig) { const res = await this.dress({ fig: this.hijabHex ? 'hijab' : this.figName, hijab: this.hijabHex, pieces: { [k]: { r, sig } } }); return res.stale ? { ok: false, stale: true } : res.held[k] ? { ok: false, held: true } : { ok: true }; }
  clear(k) { const o = this.slots[k]; if (o) { this.root.remove(o.obj); o.dispose(); } this.slots[k] = null; this.sig[k] = undefined; }

  // r: { style, variant, color (hex or {hex, pattern}), fabric, p } from the page
  async make(k, r, F, hijab) {
    const g = await garment(k, r, F.name); if (!g) return k === 'hat' || k === 'shoes' ? this.drawn(k, r, F, hijab) : null;
    const pt = typeof r.color === 'object' && r.color.pattern ? graphicTexture(r.color.pattern) : null, hexOf = typeof r.color === 'object' ? r.color.hex : r.color, pat = pt ? { tex: pt, cm: r.p && r.p.patternCm } : makaPattern(r.p, hexOf);
    if (pt) { pt.wrapS = pt.wrapT = THREE.RepeatWrapping; pt.anisotropy = 8; pt.needsUpdate = true; }
    const prints = r.p && r.p.graphics && (k === 'top' || k === 'bottom') ? this.prints(k, g, r.p.graphics, F.name) : [], marks = k === 'top' ? makaPrints(r.p, g) : [], pose = (!g.v2 && (BASEPOSE[F.name] || {})[g.name]) || null, obj = new THREE.Group(), meshes = [];
    const mats = await Promise.all(g.parts.map(q => materialFor(g, q, r, pat, [...marks, ...prints], k === 'top' ? makaBand(r.p, g) : null)));
    g.parts.forEach((q, i) => {
      let m; if (pose) { m = new THREE.SkinnedMesh(q.geometry, mats[i]); m.bind(new THREE.Skeleton(F.list, q.inverses), F.bind); } else m = new THREE.Mesh(q.geometry, mats[i]);
      m.castShadow = m.receiveShadow = true; m.frustumCulled = false; m.name = q.name; m.userData.full = q.geometry; q.geometry.userData.slot = k; obj.add(m); meshes.push(m);
    });
    adopt(obj); obj.userData.asset = g.name;
    if (k === 'hat' && hijab) { const H = FIGS[F.name].head, y = H.top - 0.11, w = new THREE.Group(); obj.position.set(0, -y, -H.dz); w.add(obj); const hj = g.json.hijab || {}; w.scale.setScalar(hj.scale || 1.09); w.position.set(0, y + (hj.dy ?? 0.006), H.dz + (hj.dz || 0)); w.userData.asset = g.name; return { obj: w, meshes, mesh: meshes[0], g, pose, dispose: () => mats.forEach(m => m.dispose()) }; }
    return { obj, meshes, mesh: meshes.find(m => m.name === 'cloth') || meshes[0], g, pose, dispose: () => mats.forEach(m => m.dispose()) };
  }
  // the hijab: draped cloth from a file, or the drawn one if the file is missing
  async veil(hex, F, over, top) {   // over: the fuller drape that goes over a hood
    const o = await this.make('hijab', { style: 'hijab', over, top, color: hex }, F, false); if (o) return o;
    const mat = await cloth({ fabric: 'linen', color: hex, scale: 0.33, bump: 0.5, sheen: 0.35 }), was = this.figName; this.figName = F.name;
    const obj = adopt(this.onHead(buildHijabOnly(hex), 1.664 * 0.95, -0.012 * 0.95, 0.158 * 0.95)); this.figName = was; obj.traverse(x => { if (x.isMesh) x.material = mat; });
    return { obj, meshes: [], g: { json: {} }, dispose: () => { obj.traverse(x => x.geometry && x.geometry.dispose()); mat.dispose(); } };
  }
  // hats and shoes without a file: drawn in code at the old figure's size, then fitted to this mannequin
  drawn(k, r, F, hijab) {
    const g = buildGarment(k, r.style === 'fitted' || r.style === 'bucket' || r.style === 'cap' || k === 'shoes' ? r.style : 'cap', r.color, r.fabric, r.p, 'man'), was = this.figName; this.figName = F.name;
    const obj = adopt(k === 'hat' ? this.onHead(g, 1.664, -0.012, 0.158, hijab ? 1.1 : 1) : this.onFeet(g)); this.figName = was;
    return { obj, meshes: [], g: { json: {} }, dispose: () => obj.traverse(o => { if (o.geometry) o.geometry.dispose(); }) };
  }
  // the engine's head (centre cy/cz, width w) moved and scaled onto this mannequin's head
  onHead(g, cy, cz, w, extra = 1) {
    const H = FIGS[this.figName].head, s = H.w / w * extra, wrap = new THREE.Group();
    g.scale.multiplyScalar(s); g.position.set(0, -cy * s, -cz * s);
    wrap.position.set(0, H.top - 0.093 * H.w / 0.158 + 0.014 + (extra > 1 ? 0.012 : 0), cz + H.dz); wrap.add(g); return wrap;
  }
  onFeet(g) {
    const F = FIGS[this.figName].foot, s = F.len / 0.26 * 1.03, wrap = new THREE.Group();
    g.scale.multiplyScalar(s); g.position.z = F.z - 0.06 * s; wrap.add(g); wrap.updateMatrixWorld(true);
    const box = new THREE.Box3(), ctr = new THREE.Vector3();
    for (const ch of [...g.children]) { box.setFromObject(ch); box.getCenter(ctr); const side = Math.sign(ctr.x) || 1; ch.position.x += side * (F.x - Math.abs(ctr.x)) / s; }
    return wrap;
  }
  // after a change: pose, who hides what, and how high the shoes lift the figure
  settle() {
    const F = this.fig, S = this.slots, pose = (S.top && S.top.pose) || {}, posed = !!(S.top && S.top.pose);
    for (const n in F.bones) { const r = pose[n] || [0, 0, 0]; F.bones[n].rotation.set(r[0], r[1], r[2]); }
    const isS = !!F.body.isSkinnedMesh; if (isS !== posed) {
      const b = posed ? new THREE.SkinnedMesh(F.full, this.skin) : new THREE.Mesh(F.full, this.skin); if (posed) b.bind(new THREE.Skeleton(F.list, F.inverses), F.bind);
      b.castShadow = b.receiveShadow = true; b.frustumCulled = false; b.visible = !this.bodyHidden; F.grp.remove(F.body); F.grp.add(b); F.body = b; }
    const outer = o => o ? o.meshes.filter(m => !/trim|button|lace|eyelet|metal/i.test(m.name)).map(m => m.userData.full) : [];
    const top = outer(S.top), bot = outer(S.bottom), sho = outer(S.shoes), hat = outer(S.hat), veil = outer(this.hijab);
    const T = posed || !top.length ? null : topTube(top), B = bot.length ? legTubes(bot) : null;
    // pants under the top, shoes under the pants
    if (S.bottom) { const B = [...S.bottom.meshes].sort((a, b) => (b.name === 'cloth') - (a.name === 'cloth')), E = posed ? B.map(m => m.userData.full) : ease(B.map(m => m.userData.full), top);
      B.forEach((m, i) => { m.geometry = posed ? E[i] : underTop(E[i], T); }); }
    for (const m of S.shoes ? S.shoes.meshes : []) m.geometry = underLegs(m.userData.full, B);
    for (const m of S.top ? S.top.meshes : []) m.geometry = this.hijab && this.over && S.top.g.name === 'hoodie' ? openNape(m.userData.full) : m.userData.full;
    // the scarf goes under a hat, and inside a hood or collar
    if (this.hijab) for (const m of this.hijab.meshes) { let v = m.userData.full; if (hat.length) v = trim(v, hat.map(h => grown(h, S.hat.obj)), { margin: 0.012, reach: 0.05 }); if (this.over && S.top && S.top.g.name === 'hoodie') v = tuckEnd(v); else if (this.over && top.length) v = trim(v, top, { margin: 0.008, reach: 0.05 }); m.geometry = v; }
    let g = F.full; const lift = (S.shoes && S.shoes.g.json.lift) || 0, cv = S.shoes && S.shoes.g.json.covers;
    if (!posed) g = trim(g, [...top, ...bot, ...hat, ...sho, ...veil], { margin: 0.045, also: hideBody(F.full, T, B), tag: 'z' }); else g = trim(g, bot, { margin: 0.045, also: hideBody(F.full, null, B), tag: 'z' });
    if (cv && cv.bodyBelowY) g = below(g, cv.bodyBelowY);
    F.body.geometry = this.front(g, S.top && S.top.obj.userData.asset); F.body.visible = !this.bodyHidden;
    this.root.position.y = lift; this.root.updateMatrixWorld(true); this.onchange();
  }
  // under an old zipped or buttoned jacket the chest is left out, so no skin shows through the front opening
  front(g, a) {
    const man = this.figName === 'man', top = this.slots.top && !this.slots.top.g.v2 ? (a === 'biker' ? (man ? 1.5 : 1.385) : a === 'jacket' ? (man ? 1.36 : 1.25) : 0) : 0; if (!top) return g;
    let c = REST.get(g); if (!c) REST.set(g, c = {}); if (c[a]) return c[a]; const P = g.attributes.position, I = g.index.array, out = [], lo = man ? 1.0 : 0.95, inn = i => Math.abs(P.getX(i)) < 0.13 && P.getY(i) > lo && P.getY(i) < top;
    for (let i = 0; i < I.length; i += 3) if (!(inn(I[i]) && inn(I[i + 1]) && inn(I[i + 2]))) out.push(I[i], I[i + 1], I[i + 2]); return (c[a] = reindex(g, out));
  }
  /* uploaded artwork: printed into the cloth itself (projected from the front, back or side), so it follows every fold,
     shows the weave through it and is lit like the rest of the shirt. Sleeve prints wait for later. */
  prints(k, g, list, fig) {
    const box = new THREE.Box3(), out = [], main = g.parts.find(q => q.name === 'cloth') || g.parts[0]; for (const q of g.parts) box.union(new THREE.Box3().setFromBufferAttribute(q.geometry.attributes.position));
    for (const gr of list) {
      const tx = graphicTexture(gr.img); if (!tx) continue; const place = gr.place || 'front'; if (place.endsWith('sleeve')) continue; tx.anisotropy = 8;
      const img = tx.image, w = Math.min(0.6, Math.max(0.02, (+gr.widthCm || 24) / 100)), h = w * (img.naturalHeight || img.height) / (img.naturalWidth || img.width);
      const top = k === 'top' ? box.max.y - (fig === 'man' ? 0.05 : 0.045) : box.max.y - 0.02;
      const y = gr.y != null && gr.y !== '' ? top - +gr.y / 100 : (k === 'top' ? top - ({ chest: 0.16, center: 0.3, low: 0.46 }[gr.pos || 'chest'] || 0.16) : top - 0.12);
      const dir = { front: [0, 1], back: [0, -1], 'left-side': [1, 0], 'right-side': [-1, 0] }[place] || [0, 1], x = (+gr.x || 0) / 100;
      const pos = new THREE.Vector3(dir[1] ? x * dir[1] : dir[0] * box.max.x, y, dir[1] ? (dir[1] > 0 ? box.max.z : box.min.z) : x * -dir[0]);
      const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, Math.atan2(dir[0], dir[1]), -(+gr.rot || 0) * Math.PI / 180, 'YXZ'));
      out.push({ tex: tx, m: new THREE.Matrix4().compose(pos, q, new THREE.Vector3(w, h, 0.2)).invert(), main });
    }
    return out;
  }
}
// a hat's shape where it really sits (it is a little larger over a scarf)
const GROWN = new WeakMap();
function grown(g, obj) { if (GROWN.has(g)) return GROWN.get(g); obj.updateWorldMatrix(true, true); const c = obj.children[0], m = new THREE.Matrix4().compose(obj.position, obj.quaternion, obj.scale); if (c && c.isGroup) m.multiply(new THREE.Matrix4().compose(c.position, c.quaternion, c.scale)); const n = new THREE.BufferGeometry(); n.setAttribute('position', g.attributes.position.clone().applyMatrix4(m)); n.setIndex(g.index); GROWN.set(g, n); return n; }
const reindex = (g, out) => { const n = new THREE.BufferGeometry(); for (const k in g.attributes) n.setAttribute(k, g.attributes[k]); n.setIndex(out); return n; };
const BEL = new WeakMap();
function below(g, y) { let c = BEL.get(g); if (!c) BEL.set(g, c = {}); if (c[y]) return c[y]; const P = g.attributes.position, I = g.index.array, out = []; for (let i = 0; i < I.length; i += 3) if (P.getY(I[i]) >= y || P.getY(I[i + 1]) >= y || P.getY(I[i + 2]) >= y) out.push(I[i], I[i + 1], I[i + 2]); return (c[y] = reindex(g, out)); }
