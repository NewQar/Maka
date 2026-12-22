// Budaya: a 3D map of Malaysian culture. The land is made of glowing particles that fly in and settle;
// each story is a beam of light you can tap. Layers and months filter what's shown.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { MAP } from './kota-geo.js';
import { LAYERS, PLACES } from './budaya-data.js';

const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const small = innerWidth < 820;
const LAYER = Object.fromEntries(LAYERS.map(l => [l.id, l]));
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const W = MAP.w, H = MAP.h, DEPTH = 7;
const proj = ([lon, lat]) => { const { s, tx, ty } = MAP.proj; return [s * lon * Math.PI / 180 + tx, ty - s * Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360))]; };
const to3 = ([x, y], h = 0) => new THREE.Vector3(x - W / 2, h, y - H / 2);

/* ---------- renderer ---------- */
const canvas = $('#scene');
let renderer;
try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true }); }
catch { document.getElementById('hello')?.classList.add('gone'); document.body.insertAdjacentHTML('beforeend', '<div class="fail"><p>Your browser can’t show the 3D map. Tap <b>List</b> to read every story.</p></div>'); }
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(small ? 50 : 38, innerWidth / innerHeight, 1, 6000);
camera.position.set(0, 1500, 1300);
let controls = null;
if (renderer) {
  renderer.setPixelRatio(Math.min(devicePixelRatio, small ? 1.5 : 2));
  renderer.setSize(innerWidth, innerHeight, false);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true; controls.dampingFactor = 0.07;
  controls.minDistance = 90; controls.maxDistance = small ? 2400 : 1500;
  controls.maxPolarAngle = Math.PI * 0.44; controls.minPolarAngle = 0.12;
  controls.screenSpacePanning = false; controls.zoomSpeed = 0.9;
  controls.target.set(40, 0, 0);
}
scene.fog = new THREE.FogExp2(0x050d0a, 0.00055);
scene.add(new THREE.HemisphereLight(0x9fd3b8, 0x050d0a, 1.1));
const sun = new THREE.DirectionalLight(0xffe2a8, 1.6); sun.position.set(-300, 500, 200); scene.add(sun);

