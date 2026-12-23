// The photo studio around the 3D model: big softboxes, one soft key light, a soft floor, and a "develop" step.
// While the model turns, every frame is drawn once and stays light. When it stops, the studio keeps adding slightly
// shifted frames (light moved inside its softbox, camera moved inside one pixel) until edges and shadows are as soft as
// in a photo, then it stops completely, so a still page costs no battery.
import * as THREE from 'three';

// what stands behind the model: a pale wall that falls off towards the edges and meets the floor without a line (CSS, so it costs nothing)
export const BACKDROP = 'radial-gradient(75% 58% at 50% 40%, #ebebe9 0%, #dddcda 48%, #c3c2bf 100%)';

/* ---------- lights that stay with the camera ----------
   Turning the view looks like a turntable in a fixed studio, so the back of a jacket is lit as nicely as the front.
   Every material on the stage gets this patch: it turns the reflection picture with the camera. */
const ENV = THREE.ShaderChunk.envmap_physical_pars_fragment
  .replace(/inverseTransformDirection\( (\w+), viewMatrix \)/g, 'studioDir( inverseTransformDirection( $1, viewMatrix ) )');
const DIR = `vec3 studioDir(vec3 d){ vec2 r = normalize(vec2(viewMatrix[0][0], viewMatrix[2][0])); return vec3(d.x * r.x + d.z * r.y, d.y, d.z * r.x - d.x * r.y); }\n`;
export function studioPatch(sh) {
  if (sh.fragmentShader.includes('studioDir')) return;
  sh.fragmentShader = sh.fragmentShader.replace('#include <envmap_physical_pars_fragment>', DIR + ENV);
}
export function adopt(obj) {   // for pieces that come with their own materials (the drawn hats and shoes)
  obj.traverse(o => {
    if (!o.isMesh) return; o.castShadow = o.receiveShadow = true;
    for (const m of [].concat(o.material)) {
      if (!m || !m.isMeshStandardMaterial || m.userData.studio) continue;
      m.userData.studio = true; const prev = m.onBeforeCompile, key = m.customProgramCacheKey;
      m.onBeforeCompile = function (sh, r) { prev && prev.call(this, sh, r); studioPatch(sh); };
      m.customProgramCacheKey = function () { return 'studio|' + (key ? key.call(this) : ''); };
    }
  });
  return obj;
}
// shared by the fabric shaders: a different number for every added frame
export const studioU = { uSeed: { value: 0 }, uStill: { value: 0 }, uPx: { value: 0.001 } };

/* ---------- the room that is reflected: softboxes on a pale cove ---------- */
function room(k0) {
  const s = new THREE.Scene(), box = (w, h, pos, look, hex, k) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, toneMapped: false })); m.material.color.set(hex).multiplyScalar(k * k0);
    m.position.set(...pos); m.lookAt(...look); s.add(m);
  };
  const g = new THREE.SphereGeometry(12, 48, 32), P = g.attributes.position, C = new Float32Array(P.count * 3), c = new THREE.Color(), a = new THREE.Color('#fffdf9'), b = new THREE.Color('#f3eee6');
  for (let i = 0; i < P.count; i++) {
    const y = P.getY(i) / 12, z = P.getZ(i) / 12;
    c.copy(b).lerp(a, THREE.MathUtils.smoothstep(y, -0.3, 0.5)); c.multiplyScalar(y < 0 ? 0.40 + 0.12 * (1 + y) : 0.52 + 0.16 * y + 0.10 * Math.max(0, z));
    C.set([c.r * k0, c.g * k0, c.b * k0], i * 3);
  }
  g.setAttribute('color', new THREE.BufferAttribute(C, 3)); s.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide, toneMapped: false })));
  box(3.2, 4.2, [-4.6, 2.9, 3.8], [0, 0, 0], '#fffbf5', 3.6);     // key softbox, left and a little above
  box(2.6, 5.0, [5.4, 1.0, 2.6], [0, 0, 0], '#f6f8ff', 1.25);     // fill wall, right
  box(1.3, 5.0, [3.6, 2.0, -4.6], [0, 0, 0], '#ffffff', 3.4);     // strip lights behind, for the edges
  box(1.0, 5.0, [-4.6, 1.6, -3.8], [0, 0, 0], '#fffdfa', 2.0);
  box(5.0, 3.0, [0, 6.5, 0.6], [0, 0, 0], '#ffffff', 1.5);        // overhead
  return s;
}

