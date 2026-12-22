// The fitting room's 3D model: the rigged mannequins (Tall = man, Petite = woman) and the garments draped on them
// with Blender cloth simulation (tools/drape). Tees, hoodies, pants and shorts are real draped garments; hats and
// shoes still come from the drawn-in-code engine and are fitted onto the mannequin's head and feet.
// Shirts and jackets are Awi's own jacket files, draped whole with their buttons and zips (tools/drape/jackets.py).
import { THREE, buildGarment, buildHijabOnly, graphicTexture } from './engine.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DecalGeometry } from 'three/addons/geometries/DecalGeometry.js';
import { makeLeather, leatherReady } from './leather.js';
import { tuckUnder } from './underlayer.js';
import { clone as cloneRig } from 'three/addons/utils/SkeletonUtils.js';

// head and feet of each mannequin (metres), measured from tools/rig/rig*.npz
const FIGS = {
  man: { file: 'mannequin-rigged', suf: 'made', head: { top: 1.903, w: 0.169, dz: 0.03 }, foot: { len: 0.275, x: 0.166, z: 0.035 } },
  woman: { file: 'mannequin-petite', suf: 'petite', head: { top: 1.752, w: 0.145, dz: 0.0565 }, foot: { len: 0.238, x: 0.171, z: 0.035 } }
};
const figKey = f => (f === 'man' ? 'man' : 'woman');
export const figHeight = f => (figKey(f) === 'man' ? 1.903 : 1.752);

// a garment draped with the arms in a set pose brings that pose with it (radians)
const BASEPOSE = {
  man: { 'hoodie-knit': { upperR: [-0.192, 0, -0.1047], upperL: [-0.192, 0, 0.1047], clavR: [0, -0.2094, 0], clavL: [0, 0.2094, 0], foreR: [0.4051, 0.1018, 0.0545], foreL: [0.4051, -0.1018, -0.0545] } }
};   // the woman's clothes are settled with her arms already down, so she needs no set pose

// which draped garment stands in for a product style (null = not draped yet)
export function topAsset(style, p, variant, fig) {
  if (variant === 'tee-classic') return 'tee-classic';
  if (style === 'lstee') return 'lstee';   // long-sleeve tee: the boxy tee with its sleeves carried down to the wrist
  if (style === 'tee') return p && /slim|regular|fitted/i.test(p.fit || '') ? 'tee-classic' : 'tee-clo';
  if (style === 'hoodie') return fig === 'woman' ? 'hoodie-knit' : 'hoodie-clo-down';   // the knit hoodie is the one draped well on Petite
  if (style === 'knit') return 'hoodie-knit';
  if (style === 'longsleeve' || style === 'coach') return 'jacket';
  if (style === 'biker') return 'biker';
  return null;
}
export function bottomAsset(style) {
  if (style === 'shorts') return 'shorts';
  if (['straight', 'wide', 'relaxed', 'denim', 'cargo', 'jogger'].includes(style)) return 'pants';
  return null;
}
export const onHold = (slot, style) => (slot === 'top' ? !topAsset(style) : slot === 'bottom' ? !bottomAsset(style) : false);

