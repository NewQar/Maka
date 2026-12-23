// The cloth. One material per fabric, at true size: the weave tiles (tools/v2/stage/tiles.py) are laid on the garment's
// own cloth coordinates in metres, and each garment's baked maps (stitching, seams, folds, embroidery) go on top.
import * as THREE from 'three';
import { studioPatch, studioU } from './studio.js';

/* tile: how many metres one weave tile covers. yarn: distance between two yarns or ribs (the weave fades out before it could shimmer).
   bump: how deep the weave looks. tone: how much light and dark there is between yarns. macro: slow unevenness of real cloth. */
export const FABRIC = {
  jersey:  { tile: .024, yarn: .00075, bump: 1.3, tone: 1.7, macro: .30, grain: 1.6, rough: .93, sheen: .30, sheenRough: .55 },
  rib:     { tile: .026, yarn: .0033,  bump: 1.2, tone: 1.1, macro: .25, rough: .93, sheen: .30, sheenRough: .55 },
  twill:   { tile: .024, yarn: .0010,  bump: 1.0, tone: 1.5, macro: .45, rough: .86, sheen: .16, sheenRough: .5 },
  denim:   { tile: .026, yarn: .0019,  bump: .60, tone: 1.0, macro: 1.0, rough: .90, sheen: .10, sheenRough: .5, weft: .236 },
  canvas:  { tile: .021, yarn: .0010,  bump: 1.1, tone: 1.6, macro: .65, rough: .90, sheen: .12, sheenRough: .5 },
  linen:   { tile: .022, yarn: .00085, bump: 1.0, tone: 1.3, macro: 1.0, rough: .90, sheen: .14, sheenRough: .5 },
  nylon:   { tile: .016, yarn: .0005,  bump: .35, tone: .6,  macro: .5, grain: .4, rough: .56, sheen: .12, sheenRough: .4, spec: .5 },
  fleece:  { tile: .019, yarn: .0011,  bump: .5, tone: .8, macro: .4, grain: 1.7, rough: .97, sheen: .55, sheenRough: .6 },
  felt:    { tile: .022, yarn: .0011,  bump: .40, tone: 1.2, macro: .8, rough: .98, sheen: .45, sheenRough: .65 },
  corduroy:{ file: 'cord', tile: .0208, yarn: .0026, bump: .90, tone: 1.1, macro: .6, rough: .95, sheen: .55, sheenRough: .45 },
  knit:    { tile: .034, yarn: .0034,  bump: 1.2, tone: 1.2, macro: .7, rough: .97, sheen: .45, sheenRough: .6 },
  leather: { tile: .040, yarn: .0010,  bump: .30, tone: .6,  macro: .6, grain: 0.1, rough: .48, sheen: 0, spec: 1 },
  rubber:  { tile: .040, yarn: .0010,  bump: .05, tone: .2,  macro: .3, grain: 0.1, rough: .58, sheen: 0, spec: .9, file: 'leather' },
  plastic: { tile: .040, yarn: .0010,  bump: 0,   tone: 0,   macro: 0, grain: 0,  rough: .32, sheen: 0, spec: 1, file: 'leather' },
  metal:   { tile: .040, yarn: .0010,  bump: .02, tone: .1,  macro: .2, grain: 0, rough: .32, sheen: 0, spec: 1, metal: 1, file: 'leather' }
};
for (const k in FABRIC) FABRIC[k].file ||= k;
FABRIC.cord = FABRIC.corduroy; FABRIC.satin = { ...FABRIC.nylon, rough: .32 }; FABRIC.cotton = FABRIC.jersey;
const SMOOTH = new Set(['metal', 'plastic', 'rubber']);   // their grain is too faint to see, so no picture is fetched for them
const DIR = '/models/v2/fabric/', BUST = '?v=5';
const loadImg = src => new Promise((res, rej) => { const im = new Image(); im.onload = () => res(im); im.onerror = () => rej(new Error('missing ' + src)); im.src = src; });