/* ---------- floor: real shadows, plus a soft pool under the feet ---------- */
const CTR = new THREE.Vector3(0, 0.95, 0);
class Contact {
  constructor() {
    const o = { type: THREE.HalfFloatType, depthBuffer: true };
    this.a = new THREE.WebGLRenderTarget(256, 256, o); this.b = new THREE.WebGLRenderTarget(256, 256, { ...o, depthBuffer: false });
    this.size = 1.6; const s = this.size / 2; this.cam = new THREE.OrthographicCamera(-s, s, s, -s, 0.001, 1.2); this.cam.position.set(0, 0, 0); this.cam.up.set(0, 0, 1); this.cam.lookAt(0, 1, 0); this.cam.updateMatrixWorld(true);
    this.mat = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: 'varying float h; void main(){ vec4 w = modelMatrix * vec4(position,1.); h = w.y; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: 'varying float h; void main(){ gl_FragColor = vec4(exp(-max(h,0.)*16.), exp(-max(h,0.)*2.2), 0., 1.); }' });
    this.blur = new THREE.ShaderMaterial({ uniforms: { t: { value: null }, d: { value: new THREE.Vector2() } }, vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy,0.,1.); }',
      fragmentShader: 'varying vec2 v; uniform sampler2D t; uniform vec2 d; void main(){ vec4 s = vec4(0.); float w = 0.; for (int i=-10;i<=10;i++){ float x=float(i); float g=exp(-x*x/42.); s.r += g*texture2D(t, v+d*x).r; s.g += g*texture2D(t, v+d*x*3.).g; w+=g; } gl_FragColor = vec4(s.rg/w,0.,1.); }', depthTest: false, depthWrite: false });
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.blur); this.quad.frustumCulled = false;
  }
  draw(r, scene) {
    const bg = scene.background, ov = scene.overrideMaterial; scene.background = null; scene.overrideMaterial = this.mat;
    r.setRenderTarget(this.a); r.setClearColor(0, 0); r.clear(); const au = r.shadowMap.autoUpdate; r.shadowMap.autoUpdate = false; r.render(scene, this.cam); r.shadowMap.autoUpdate = au; scene.overrideMaterial = ov; scene.background = bg;
    for (let i = 0; i < 2; i++) for (const [s, d, x, y] of [[this.a, this.b, 1, 0], [this.b, this.a, 0, 1]]) { this.blur.uniforms.t.value = s.texture; this.blur.uniforms.d.value.set(x / 256, y / 256); r.setRenderTarget(d); r.render(this.quad, this.cam); }
    r.setRenderTarget(null);
  }
}
function floorMaterial(contact, u) {
  const m = new THREE.ShadowMaterial({ color: '#2a221a' });
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, { uStill: studioU.uStill, uSeed: studioU.uSeed, tC: { value: contact.a.texture }, uK: u.k });
    sh.vertexShader = 'varying vec3 vW;\n' + sh.vertexShader.replace('#include <fog_vertex>', '#include <fog_vertex>\n vW = (modelMatrix * vec4(position,1.)).xyz;');
    sh.fragmentShader = 'uniform float uStill, uSeed; uniform sampler2D tC; uniform vec3 uK; varying vec3 vW;\n' + sh.fragmentShader.replace(/gl_FragColor = vec4\([^;]*;/, `
      float key = 0.;
      #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
        // wide soft edge that opens up with the distance from the feet, like a real softbox
        vec4 sc = vDirectionalShadowCoord[0]; float rr = mix(.012, .085, smoothstep(.15, 1.1, length(vW.xz))) * mix(1., .6, uStill), an = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))) + uSeed) * 6.2831853;
        for (int i = 0; i < 18; i++) { float q = sqrt((float(i) + .5) / 18.), t = float(i) * 2.399963 + an; vec2 uv = sc.xy / sc.w + vec2(cos(t) * 2., sin(t)) * q * rr; key += (uv.x < 0. || uv.y < 0. || uv.x > 1. || uv.y > 1.) ? 0. : 1. - step(sc.z / sc.w - .002, unpackRGBAToDepth(texture2D(directionalShadowMap[0], uv))); }
        key /= 18.;
      #endif
      vec2 cu = vec2(-vW.x, vW.z) / ${contact.size.toFixed(2)} + .5; vec2 c = texture2D(tC, cu).rg;
      float far = 1. - smoothstep(.35, 1.5, length(vW.xz));
      float a = key * uK.x * mix(.65, 1., uStill) * far + c.r * uK.y + c.g * uK.z * far;
      gl_FragColor = vec4(color, clamp(a, 0., .82));`);
  };
  return m;
}