/* ---------- fabrics (same look as the 3D lab page) ---------- */
const tl = new THREE.TextureLoader();
const rep = t => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; };
const knitN = rep(tl.load('/models/jersey-normal.jpg')), ribN = rep(tl.load('/models/rib-normal.jpg'));
let knitDet = null, knitNorm = null;
function heather() {
  const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d'), im = g.createImageData(512, 512);
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const v = new Float32Array(512 * 512); for (let i = 0; i < v.length; i++) v[i] = rnd();
  for (let y = 0; y < 512; y++) for (let x = 0; x < 512; x++) {
    let a = 0; for (let k = -3; k <= 3; k++) a += v[((y + k + 512) % 512) * 512 + x]; a /= 7;
    const n = 233 + (a - 0.5) * 44 + (v[y * 512 + x] - 0.5) * 14, i = (y * 512 + x) * 4;
    im.data[i] = im.data[i + 1] = im.data[i + 2] = Math.max(0, Math.min(255, n)); im.data[i + 3] = 255;
  }
  g.putImageData(im, 0, 0); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return rep(t);
}
let HEATHER = null;
const STITCH = `
    sh2 += 0.45 * (line(vSeam.x, 0.015, 0.0009) + line(vSeam.x, 0.022, 0.0009)) * dash(vM.x, 0.0035) + 0.25 * line(vSeam.x, 0.0, 0.002);
    sh2 += 0.4 * (line(vSeam.y, 0.004, 0.0009) + line(vSeam.y, 0.036, 0.0009)) * dash(vM.x, 0.0035) + 0.25 * line(vSeam.y, 0.04, 0.002);
    sh2 += 0.45 * line(vSeam.z, 0.0, 0.0009) * dash(vM.y + vM.x, 0.0035);
    sh2 += 0.25 * line(vSeam.w, 0.0, 0.0016) + 0.35 * line(vSeam.w, 0.006, 0.0008) * dash(vM.y, 0.0035);`;