/* ---------- textures ---------- */
function glowTex() {
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
  const r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.18, 'rgba(255,255,255,.9)'); r.addColorStop(0.42, 'rgba(255,255,255,.25)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r; g.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const GLOW = glowTex();

/* ---------- land: a dark base with the outline extruded, and glowing particles on top ---------- */
function polys(d) {
  const out = []; let cur = null;
  for (const m of d.matchAll(/([MLZ])([^MLZ]*)/g)) {
    if (m[1] === 'M') { cur = []; out.push(cur); }
    if (m[1] === 'Z') { cur = null; continue; }
    const n = m[2].split(/[ ,]+/).filter(Boolean).map(Number);
    for (let i = 0; i + 1 < n.length; i += 2) cur && cur.push([n[i], n[i + 1]]);
  }
  return out.filter(p => p.length > 2);
}
const shapes = polys(MAP.my).map(p => new THREE.Shape(p.map(([x, y]) => new THREE.Vector2(x - W / 2, -(y - H / 2)))));
const baseGeo = new THREE.ExtrudeGeometry(shapes, { depth: DEPTH, bevelEnabled: false, curveSegments: 1 });
baseGeo.rotateX(-Math.PI / 2);
const base = new THREE.Mesh(baseGeo, new THREE.MeshStandardMaterial({ color: 0x0c2b1f, roughness: 0.55, metalness: 0.25, emissive: 0x06150f, transparent: true, opacity: 0 }));
scene.add(base);
const edges = new THREE.LineSegments(new THREE.EdgesGeometry(baseGeo, 30), new THREE.LineBasicMaterial({ color: 0xd6a53a, transparent: true, opacity: 0 }));
scene.add(edges);

function sample(d, step, land) {
  const c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d');
  g.fillStyle = '#fff'; g.fill(new Path2D(d)); const px = g.getImageData(0, 0, W, H).data, pts = [];
  for (let y = step / 2; y < H; y += step) for (let x = (Math.floor(y / step) % 2) * step / 2; x < W; x += step) {
    if (px[(Math.floor(y) * W + Math.floor(x)) * 4 + 3] > 100) pts.push([x + (Math.random() - .5) * step * .5, y + (Math.random() - .5) * step * .5]);
  }
  return pts;
}
const pointMat = (opts) => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  uniforms: { uT: { value: 0 }, uP: { value: reduce ? 1 : 0 }, uPx: { value: renderer ? renderer.getPixelRatio() : 1 }, uSize: { value: opts.size }, uMap: { value: GLOW } },
  vertexShader: `uniform float uT,uP,uPx,uSize; attribute vec3 aFrom; attribute float aDelay; attribute vec3 aCol; varying vec3 vCol; varying float vA;
    void main(){ float k=clamp((uP*1.6-aDelay)/0.6,0.,1.); k=1.-pow(1.-k,3.);
      vec3 p=mix(aFrom,position,k); p.y+=sin(uT*1.4+position.x*.05+position.z*.07)*.6*k;
      vec4 mv=modelViewMatrix*vec4(p,1.); gl_Position=projectionMatrix*mv;
      gl_PointSize=max(2.2*uPx,uSize*uPx*(520./-mv.z))*(.75+.25*sin(uT*2.+aDelay*40.));
      vCol=aCol; vA=k*${opts.alpha.toFixed(2)}; }`,
  fragmentShader: `uniform sampler2D uMap; varying vec3 vCol; varying float vA; void main(){ vec4 t=texture2D(uMap,gl_PointCoord); gl_FragColor=vec4(vCol,t.a*vA); }`
});
function particleCloud(pts, h, colA, colB, size, alpha) {
  const n = pts.length, pos = new Float32Array(n * 3), from = new Float32Array(n * 3), del = new Float32Array(n), col = new Float32Array(n * 3);
  const a = new THREE.Color(colA), b = new THREE.Color(colB), tmp = new THREE.Color();
  pts.forEach(([x, y], i) => {
    pos.set([x - W / 2, h + Math.random() * 1.2, y - H / 2], i * 3);
    const r = 700 + Math.random() * 900, th = Math.random() * Math.PI * 2, ph = Math.random() * Math.PI;
    from.set([Math.cos(th) * Math.sin(ph) * r, 200 + Math.abs(Math.cos(ph)) * r, Math.sin(th) * Math.sin(ph) * r], i * 3);
    del[i] = (x / W) * 0.55 + Math.random() * 0.35;
    tmp.copy(a).lerp(b, Math.pow(Math.random(), 3)); col.set([tmp.r, tmp.g, tmp.b], i * 3);
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aFrom', new THREE.BufferAttribute(from, 3));
  g.setAttribute('aDelay', new THREE.BufferAttribute(del, 1)); g.setAttribute('aCol', new THREE.BufferAttribute(col, 3));
  const p = new THREE.Points(g, pointMat({ size, alpha })); p.frustumCulled = false; scene.add(p); return p;
}
const landPts = particleCloud(sample(MAP.my, small ? 3.4 : 2.6, true), DEPTH + 0.6, 0x5fd3a0, 0xf2c766, small ? 2.4 : 2.2, 0.95);
const nearPts = particleCloud(sample(MAP.near, 6.5), 0, 0x2c6b52, 0x2c6b52, 2.4, 0.5);

/* stars and a faint sea grid */
{
  const n = 2200, p = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { const r = 1800 + Math.random() * 1800, th = Math.random() * Math.PI * 2, ph = Math.random() * Math.PI * .5; p.set([Math.cos(th) * Math.sin(ph) * r, Math.cos(ph) * r * .9 + 150, Math.sin(th) * Math.sin(ph) * r], i * 3); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3));
  scene.add(new THREE.Points(g, new THREE.PointsMaterial({ size: 2.2, map: GLOW, transparent: true, depthWrite: false, color: 0xcfe8dc, opacity: .7, blending: THREE.AdditiveBlending, fog: false })));
  const grid = new THREE.GridHelper(2600, 52, 0x1d4a39, 0x10291f); grid.position.y = -0.5; grid.material.transparent = true; grid.material.opacity = .35; scene.add(grid);
}

/* ---------- pins ---------- */
const pins = [], pickables = [];
// spread pins that sit on top of each other
const spots = PLACES.map(p => proj(p.at));
for (let it = 0; it < 30; it++) for (let i = 0; i < spots.length; i++) for (let j = i + 1; j < spots.length; j++) {
  const dx = spots[j][0] - spots[i][0], dy = spots[j][1] - spots[i][1], d = Math.hypot(dx, dy), min = 4.2;
  if (d < min) { const k = (min - (d || .01)) / 2 / (d || .01), ox = (dx || .01) * k, oy = (dy || .01) * k; spots[i][0] -= ox; spots[i][1] -= oy; spots[j][0] += ox; spots[j][1] += oy; }
}
PLACES.forEach((pl, i) => {
  const L = LAYER[pl.layer], col = new THREE.Color(L.color), h = 14 + (i % 5) * 3.2;
  const g = new THREE.Group(); g.position.copy(to3(spots[i], DEPTH + 0.6));
  const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, h, 6, 1, true), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: .55, blending: THREE.AdditiveBlending, depthWrite: false }));
  beam.position.y = h / 2; g.add(beam);
  const head = new THREE.Sprite(new THREE.SpriteMaterial({ map: GLOW, color: col, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
  head.position.y = h; head.scale.setScalar(9); head.userData.i = i; g.add(head);
  const ring = new THREE.Mesh(new THREE.RingGeometry(1.6, 2.2, 32), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: .7, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }));
  ring.rotation.x = -Math.PI / 2; ring.position.y = .2; g.add(ring);
  g.scale.setScalar(0.001); scene.add(g);
  pins.push({ pl, g, head, ring, beam, h, shown: true, k: 0 }); pickables.push(head);
});