/* ---------- weave tiles: height + tone picture -> slope, slope, tone, height ---------- */
const tiles = {};
function flat() { const t = new THREE.DataTexture(new Uint8Array([128, 128, 128, 128]), 1, 1); t.needsUpdate = true; return t; }
let FLAT = null; const flatTex = () => FLAT || (FLAT = flat());
export function tile(name) {
  return tiles[name] || (tiles[name] = loadImg(DIR + name + '.webp' + BUST).then(im => {
    const N = im.naturalHeight, c = document.createElement('canvas'); c.width = N * 2; c.height = N; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0); const s = g.getImageData(0, 0, N * 2, N).data;
    const o = new Uint8Array(N * N * 4), w = N * 2, h = (x, y) => s[(((y + N) % N) * w + (x + N) % N) * 4], cl = v => v < 0 ? 0 : v > 255 ? 255 : v;
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const i = (y * N + x) * 4; o[i] = cl(128 + (h(x - 1, y) - h(x + 1, y)) * 1.1); o[i + 1] = cl(128 + (h(x, y - 1) - h(x, y + 1)) * 1.1); o[i + 2] = s[(y * w + N + x) * 4]; o[i + 3] = h(x, y); }
    const t = new THREE.DataTexture(o, N, N); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 16; t.needsUpdate = true; return t;
  }).catch(e => { console.warn(e.message); return flatTex(); }));
}
/* ---------- a garment's own maps ---------- */
const maps = {};
// phones get the big embroidery pictures at half size: still finer than their screens, a quarter of the memory
const CAP = typeof matchMedia === 'function' && matchMedia('(max-width: 900px)').matches ? 2048 : 4096;
const fitTex = im => { const m = Math.max(im.naturalWidth, im.naturalHeight); if (m <= CAP) return im; const c = document.createElement('canvas'), k = CAP / m; c.width = im.naturalWidth * k; c.height = im.naturalHeight * k; const g = c.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(im, 0, 0, c.width, c.height); return c; };
export function map(url, srgb) {
  return maps[url] || (maps[url] = loadImg(url).then(im => { const t = new THREE.Texture(fitTex(im)); t.flipY = false; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.anisotropy = 16; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t; })
    .catch(e => { console.warn(e.message); return null; }));
}