// a print laid over the garment, projected from the front (pattern image + size in cm)
function withPattern(m, pat) {
  if (!pat || !pat.tex) return m;
  const prev = m.onBeforeCompile;
  m.onBeforeCompile = sh => {
    if (prev) prev(sh);
    sh.uniforms.patMap = { value: pat.tex }; sh.uniforms.patScale = { value: 100 / (pat.cm || 20) };
    sh.vertexShader = 'varying vec3 vPos;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vPos = position;');
    sh.fragmentShader = 'uniform sampler2D patMap; uniform float patScale; varying vec3 vPos;\n' + sh.fragmentShader.replace('#include <map_fragment>',
      '#include <map_fragment>\n { vec2 pu = vec2(vPos.x, -vPos.y) * patScale; vec4 pc = texture2D(patMap, pu); diffuseColor.rgb = mix(diffuseColor.rgb, pc.rgb, pc.a); }');
  };
  m.customProgramCacheKey = () => 'pat-' + (m.type) + (prev ? prev.toString().length : '0');
  return m;
}
const REPEAT = { 'tee-clo': 220, lstee: 220, 'tee-classic': 110, 'hoodie-clo-down': 0.15, jacket: 0.15 };
// shirts and jackets: woven cloth with buttons in their own colour, a lining on the inside and corduroy ribs
function woven(color, fabric, p, asset) {
  const nylon = fabric === 'nylon' || fabric === 'satin' || fabric === 'leather', cord = /cord/.test(fabric || ''), kn = knitN.clone(); kn.needsUpdate = true; kn.repeat.set(REPEAT[asset], REPEAT[asset]);
  const m = new THREE.MeshPhysicalMaterial({ color, roughness: nylon ? 0.5 : 0.94, specularIntensity: nylon ? 0.55 : 0.15, sheen: nylon ? 0.15 : 0.5, sheenRoughness: 0.6, sheenColor: new THREE.Color(0x9a9a9a),
    normalMap: kn, normalScale: new THREE.Vector2(nylon ? 0.05 : 0.22, nylon ? 0.05 : 0.22), side: THREE.DoubleSide });
  const own = p && /^#[0-9a-f]{6}$/i.test(p.buttonColor || '') ? p.buttonColor : null;
  const btn = new THREE.Color(own || (nylon || fabric === 'denim' ? '#b9b3a6' : '#e6e1d6')), lin = new THREE.Color((p && p.lining) || color); if (!(p && p.lining)) lin.multiplyScalar(0.8);
  m.onBeforeCompile = sh => {
    sh.uniforms.btnC = { value: btn }; sh.uniforms.linC = { value: lin }; sh.uniforms.cordK = { value: cord ? 1 : 0 };
    sh.vertexShader = 'attribute float _trim; attribute float _ao; varying float vAo; varying float vTrim; varying vec2 vCm;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vTrim = _trim; vAo = _ao; vCm = uv / 743.0;');
    sh.fragmentShader = 'uniform vec3 btnC; uniform vec3 linC; uniform float cordK; varying float vAo; varying float vTrim; varying vec2 vCm;\n' + sh.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
      if (vTrim > 0.5) diffuseColor.rgb = btnC;
      else {
        if (!gl_FrontFacing) diffuseColor.rgb = linC;
        float w = vCm.x / 0.0045, soft = clamp(1.0 - fwidth(w) * 1.6, 0.0, 1.0);
        diffuseColor.rgb *= 1.0 - cordK * soft * 0.42 * pow(abs(cos(3.14159 * w)), 3.0);
      }
      diffuseColor.rgb *= mix(0.25, 1.0, smoothstep(0.2, 0.95, vAo));`);
  };
  m.customProgramCacheKey = () => 'woven';
  return m;
}
function material(kind, color, pat, asset, r) {
  let m;
  if (kind === 'leather') return makeLeather(color);
  if (kind === 'woven') return withPattern(woven(color, r && r.fabric, r && r.p, asset), pat);
  if (kind === 'knit') {
    if (!knitDet) { knitDet = tl.load('/models/knit-detail.jpg'); knitDet.colorSpace = THREE.SRGBColorSpace; knitDet.anisotropy = 8; knitNorm = tl.load('/models/knit-normal.jpg'); knitNorm.anisotropy = 8; }
    m = new THREE.MeshPhysicalMaterial({ color, map: knitDet, normalMap: knitNorm, normalScale: new THREE.Vector2(0.9, 0.9), roughness: 0.95, specularIntensity: 0.08,
      sheen: 0.8, sheenRoughness: 0.6, sheenColor: new THREE.Color(0x9a9a9a), side: THREE.DoubleSide });
  } else if (kind === 'pants') {
    if (!HEATHER) HEATHER = heather();
    m = new THREE.MeshPhysicalMaterial({ color, map: HEATHER, roughness: 1, specularIntensity: 0.2, sheen: 1, sheenRoughness: 0.6,
      sheenColor: new THREE.Color(0x9a9a9a), normalMap: knitN, normalScale: new THREE.Vector2(0.8, 0.8), side: THREE.DoubleSide });
    m.onBeforeCompile = sh => {
      sh.uniforms.ribMap = { value: ribN };
      sh.vertexShader = 'attribute vec4 _seam; varying vec4 vSeam; varying vec2 vM;\n' + sh.vertexShader.replace('#include <uv_vertex>', '#include <uv_vertex>\n vSeam = _seam; vM = uv;');
      sh.fragmentShader = 'uniform sampler2D ribMap; varying vec4 vSeam; varying vec2 vM;\n' +
        `float line(float d, float d0, float w){ float a = fwidth(d) + 1e-5; return 1.0 - smoothstep(w * 0.5, w * 0.5 + a, abs(d - d0)); }
         float dash(float s, float len){ float f = fract(s / len); float a = fwidth(s / len) + 1e-4; return smoothstep(0.0, a, f - 0.15) * (1.0 - smoothstep(0.0, a, f - 0.75)); }
        ` + sh.fragmentShader
          .replace('#include <map_fragment>', `
            vec4 heatherC = texture2D(map, vM * 5.0); diffuseColor.rgb *= heatherC.rgb / 0.92;
            float sh2 = 0.0; ${STITCH}
            diffuseColor.rgb *= 1.0 - clamp(sh2, 0.0, 0.6);`)
          .replace('#include <normal_fragment_maps>', `
            #ifdef USE_NORMALMAP_TANGENTSPACE
              vec2 tw = mat2(0.7071, -0.7071, 0.7071, 0.7071) * vM * 8.0;
              vec3 mapN = texture2D(normalMap, tw).xyz * 2.0 - 1.0; mapN.xy *= 0.6;
              normal = normalize(tbn * mapN);
            #endif`);
    };
  } else {   // CLO tees and hoodie: their own folds, a fine knit on their UVs (each file has its own UV scale)
    const kn = knitN.clone(); kn.needsUpdate = true; const rr = REPEAT[asset] || 60; kn.repeat.set(rr, rr);
    m = new THREE.MeshPhysicalMaterial({ color, roughness: 0.92, specularIntensity: 0.12, sheen: 0.6, sheenRoughness: 0.6, sheenColor: new THREE.Color(0x9a9a9a),
      normalMap: kn, normalScale: new THREE.Vector2(0.25, 0.25), side: THREE.DoubleSide });
    // soft contact shadows baked into the garment file (under the arms, inside the hood, in deep folds)
    m.onBeforeCompile = sh => {
      sh.vertexShader = 'attribute float _ao; varying float vAo;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vAo = _ao;');
      sh.fragmentShader = 'varying float vAo;\n' + sh.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n diffuseColor.rgb *= mix(0.4, 1.0, smoothstep(0.2, 0.9, vAo));');
    };
    m.customProgramCacheKey = () => 'clo-ao';
  }
  return withPattern(m, pat);
}
const KIND = { 'tee-classic': 'clo', 'tee-clo': 'clo', lstee: 'clo', 'hoodie-clo-down': 'clo', jacket: 'woven', biker: 'leather', 'hoodie-knit': 'knit', pants: 'pants', shorts: 'pants' };