/* ---------- UI: layers, months, list, card ---------- */
const state = { layers: new Set(LAYERS.map(l => l.id)), month: null, sel: null, intro: true };
$('#layers').innerHTML = `<button class="glass" data-all="1" aria-pressed="true" style="--c:#fff"><i></i>Everything<small>${PLACES.length}</small></button>` +
  LAYERS.map(l => `<button class="glass" data-layer="${l.id}" aria-pressed="true" style="--c:${l.color}"><i></i>${esc(l.name)}<small>${PLACES.filter(p => p.layer === l.id).length}</small></button>`).join('');
const festMonths = new Set(PLACES.filter(p => p.month).map(p => p.month));
$('#months').innerHTML = `<span class="lbl">Festivals</span><button data-m="all" aria-pressed="true">All year</button>` +
  MONTHS.map((m, i) => `<button data-m="${i + 1}" class="${festMonths.has(i + 1) ? 'has' : ''}" aria-pressed="false">${m}</button>`).join('') + `<button data-m="0" class="has" aria-pressed="false">Moves yearly</button>`;
$('#list').innerHTML = LAYERS.map(l => `<h3 style="--c:${l.color}">${esc(l.name)}</h3>` + PLACES.map((p, i) => p.layer === l.id ? `<button data-go="${i}">${esc(p.name)}<small>${esc(p.where)}</small></button>` : '').join('')).join('');