const VARY = 'varying vec2 vM; varying vec2 vA; varying float vAo; varying float vTrim; varying vec3 vP; varying vec3 vO;\n';
const FRAG = `
uniform sampler2D uWeave, uMacro; uniform float uTile, uYarn, uBump, uTone, uMac, uGrain, uWeft, uSeed, uStill, uScale, uPx; uniform vec3 uInside, uTrim;
#ifdef M_COLOR
  uniform sampler2D mColor;
#endif
#ifdef M_DETAIL
  uniform sampler2D mDetail;
#endif
#ifdef M_NRM
  uniform sampler2D mNrm; uniform float uNrm;
#endif
#ifdef M_ROUGH
  uniform sampler2D mRough;
#endif
#ifdef M_ALPHA
  uniform sampler2D mAlpha;
#endif
#ifdef PATTERN
  uniform sampler2D uPat; uniform float uPatS;
#endif
#ifdef PRINTS
  uniform sampler2D uPr[PRINTS]; uniform mat4 uPrM[PRINTS];
  void print1(inout vec3 c, sampler2D t, mat4 m){ vec3 q = (m * vec4(vP, 1.)).xyz; vec3 d = normalize(vec3(m[0][2], m[1][2], m[2][2]));
    vec2 uv = q.xy + .5; vec2 gx = dFdx(uv), gy = dFdy(uv); if (abs(q.x) < .5 && abs(q.y) < .5 && abs(q.z) < 1. && dot(normalize(vO), d) > .12) { vec4 p = textureGrad(t, uv, gx, gy); c = mix(c, p.rgb, p.a * .97); } }
#endif
#ifdef BAND
  uniform sampler2D uBandT, uBandL; uniform vec4 uBand; // mean hem height, shoots round the hem, start, height
  void band(inout vec3 c){ if (vP.y > uBand.x + .16 || dot(vO.xz, vP.xz) <= 0. || abs(vP.x) > .29) return; float t = atan(vP.z, vP.x) / 6.2831853 + .5; vec4 l = texture2D(uBandL, vec2(t, .5)); float v = (vP.y - uBand.x - l.r - uBand.z) / uBand.w;
    vec2 tx = normalize(vec2(-vP.z, vP.x)); vec3 gx = dFdx(vP), gy = dFdy(vP); vec2 k = vec2(1. / .0265, 1. / uBand.w); if (v > 0. && v < 1.) { vec4 p = textureGrad(uBandT, vec2(t * uBand.y + l.g, v), vec2(dot(gx.xz, tx), gx.y) * k, vec2(dot(gy.xz, tx), gy.y) * k); c = mix(c, p.rgb, p.a); } }
#endif
vec4 gW, gQ, gG; float gNear;
mat3 clothFrame(vec3 p, vec3 n, vec2 uv){ vec3 q0 = dFdx(p), q1 = dFdy(p); vec2 a = dFdx(uv), b = dFdy(uv); vec3 q1p = cross(q1, n), q0p = cross(n, q0); vec3 T = q1p * a.x + q0p * b.x, B = q1p * a.y + q0p * b.y; float d = max(dot(T,T), dot(B,B)); float s = d == 0. ? 0. : inversesqrt(d); return mat3(T*s, B*s, n); }
`;
const COLOR = `
  #ifdef M_ALPHA
    if (texture2D(mAlpha, vA).g < mix(.5, uSeed * .96 + .02, uStill)) discard;
  #endif
  vec2 mm = vM * uScale; vec2 wv = mm / uTile; gW = texture2D(uWeave, wv); gQ = texture2D(uMacro, mm / .6);
  gG = texture2D(uMacro, mm / .19 + .37);   // the fine cotton grain you still see from two steps away
  // how big a pixel is on the cloth here: the weave fades before single yarns get too fine to draw cleanly
  gNear = 1. - smoothstep(.22, .55, vViewPosition.z * uPx / (uYarn * clamp(dot(normalize(vNormal), normalize(vViewPosition)) * (gl_FrontFacing ? 1. : -1.), .4, 1.)));
  vec3 base = diffuseColor.rgb;
  #ifdef M_COLOR
    vec4 cm = texture2D(mColor, vA);
    #ifdef TINT
      base = mix(cm.rgb, base * clamp(cm.r / .2, .3, 1.8) + .004, smoothstep(.35, .75, (cm.r - max(cm.g, cm.b)) / max(cm.r, .004)) * smoothstep(.004, .02, cm.r));
    #else
      base = cm.rgb;
    #endif
  #endif
  if (vTrim > .5) base = uTrim;
  #ifdef PATTERN
    #ifdef METRIC
      vec2 pu = vec2(mm.x, -mm.y) * uPatS;
    #else
      vec2 pu = vec2(vP.x, -vP.y) * uPatS;
    #endif
    { vec4 pc = texture2D(uPat, pu); base = mix(base, pc.rgb, pc.a); }
  #endif
  #ifdef BAND
    band(base);
  #endif
  #ifdef PRINTS
    print1(base, uPr[0], uPrM[0]);
    #if PRINTS > 1
      print1(base, uPr[1], uPrM[1]);
    #endif
    #if PRINTS > 2
      print1(base, uPr[2], uPrM[2]);
    #endif
    #if PRINTS > 3
      print1(base, uPr[3], uPrM[3]);
    #endif
  #endif
  float tw = (gW.b - .5) * mix(.25, 1., gNear), tm = gQ.b - .5 + (gG.b - .5) * uGrain * (1. - .7 * gNear);
  if (vTrim < .5) {
    #ifdef DENIM
      // blue warp over white weft. The two are balanced so that from a distance the cloth is exactly the chosen colour.
      float f = clamp(tw + uWeft, 0., 1.); vec3 W = vec3(.80, .79, .74); vec3 room3 = (1. - .30) * (1. - uWeft) * base / max(uWeft * (W - base), vec3(.02));
      float k = clamp(min(room3.r, min(room3.g, room3.b)) + .10, .12, .85); vec3 we = mix(base, W, k), wa = max(base * .22, (base - uWeft * we) / (1. - uWeft));
      base = mix(wa, we, mix(uWeft, f, uTone)) ; // long uneven streaks down the warp, the way ring-spun denim fades
      float st = texture2D(uMacro, mm * vec2(2.6, .22)).b - .5; base *= 1. + tm * uMac * .7 + st * uMac * 1.5;
    #else
      base *= max(.2, 1. + tw * uTone * 1.7) * (1. + tm * uMac * 1.3);
    #endif
  }
  #ifdef M_DETAIL
    base *= texture2D(mDetail, vA).g;
  #endif
  if (!gl_FrontFacing) base = uInside * (1. + tw * uTone);
  diffuseColor.rgb = base;`;