/* ---------- tone: colours stay true to the product hex, whites roll off softly instead of blowing out ----------
   (Khronos "PBR Neutral" curve, made for product pictures, with an earlier and softer shoulder.) */
const TONE = `
vec3 tone(vec3 c){ c = max(c * uExp, 0.); float x = min(c.r, min(c.g, c.b)); float o = x < .08 ? x - 6.25*x*x : .04; c -= o * .12;
  float p = max(c.r, max(c.g, c.b)); const float s = .66; if (p > s) { float d = 1. - s; float np = 1. - d*d/(p + d - s); c *= np / p; float g = 1. - 1./(.12*(p - np) + 1.); c = mix(c, vec3(np), g); } return c; }
vec4 pre(vec4 t){ float a = clamp(t.a, 0., 1.); return a < .0005 ? vec4(0.) : vec4(tone(t.rgb / a) * a, a); }`;
const VS = 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }';
const R2 = (n, a, b) => [(0.5 + n * a) % 1, (0.5 + n * b) % 1];

export class Studio {
  constructor({ samples = 48, maxRatio = 2, msaa = 4, preserve = false, exposure = 0.95, shadow = 2048 } = {}) {
    const r = this.renderer = new THREE.WebGLRenderer({ antialias: false, alpha: true, premultipliedAlpha: true, preserveDrawingBuffer: preserve, powerPreference: 'high-performance' });
    r.setPixelRatio(1); r.setClearColor(0, 0); r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace; r.autoClear = true;
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap; r.info.autoReset = false;
    this.samples = samples; this.maxRatio = maxRatio; this.msaa = msaa;
    this.scene = new THREE.Scene(); this.camera = new THREE.PerspectiveCamera(26, 1, 0.05, 40);
    const gl = r.getContext(); this.f32 = !!gl.getExtension('EXT_color_buffer_float'); const half = this.f32 || !!gl.getExtension('EXT_color_buffer_half_float');
    this.type = half ? THREE.HalfFloatType : THREE.UnsignedByteType;
    this.levels = { key: 2.25, sky: 1.75, env: 0.54, softbox: 0.15 };   // three.js r160 has no scene.environmentIntensity, so the room itself is dimmed
    this.makeEnv();
    const sm = Math.min(shadow, r.capabilities.maxTextureSize), light = (hex, w, h) => { const l = new THREE.DirectionalLight(hex, 1); l.castShadow = true; l.shadow.mapSize.set(w, h); Object.assign(l.shadow.camera, { left: -0.52, right: 0.52, top: 1.06, bottom: -1.06, near: 0.2, far: 9 });
      l.shadow.bias = -0.0003; l.shadow.normalBias = 0.006; l.shadow.radius = 2.5; l.shadow.autoUpdate = false; l.target.position.copy(CTR); this.scene.add(l, l.target); return l; };
    this.key = light('#fffaf3', sm / 2, sm); this.sky = light('#fbfaff', sm / 4, sm / 2); this.sky.shadow.normalBias = 0.010;
    this.hemi = new THREE.HemisphereLight('#fbfaff', '#000000', 0); this.scene.add(this.hemi);
    this.contact = new Contact(); this.floorU = { k: { value: new THREE.Vector3(0.22, 0.50, 0.34) } };
    this.floor = new THREE.Mesh(new THREE.CircleGeometry(2.2, 48), floorMaterial(this.contact, this.floorU)); this.floor.rotation.x = -Math.PI / 2; this.floor.receiveShadow = true; this.floor.renderOrder = -1; this.scene.add(this.floor);
    const u = { uExp: { value: exposure }, tM: { value: null }, tA: { value: null }, tB: { value: null }, uMix: { value: 0 }, uN: { value: 0 } }; this.u = u;
    this.addMat = new THREE.ShaderMaterial({ uniforms: u, vertexShader: VS, fragmentShader: `varying vec2 v; uniform sampler2D tA, tB; uniform float uExp, uN; ${TONE} void main(){ vec4 c = pre(texture2D(tB, v)); gl_FragColor = uN < .5 ? c : mix(texture2D(tA, v), c, 1. / (uN + 1.)); }`, depthTest: false, depthWrite: false, blending: THREE.NoBlending });
    this.outMat = new THREE.ShaderMaterial({ uniforms: u, vertexShader: VS, fragmentShader: `varying vec2 v; uniform sampler2D tA, tM; uniform float uExp, uMix; ${TONE}
      vec3 enc(vec3 c){ return mix(c * 12.92, 1.055 * pow(max(c, 0.), vec3(1. / 2.4)) - .055, step(.0031308, c)); }
      void main(){ vec4 c = uMix >= 1. ? texture2D(tA, v) : uMix <= 0. ? pre(texture2D(tM, v)) : mix(pre(texture2D(tM, v)), texture2D(tA, v), uMix);
        float n = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - .5; vec3 o = c.a < .0005 ? vec3(0.) : enc(clamp(c.rgb / c.a, 0., 1.)) + n / 255.; gl_FragColor = vec4(o * c.a, c.a); }`, depthTest: false, depthWrite: false, blending: THREE.NoBlending });
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.outMat); this.quad.frustumCulled = false; this.qs = new THREE.Scene(); this.qs.add(this.quad); this.qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.n = 0; this.scale = 1; this.slow = 0; this.last = 0; this.w = this.h = 0; this.fresh = true;
    r.domElement.addEventListener('webglcontextrestored', () => { this.makeEnv(); this.changed(); });
  }
  makeEnv() { const p = new THREE.PMREMGenerator(this.renderer); this.scene.environment = p.fromScene(room(this.levels.env), 0.02, 0.1, 40).texture; p.dispose(); }
  setSize(w, h, ratio = Math.min(devicePixelRatio || 1, this.maxRatio)) {
    this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); this.renderer.setSize(Math.round(w * ratio), Math.round(h * ratio), false); this.W = Math.round(w * ratio); this.H = Math.round(h * ratio);
    for (const k of ['M', 'B', 'A0', 'A1']) if (this[k]) { this[k].dispose(); this[k] = null; } this.touch();
  }
  rt(k, w, h, o = {}) {
    let t = this[k]; if (!t) t = this[k] = new THREE.WebGLRenderTarget(w, h, { type: this.type, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true, ...o });
    if (t.width !== w || t.height !== h) t.setSize(w, h); return t;
  }
  touch() { this.n = 0; this.fresh = true; }              // the camera moved: start the picture again
  changed() { this.contactDirty = true; this.touch(); }    // clothes, figure or colours changed
  aim(still, i) {   // place the lights for one frame, round the camera's own direction
    const c = this.camera, L = this.levels, az = Math.atan2(c.matrixWorld.elements[8], c.matrixWorld.elements[10]);
    const put = (l, a, el, d = 4) => { const e = Math.max(el, 0.06); l.position.set(CTR.x + Math.sin(a + az) * Math.cos(e) * d, CTR.y + Math.sin(e) * d, CTR.z + Math.cos(a + az) * Math.cos(e) * d); l.updateMatrixWorld(); l.target.updateMatrixWorld(); };
    let ka = -0.72, ke = 0.66;
    if (still) { const [p, q] = R2(i, 0.7548776662, 0.5698402909), rr = Math.sqrt(p) * L.softbox * 1.35, t = q * 2 * Math.PI; ka += Math.cos(t) * rr / Math.cos(ke); ke += Math.sin(t) * rr; }
    put(this.key, ka, ke); this.key.intensity = L.key; this.key.shadow.needsUpdate = true;
    const [p, q] = R2(i, 0.8191725134, 0.6710436067); put(this.sky, q * 2 * Math.PI, Math.asin(p)); this.sky.intensity = still ? L.sky : 0; this.sky.shadow.needsUpdate = still || !this.sky.shadow.map; this.hemi.intensity = still ? 0 : L.sky * 0.5;
    studioU.uStill.value = still ? 1 : 0; studioU.uPx.value = 2 * Math.tan(c.fov * Math.PI / 360) / this.H; studioU.uSeed.value = (i * 0.61803398875) % 1;
  }
  shoot(target, still, i) {
    const r = this.renderer, c = this.camera; c.updateMatrixWorld(); this.aim(still, i);
    if (still) { const [jx, jy] = R2(i, 0.7548776662, 0.5698402909); c.setViewOffset(target.width, target.height, jx - 0.5, jy - 0.5, target.width, target.height); }
    r.setRenderTarget(target); r.setClearColor(0, 0); r.clear(); r.render(this.scene, c); if (still) c.clearViewOffset();
  }
  pass(mat, target) { this.quad.material = mat; const r = this.renderer; r.setRenderTarget(target); r.render(this.qs, this.qc); r.setRenderTarget(null); }
  // draw what is needed now. Returns true while the picture is still getting better.
  frame(now = performance.now()) {
    if (!this.W) return false; const r = this.renderer; r.info.reset();
    if (this.contactDirty) { const on = this.floor.visible; this.floor.visible = false; if (on) this.contact.draw(r, this.scene); this.floor.visible = on; this.contactDirty = false; }
    if (this.fresh) {
      // a slow phone gets a slightly smaller picture while turning, and the full one as soon as it stops
      const dt = now - this.last; if (this.wasFresh && dt < 400) { this.slow = this.slow * 0.8 + dt * 0.2; if (this.slow > 30 && this.scale > 0.6) { this.scale = Math.max(0.6, this.scale - 0.15); this.slow = 20; } }
      this.shoot(this.rt('M', Math.round(this.W * this.scale), Math.round(this.H * this.scale), { samples: this.msaa }), false, 0);
      this.u.tM.value = this.M.texture; this.u.uMix.value = 0; this.pass(this.outMat, null); this.fresh = false; this.wasFresh = true; this.last = now; this.n = 0; return this.samples > 0;
    }
    this.wasFresh = false; if (this.n >= this.samples) return false;
    const o = { depthBuffer: false, type: this.f32 ? THREE.FloatType : this.type, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }; this.rt('A0', this.W, this.H, o); this.rt('A1', this.W, this.H, o);
    const u = this.u; this.shoot(this.rt('B', this.W, this.H), true, this.n);
    const src = this.n % 2 ? this.A0 : this.A1, dst = this.n % 2 ? this.A1 : this.A0; u.tB.value = this.B.texture; u.tA.value = src.texture; u.uN.value = this.n; this.pass(this.addMat, dst);
    this.n++; u.tA.value = dst.texture; u.uMix.value = Math.min(1, THREE.MathUtils.smoothstep(this.n, 1, Math.min(14, this.samples))); this.pass(this.outMat, null); return this.n < this.samples;
  }
  finish() { this.touch(); while (this.frame(0)); }
  dispose() { for (const k of ['M', 'B', 'A0', 'A1']) this[k] && this[k].dispose(); this.renderer.dispose(); }
}