const visible = p => state.layers.has(p.layer) && (state.month === null || (p.layer === 'fest' && p.month === state.month));
function applyFilter() {
  pins.forEach(pn => { pn.shown = visible(pn.pl); });
  $$('#layers [data-layer]').forEach(b => b.setAttribute('aria-pressed', String(state.layers.has(b.dataset.layer))));
  $('#layers [data-all]').setAttribute('aria-pressed', String(state.layers.size === LAYERS.length));
  $$('#months button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.m === 'all' ? state.month === null : +b.dataset.m === state.month)));
  if (state.sel !== null && !pins[state.sel].shown) closeCard();
}
function $$(s) { return [...document.querySelectorAll(s)]; }
$('#layers').onclick = e => {
  const b = e.target.closest('button'); if (!b) return; stopTour();
  if (b.dataset.all) { state.layers = new Set(LAYERS.map(l => l.id)); state.month = null; }
  else {
    const id = b.dataset.layer;
    if (state.layers.size === LAYERS.length) state.layers = new Set([id]);     // first tap: show only this layer
    else if (state.layers.has(id) && state.layers.size > 1) state.layers.delete(id);
    else state.layers.add(id);
    if (!state.layers.has('fest')) state.month = null;
  }
  applyFilter();
};
$('#months').onclick = e => {
  const b = e.target.closest('button[data-m]'); if (!b) return; stopTour();
  if (b.dataset.m === 'all') state.month = null; else { state.month = +b.dataset.m; state.layers = new Set(['fest']); }
  applyFilter();
  const firstShown = pins.findIndex(p => p.shown); if (state.month !== null && firstShown >= 0) select(firstShown);
};
$('#listBtn').onclick = () => { const on = !$('#list').classList.contains('on'); $('#list').classList.toggle('on', on); $('#listBtn').setAttribute('aria-pressed', String(on)); };
$('#list').onclick = e => { const b = e.target.closest('[data-go]'); if (!b) return; const i = +b.dataset.go; stopTour(); const p = PLACES[i]; if (!visible(p)) { state.layers = new Set(LAYERS.map(l => l.id)); state.month = null; applyFilter(); } select(i); if (small) $('#listBtn').click(); };

function card(i) {
  const p = PLACES[i], L = LAYER[p.layer];
  const when = p.layer === 'fest' ? (p.month ? `Usually in ${['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][p.month - 1]}` : 'Follows the lunar calendar, so the date moves each year') : '';
  $('#card').style.setProperty('--c', L.color);
  $('#card').innerHTML = `<button class="x" aria-label="Close">✕</button><span class="tag"><i></i>${esc(L.name)}</span><h2>${esc(p.name)}</h2><p class="where">${esc(p.where)}</p>
    <p class="t">${esc(p.text)}</p>${p.say ? `<div class="say"><small>Say it</small><b>${esc(p.say)}</b></div>` : ''}${when ? `<p class="when">${when}</p>` : ''}
    <div class="nav"><button data-step="-1">← Previous</button><button data-step="1">Next →</button></div>`;
  $('#card').classList.add('on'); document.body.classList.add('carded');
}
$('#card').onclick = e => {
  if (e.target.closest('.x')) return closeCard();
  const s = e.target.closest('[data-step]'); if (!s) return; stopTour(); step(+s.dataset.step);
};
function step(d) {
  const order = PLACES.map((_, i) => i).filter(i => pins[i].shown); if (!order.length) return;
  const at = order.indexOf(state.sel); select(order[(at + d + order.length) % order.length]);
}
function closeCard() { state.sel = null; $('#card').classList.remove('on'); document.body.classList.remove('carded'); flyTo(HOME.pos, HOME.target); }

/* ---------- camera moves ---------- */
// whole country in view; phones look from higher up so the long country fits a tall screen
const HOME = small ? { pos: new THREE.Vector3(60, 1750, 620), target: new THREE.Vector3(60, 0, -60) } : { pos: new THREE.Vector3(-75, 880, 610), target: new THREE.Vector3(-75, 0, -40) };
let fly = null;
function flyTo(pos, target, ms = 1500) { if (!controls) return; fly = { p0: camera.position.clone(), t0: controls.target.clone(), p1: pos.clone(), t1: target.clone(), s: performance.now(), ms: reduce ? 1 : ms }; }
function select(i) {
  state.sel = i; card(i); hideHover();
  const pn = pins[i], at = pn.g.position.clone();
  const dir = camera.position.clone().sub(controls.target); dir.y = 0; if (dir.lengthSq() < 1) dir.set(0, 0, 1); dir.normalize();
  const dist = small ? 150 : 120;
  const target = at.clone().add(new THREE.Vector3(small ? 0 : 18, 6, small ? 26 : 0));
  flyTo(target.clone().add(dir.multiplyScalar(dist)).add(new THREE.Vector3(0, dist * .8, 0)), target);
}

/* ---------- tour ---------- */
const TOUR = ['nasilemak', 'merdeka', 'georgetown', 'cny', 'whitecoffee', 'lenggong', 'langkawi', 'kerabu', 'wau', 'makyong', 'songket', 'tamannegara', 'melakaold', 'dondang', 'laksajohor', 'thaipusam', 'gawai', 'pua', 'sape', 'mulu', 'kinabalu', 'kaamatan', 'sipadan', 'bajau'].map(id => PLACES.findIndex(p => p.id === id)).filter(i => i >= 0);
let tour = 0, tourAt = 0;
function startTour() {
  state.layers = new Set(LAYERS.map(l => l.id)); state.month = null; applyFilter();
  tourAt = 0; select(TOUR[0]); tour = setInterval(() => { tourAt = (tourAt + 1) % TOUR.length; select(TOUR[tourAt]); }, 6000);
  $('#tour').setAttribute('aria-pressed', 'true'); $('#tour').textContent = '❚❚ Stop';
}
function stopTour() { if (!tour) return; clearInterval(tour); tour = 0; $('#tour').setAttribute('aria-pressed', 'false'); $('#tour').textContent = '▶ Tour'; }
$('#tour').onclick = () => tour ? stopTour() : startTour();

/* ---------- intro ---------- */
let t0 = performance.now(), assembled = reduce;
$('#helloP').textContent = `${PLACES.length} stories of festivals, food, craft, music, wild places and the many peoples who make this country what it is.`;
const enter = andTour => { if (!state.intro) return; state.intro = false; $('#hello').classList.add('gone'); flyTo(HOME.pos, HOME.target, 2200); if (andTour) setTimeout(startTour, 1600); };
$('#go').onclick = () => enter(false);
$('#goTour').onclick = () => enter(true);
canvas.addEventListener('pointerdown', () => enter(false), { once: true });

/* ---------- picking ---------- */
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
let hoverI = -1, down = null;
function pick(e) {
  if (!renderer) return -1;
  const r = canvas.getBoundingClientRect(); mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(mouse, camera);
  const hit = ray.intersectObjects(pickables.filter(h => pins[h.userData.i].shown), false)[0];
  return hit ? hit.object.userData.i : -1;
}
function hideHover() { hoverI = -1; $('#hover').classList.remove('on'); canvas.style.cursor = ''; }
canvas.addEventListener('pointermove', e => {
  if (e.pointerType !== 'mouse' || state.intro) return;
  const i = pick(e); if (i < 0) return hideHover();
  hoverI = i; const p = PLACES[i], hv = $('#hover');
  hv.style.setProperty('--c', LAYER[p.layer].color); hv.innerHTML = `<i></i>${esc(p.name)}`;
  hv.style.left = e.clientX + 'px'; hv.style.top = e.clientY + 'px'; hv.classList.add('on'); canvas.style.cursor = 'pointer';
});
canvas.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; });
canvas.addEventListener('pointerup', e => {
  if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 6) return;
  const i = pick(e); if (i >= 0) { stopTour(); select(i); }
});
addEventListener('keydown', e => {
  if (e.key === 'Escape') { if ($('#list').classList.contains('on')) $('#listBtn').click(); else if (state.sel !== null) closeCard(); }
  if (state.sel !== null && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) { stopTour(); step(e.key === 'ArrowRight' ? 1 : -1); }
});
controls && controls.addEventListener('start', () => { fly = null; });