const ROUGH = `float roughnessFactor = roughness;
  #ifdef M_ROUGH
    roughnessFactor = texture2D(mRough, vA).g;
  #endif
  roughnessFactor = clamp(roughnessFactor + (.5 - gW.a) * .10 * gNear, .06, 1.);`;
const NORMAL = `
  { vec3 N0 = normal; mat3 fw = clothFrame(-vViewPosition, N0, vM * uScale); vec2 w = (gW.rg * 2. - 1.) * uBump * 1.5 * gNear + (gQ.rg * 2. - 1.) * uMac * .55 + (gG.rg * 2. - 1.) * uGrain * .22 * (1. - .75 * gNear);
    vec3 n = N0; 
    #ifdef M_NRM
      vec3 b = texture2D(mNrm, vA).xyz * 2. - 1.; mat3 fa = clothFrame(-vViewPosition, N0, vA); n = N0 * max(b.z, .15) + (fa[0] * b.x - fa[1] * b.y) * uNrm * faceDirection;
    #endif
    normal = normalize(n + (fw[0] * w.x + fw[1] * w.y) * faceDirection); }`;
// soft shade in folds, under arms and hems. Pale cloth bounces light inside a fold, dark cloth doesn't.
const AO = `
  { float ao = clamp(vAo, 0., 1.); ao = gl_FrontFacing ? .28 + .72 * ao : .72 + .28 * ao; vec3 al = diffuseColor.rgb, A = 2.0404*al - .3324, Bq = -4.7951*al + .6417, Cq = 2.7552*al + .6903; vec3 m = max(vec3(ao), ((ao*A + Bq)*ao + Cq)*ao);
    reflectedLight.indirectDiffuse *= m; reflectedLight.directDiffuse *= mix(vec3(1.), m, mix(.45, .15, uStill)); float so = clamp(pow(ao, 1.6), 0., 1.); reflectedLight.indirectSpecular *= so; reflectedLight.directSpecular *= mix(1., so, .5);
    #ifdef USE_SHEEN
      sheenSpecularIndirect *= so; sheenSpecularDirect *= mix(1., so, .5);
    #endif
  }`;

/* opts: fabric, color, rough, sheen, tinted (the colour is the shopper's choice), maps {color,detail,nrm,rough,alpha} already loaded, metric (v2 file: uv in metres), scale (metres per uv unit for old files),
   ao, trim (has a button mask), inside, trimColor, pattern {tex, cm}, prints [{tex, m}] */