/* ---------- mannequins ---------- */
const loader = new GLTFLoader(), figCache = {}, garCache = {};
const skinMat = new THREE.MeshPhysicalMaterial({ color: 0xd29a75, roughness: 0.6, clearcoat: 0.05, clearcoatRoughness: 0.4 });
async function loadFig(f) {
  if (figCache[f]) return figCache[f];
  return (figCache[f] = (async () => {
    const g = await loader.loadAsync(`/models/${FIGS[f].file}.glb`), o = { root: g.scene, bone: {}, body: null };
    o.root.traverse(c => { if (c.isBone) o.bone[c.name] = c; if (c.isSkinnedMesh) { c.material = skinMat; c.castShadow = c.receiveShadow = true; c.frustumCulled = false; o.body = c; } });
    return o;
  })());
}
function geomOf(name, f) {
  const key = name + ':' + f;
  if (!garCache[key]) garCache[key] = loader.loadAsync(`/models/${name}-${FIGS[f].suf}.glb`).then(g => { let m; g.scene.traverse(o => { if (o.isSkinnedMesh) m = o; }); if (!m.geometry.attributes.normal) m.geometry.computeVertexNormals(); return m; });
  return garCache[key];
}

// The stage: one mannequin with its garments. build() swaps everything in one go so nothing half-dressed shows.
const WHOLE = new WeakMap(), CUTS = new WeakMap();   // the full body shape, and the versions with the chest left out
export class Wardrobe3D {
  // opts.clone: a private copy of the mannequin (for still pictures), so the live stage is untouched
  constructor(parent, opts = {}) {
    this.group = new THREE.Group(); parent.add(this.group); this.fig = null; this.slots = {}; this.hijab = null; this.seq = 0;
    this.own = !!opts.clone; this.skin = this.own ? skinMat.clone() : skinMat; this.copies = {};
  }
  setSkin(hex) { this.skin.color.set(hex); }
  hideBody(on = true) { if (this.fig) this.fig.body.visible = !on; }
  async figObj(f) {
    const o = await loadFig(f);
    if (!this.own) return o;
    if (!this.copies[f]) {
      const c = { root: cloneRig(o.root), bone: {}, body: null };
      c.root.traverse(n => { if (n.isBone) c.bone[n.name] = n; if (n.isSkinnedMesh) { n.material = this.skin; n.frustumCulled = false; c.body = n; } });
      this.copies[f] = c;
    }
    return this.copies[f];
  }
  async setFigure(fig, hijabHex) {
    const f = figKey(fig), o = await this.figObj(f);
    if (this.fig !== o) {
      if (this.fig) this.group.remove(this.fig.root);
      this.fig = o; this.figName = f; this.group.add(o.root);
      for (const k in this.slots) this.clear(k);
    }
    if (this.hijab) { this.group.remove(this.hijab); this.hijab = null; }
    if (fig === 'hijab') { this.hijab = this.onHead(buildHijabOnly(hijabHex), 1.664 * 0.95, -0.012 * 0.95, 0.158 * 0.95); this.group.add(this.hijab); }
    this.applyPose();
  }
  clear(k) { const o = this.slots[k]; if (o) { this.group.remove(o.obj); o.dispose && o.dispose(); } this.slots[k] = null; }
  // r: { style, color (hex or {hex, pattern}), fabric, p } from the page, or null
  async wear(k, r, sig) {
    const my = ++this.seq; this.want = this.want || {}; this.want[k] = sig;
    if (!r) { this.clear(k); this.applyPose(); return { ok: true }; }
    const f = this.figName;
    if (k === 'top' || k === 'bottom') {
      const name = k === 'top' ? topAsset(r.style, r.p, r.variant, f) : bottomAsset(r.style);
      if (!name) { this.clear(k); this.applyPose(); return { ok: false, held: true }; }
      const src = await geomOf(name, f); if (KIND[name] === 'leather') await leatherReady(); if (this.want[k] !== sig || this.figName !== f) return { ok: false, stale: true };
      const hex = typeof r.color === 'object' ? r.color.hex : r.color;
      const pat = typeof r.color === 'object' && r.color.pattern ? { tex: graphicTexture(r.color.pattern), cm: r.p && r.p.patternCm } : null;
      if (pat && pat.tex) { pat.tex.wrapS = pat.tex.wrapT = THREE.RepeatWrapping; pat.tex.needsUpdate = true; }
      const mesh = new THREE.SkinnedMesh(src.geometry, material(KIND[name], hex, pat, name, r));
      mesh.castShadow = true; mesh.receiveShadow = false; mesh.material.shadowSide = THREE.FrontSide; mesh.frustumCulled = false;   // no self-shadow: it shows as blotches on two-sided cloth
      mesh.bind(new THREE.Skeleton(this.fig.body.skeleton.bones, src.skeleton.boneInverses), this.fig.body.bindMatrix);
      const obj = new THREE.Group(); obj.add(mesh); obj.userData.asset = name;
      this.clear(k); this.slots[k] = { obj, mesh, full: src.geometry, dispose: () => { mesh.material.dispose(); } };
      this.group.add(obj); this.applyPose();
      if (r.p && r.p.graphics && r.p.graphics.length) this.addGraphics(k, mesh, r.p.graphics);
      return { ok: true };
    }
    // hats and shoes: drawn in code at the old figure's size, then fitted to this mannequin
    const g = buildGarment(k, r.style, r.color, r.fabric, r.p, 'man');
    const obj = k === 'hat' ? this.onHead(g, 1.664, -0.012, 0.158, this.hijab ? 1.1 : 1) : this.onFeet(g);
    this.clear(k); this.slots[k] = { obj, dispose: () => obj.traverse(o => { if (o.geometry) o.geometry.dispose(); }) };
    this.group.add(obj); return { ok: true };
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
  // pants stop just above the top's hem, so they can't poke through it
  tuck() {
    const t = this.slots.top, b = this.slots.bottom; if (!b || !b.full) return;
    b.mesh.geometry = t && t.full ? tuckUnder(b.full, t.full, t.obj.userData.asset === 'biker' ? 0.035 : undefined)   // a short jacket: the pants reach a little higher under it
      : b.full;
  }
  // under a zipped or buttoned jacket the chest is left out, so no skin shows through the front opening
  underJacket() {
    const b = this.fig && this.fig.body; if (!b) return;
    const a = this.slots.top && this.slots.top.obj.userData.asset, man = this.figName === 'man', full = WHOLE.get(b) || (WHOLE.set(b, b.geometry), b.geometry);
    const top = a === 'biker' ? (man ? 1.5 : 1.385) : a === 'jacket' ? (man ? 1.36 : 1.25) : 0;
    if (!top) { b.geometry = full; return; }
    let cut = CUTS.get(full); if (!cut) CUTS.set(full, cut = {});
    if (!cut[a]) {
      const P = full.attributes.position, I = full.index.array, out = [], lo = man ? 1.0 : 0.95, inn = i => Math.abs(P.getX(i)) < 0.13 && P.getY(i) > lo && P.getY(i) < top;
      for (let i = 0; i < I.length; i += 3) if (!(inn(I[i]) && inn(I[i + 1]) && inn(I[i + 2]))) out.push(I[i], I[i + 1], I[i + 2]);
      const g = new THREE.BufferGeometry(); for (const k in full.attributes) g.setAttribute(k, full.attributes[k]); g.setIndex(out); cut[a] = g;
    }
    b.geometry = cut[a];
  }
  applyPose() {
    this.tuck(); this.underJacket();
    const top = this.slots.top && this.slots.top.obj.userData.asset, pose = (BASEPOSE[this.figName] || {})[top] || {};
    for (const n in this.fig.bone) { const r = pose[n] || [0, 0, 0]; this.fig.bone[n].rotation.set(r[0], r[1], r[2]); }
    this.group.updateMatrixWorld(true);
  }
  // uploaded artwork: front/back/side prints projected onto the draped garment (sleeve prints wait for later)
  addGraphics(k, mesh, list) {
    mesh.updateMatrixWorld(true); this.group.updateMatrixWorld(true);
    const pos = mesh.geometry.attributes.position, box = new THREE.Box3().setFromBufferAttribute(pos);
    for (const gr of list) {
      const tx = graphicTexture(gr.img); if (!tx) continue;
      const place = gr.place || 'front'; if (place.endsWith('sleeve')) continue;
      const img = tx.image, w = Math.min(0.6, Math.max(0.02, (+gr.widthCm || 24) / 100)), h = w * (img.naturalHeight || img.height) / (img.naturalWidth || img.width);
      const top = k === 'top' ? box.max.y - (this.figName === 'man' ? 0.05 : 0.045) : box.max.y - 0.02;
      const y = gr.y != null && gr.y !== '' ? top - +gr.y / 100 : (k === 'top' ? top - ({ chest: 0.16, center: 0.3, low: 0.46 }[gr.pos || 'chest'] || 0.16) : top - 0.12);
      const dir = { front: [0, 1], back: [0, -1], 'left-side': [1, 0], 'right-side': [-1, 0] }[place] || [0, 1];
      const x = (+gr.x || 0) / 100;
      const p = new THREE.Vector3(dir[1] ? x * dir[1] : dir[0] * box.max.x, y, dir[1] ? (dir[1] > 0 ? box.max.z : box.min.z) : x * -dir[0]);
      const rot = new THREE.Euler(0, Math.atan2(dir[0], dir[1]), -(+gr.rot || 0) * Math.PI / 180, 'YXZ');
      try {
        const dg = new DecalGeometry(mesh, p, rot, new THREE.Vector3(w, h, 0.3));
        const dm = new THREE.MeshStandardMaterial({ map: tx, transparent: true, roughness: 0.85, polygonOffset: true, polygonOffsetFactor: -4, depthWrite: false });
        const d = new THREE.Mesh(dg, dm); d.renderOrder = 2; this.slots[k].obj.add(d);
      } catch (e) { console.warn('graphic skipped', e); }
    }
  }
}