/* ---------- loop ---------- */
addEventListener('resize', () => { if (!renderer) return; camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight, false); });
let headK = 1;
const ease = k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
function frame(now) {
  requestAnimationFrame(frame);
  if (!renderer) return;
  const t = (now - t0) / 1000;
  const prog = reduce ? 1 : Math.min(1, t / 3.2);
  [landPts, nearPts].forEach(p => { p.material.uniforms.uT.value = t; p.material.uniforms.uP.value = prog; });
  if (prog >= 1 && !assembled) assembled = true;
  base.material.opacity = edges.material.opacity = 0;
  const fade = Math.max(0, Math.min(1, (t - 2.2) / 1.2));
  base.material.opacity = fade * .92; edges.material.opacity = fade * .45;
  pins.forEach((pn, i) => {
    const want = pn.shown && t > 2.6 + (i % 12) * .05 ? 1 : 0;
    pn.k += (want - pn.k) * .12; pn.g.scale.setScalar(Math.max(0.001, pn.k));
    pn.g.visible = pn.k > 0.01;
    const sel = state.sel === i, hov = hoverI === i;
    const pulse = 1 + Math.sin(t * 2.4 + i) * .08;
    pn.head.scale.setScalar((sel ? 15 : hov ? 12 : 9) * pulse * headK);
    const rk = ((t * .6 + i * .13) % 1); pn.ring.scale.setScalar(1 + rk * (sel ? 5 : 3)); pn.ring.material.opacity = (1 - rk) * (sel ? .9 : .6);
    pn.beam.material.opacity = sel ? .9 : .5;
  });
  if (fly) {
    const k = Math.min(1, (now - fly.s) / fly.ms), e = ease(k);
    camera.position.lerpVectors(fly.p0, fly.p1, e); controls.target.lerpVectors(fly.t0, fly.t1, e);
    if (k >= 1) fly = null;
  } else if (state.intro && !reduce) {
    camera.position.x = Math.sin(t * .12) * 260; camera.position.z = 1300 - Math.min(1, t / 3) * 300; camera.position.y = 1500 - Math.min(1, t / 3) * 500;
  }
  headK = small ? Math.max(1, camera.position.distanceTo(controls.target) / 500) : Math.max(1, camera.position.distanceTo(controls.target) / 700);
  controls.update();
  renderer.render(scene, camera);
}
applyFilter();
requestAnimationFrame(frame);