export async function cloth(o) {
  const F = FABRIC[o.fabric] || FABRIC.jersey, [weave, macro] = await Promise.all([o.plain || SMOOTH.has(o.fabric) ? flatTex() : tile(F.file), tile('macro')]);
  const base = new THREE.Color(o.color || '#888888').multiplyScalar(o.shade || 1), lum = base.r * .3 + base.g * .59 + base.b * .11, inside = new THREE.Color(o.inside || o.color || '#888888'); if (!o.inside) inside.multiplyScalar(.9);
  const m = new THREE.MeshPhysicalMaterial({ color: base, roughness: o.rough ?? F.rough, metalness: F.metal || 0, specularIntensity: F.spec ?? .32, side: THREE.DoubleSide, shadowSide: THREE.DoubleSide });
  // the fuzz on cotton takes the cloth's own colour, so black stays black and white doesn't glow
  const sh = o.sheen ?? F.sheen; if (sh > .01) { m.sheen = Math.min(1, sh); m.sheenRoughness = F.sheenRough || .5; m.sheenColor = base.clone().lerp(new THREE.Color(1, 1, 1), .25).multiplyScalar(.25 + .55 * Math.sqrt(lum)); }
  const D = m.defines = { ...m.defines }, M = o.maps || {}, U = {
    uWeave: { value: weave }, uMacro: { value: macro }, uTile: { value: F.tile }, uYarn: { value: F.yarn }, uBump: { value: F.bump * (o.bump ?? 1) * (o.maps && o.maps.color ? .4 : 1) }, uTone: { value: o.plain ? 0 : F.tone * (o.maps && o.maps.color ? .35 : 1) }, uMac: { value: F.macro * (o.plain ? .4 : 1) }, uGrain: { value: (o.grain ?? F.grain ?? .9) * (o.plain ? .3 : 1) }, uWeft: { value: F.weft || .25 }, uScale: { value: o.metric ? 1 : (o.scale || 1) },
    uInside: { value: inside }, uTrim: { value: new THREE.Color(o.trimColor || '#e6e1d6') }, uSeed: studioU.uSeed, uStill: studioU.uStill, uPx: studioU.uPx, uNrm: { value: (o.nrm ?? 1) * (o.maps && o.maps.color ? 1.3 : 1.15) } };
  for (const [k, n] of [['color', 'mColor'], ['detail', 'mDetail'], ['nrm', 'mNrm'], ['rough', 'mRough'], ['alpha', 'mAlpha']]) if (M[k]) { D['M_' + k.toUpperCase()] = 1; U[n] = { value: M[k] }; }
  if (Object.keys(D).some(k => k.startsWith('M_'))) D.ATLAS = 1; if (o.metric) D.METRIC = 1; if (o.ao) D.HAS_AO = 1; if (o.trim) D.HAS_TRIM = 1; if (F.weft && !o.plain) D.DENIM = 1; if (M.color && o.tinted) D.TINT = 1;
  if (o.pattern && o.pattern.tex) { D.PATTERN = 1; U.uPat = { value: o.pattern.tex }; U.uPatS = { value: 100 / (o.pattern.cm || 20) }; }
  if (o.band) { const b = o.band; D.BAND = 1; U.uBandT = { value: b.tex }; U.uBandL = { value: b.lut }; U.uBand = { value: new THREE.Vector4(b.mean, b.n, b.from, b.h) }; }
  const pr = (o.prints || []).slice(0, 4); if (pr.length) { D.PRINTS = pr.length; U.uPr = { value: pr.map(p => p.tex) }; U.uPrM = { value: pr.map(p => p.m) }; }
  m.userData.u = U;
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, U); studioPatch(s);
    s.vertexShader = `${VARY}
      #if defined( ATLAS ) && ! defined( USE_UV1 )
        attribute vec2 uv1;
      #endif
      #ifdef HAS_AO
        attribute float _ao;
      #endif
      #ifdef HAS_TRIM
        attribute float _trim;
      #endif\n` + s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      vM = uv; vA = vec2(0.); vAo = 1.; vTrim = 0.; vP = position; vO = normal;
      #ifdef ATLAS
        vA = uv1;
      #endif
      #ifdef HAS_AO
        vAo = _ao;
      #endif
      #ifdef HAS_TRIM
        vTrim = _trim;
      #endif`);
    s.fragmentShader = VARY + s.fragmentShader.replace('#include <common>', '#include <common>\n' + FRAG).replace('#include <map_fragment>', COLOR).replace('#include <roughnessmap_fragment>', ROUGH).replace('#include <normal_fragment_maps>', NORMAL).replace('#include <aomap_fragment>', AO);
  };
  m.customProgramCacheKey = () => 'cloth-v2';
  return m;
}

/* ---------- the mannequin: matte, with a little light passing under the surface ---------- */
export function skin(hex) {
  const m = new THREE.MeshPhysicalMaterial({ color: hex, roughness: .58, specularIntensity: .45, sheen: .30, sheenRoughness: .5, sheenColor: new THREE.Color('#fff0e6') });
  m.onBeforeCompile = s => {
    studioPatch(s); s.fragmentShader = s.fragmentShader
      // light wraps a little further round the form, and turns warmer where it fades out
      .replace('#include <lights_physical_pars_fragment>', THREE.ShaderChunk.lights_physical_pars_fragment.replace('reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );',
        'float ndl = dot( geometryNormal, directLight.direction ); vec3 wr = vec3(.26, .15, .11); vec3 wrapped = clamp((vec3(ndl) + wr) / ((1. + wr) * (1. + wr)), 0., 1.); reflectedLight.directDiffuse += mix(irradiance, wrapped * directLight.color, .75) * BRDF_Lambert( material.diffuseColor );'));
  };
  m.customProgramCacheKey = () => 'skin-v2';
  return m;
}
