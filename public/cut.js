// Clothes cut for the template human (human.js). Same options as the procedural pieces in engine.js:
// style, colour/pattern, fabric, fit (slim → oversized, or chest/length in cm), uploaded graphics and motifs.
import * as THREE from 'three';
import { H, shell, edge, T } from './human.js';

const sstep = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const PI = Math.PI, FRONT = PI / 2, BACK = PI * 1.5;

// how loose each fit is: ease (m added all round), hang (0 hugs the body, 1 falls straight)
function looseness(fit) {
  const w = fit.w; // 0.9 slim … 1.09 oversized … up to 1.3 from chestCm
  return { ease: clamp(0.006 + (w - 0.9) * 0.2, 0.004, 0.09), hang: clamp(0.35 + (w - 0.9) * 3.4, 0.2, 0.98), round: clamp((w - 0.9) * 2.5, 0, 0.6) };
}

export function cutTop(style, color, kind, product, ctx) {
  const { fabric, decalMat, motifTex, texFor, fitOf, WHITE } = ctx;
  const d = H.data, J = d.joints, g = new THREE.Group(), coach = style === 'coach', hood = style === 'hoodie' || coach, ls = style === 'longsleeve';
  const long = hood || ls;
  const m = fabric(color, kind, coach ? { side: THREE.FrontSide } : {});
  const lining = coach ? fabric((product && product.lining) || '#4a4a48', 'satin', { side: THREE.BackSide }) : null;
  const add = (geo, mat = m, lined = true) => { const x = new THREE.Mesh(geo, mat); x.castShadow = x.receiveShadow = true; g.add(x); if (lining && lined && mat === m) g.add(new THREE.Mesh(geo, lining)); return x; };
  const fit = fitOf(product), L = looseness(fit);
  const extra = hood ? 0.012 : ls ? 0.004 : 0;
  const neckY = J.neck01[1], hps = neckY - 0.03;              // high point of the shoulder
  const hemY = hps - 0.70 * fit.l * (coach ? 0.98 : hood ? 0.97 : 1);
  const topY = neckY + (hood ? 0.008 : 0.004), pitY = J['upperarm01.L'][1] - 0.07;
  // loose below the chest, close over the shoulders (that's where a tee hangs from)
  const shoulderU = (pitY - hemY) / (topY - hemY);
  const waistU = (J['upperleg01.L'][1] + 0.11 - hemY) / (topY - hemY);
  const F = T.torso(hemY, topY, { ease: u => Math.max((L.ease + extra) * (1 - 0.7 * sstep(shoulderU, 1, u)) + 0.004 - 0.003 * sstep(0.9, 1, u) * (hood ? 0 : 1), u < waistU ? 0.034 * (1 - sstep(waistU * 0.8, waistU, u)) + 0.012 : 0), hang: L.hang, hangFrom: shoulderU - 0.04, smooth: 3 });
  const chestT = T.tAtY(F, J.spine01[1] + 0.02);
  const drape = (t, a) => {
    const lower = 1 - sstep(chestT * 0.6, chestT, t);
    let v = lower * L.hang * (0.0035 * (1 + Math.sin(a * 7 + 1.3)) + 0.0016 * (1 + Math.sin(a * 13 + 0.4 + t * 3)));
    v += 0.0016 * Math.sin(t * 40 + a * 2) * sstep(chestT, chestT + 0.15, t) * Math.abs(Math.cos(a));
    if (coach) v = v * 1.3 + 0.0022 * Math.sin(t * 22 + a * 3) * sstep(0.1, 0.6, t);
    return v;
  };
  add(shell(F, { rings: 90, seg: 72, fold: drape }));
  add(edge(F, 0.012, hood ? 0.006 : 0.0035, { fold: drape }));                 // hem
  if (!hood) add(edge(F, 0.99, 0.0045, { w: 0.01 }));                           // collar
  // sleeves
  const sleeves = {};
  for (const s of ['L', 'R']) {
    const arm = d.arms[s], drop = Math.max(0, fit.w - 1) * 0.25;            // oversized: dropped shoulder
    const s1 = long ? arm.len - 0.005 : clamp(0.05 + (0.17 + drop) * fit.l, 0.17, 0.36);
    const SF = T.arm(s, 0.045 + drop * 0.3, s1, { ease: long ? u => (L.ease * 0.7 + extra + 0.008) * (1 - 0.45 * u) : 0.012 + L.ease * 0.45 + drop * 0.08, round: long ? 0.35 : 0.6, smooth: 3, hang: 0 });
    const sf = long
      ? (t, a) => 0.003 * Math.exp(-(((t - 0.5) / 0.1) ** 2)) * (1 + Math.sin(t * 90 + a * 2 + Math.sin(a * 3 + t * 20))) + 0.004 * sstep(0.8, 1, t) * Math.sin(t * 150 + Math.sin(a * 3) * 2) + 0.0015 * Math.sin(a * 5 + t * 9)
      : (t, a) => 0.0022 * (1 + Math.sin(a * 5 + 0.7 + t * 2)) * t;
    add(shell(SF, { rings: long ? 70 : 24, seg: 40, fold: sf }));
    add(edge(SF, 0.985, long ? (hood ? 0.006 : 0.004) : 0.004, { w: long ? 0.03 : 0.04, seg: 40 }));
    sleeves[s] = { SF, sf };
  }
  // hood / coach collar
  const top = T.frame(F, 1), rBack = T.r(F, 1, BACK), rFront = T.r(F, 1, FRONT), rSide = T.r(F, 1, 0);
  if (coach) {
    const col = add(new THREE.TorusGeometry(1, 0.18, 14, 64), m, false); col.scale.set(rSide * 1.05, (rFront + rBack) / 2 * 1.02, 0.12);
    col.rotation.x = PI / 2 + 0.2; col.position.set(0, top.c.y + 0.008, top.c.z - (rBack - rFront) / 2);
    const dark = fabric(new THREE.Color(color).multiplyScalar(0.8).getStyle(), kind);
    const plk = new THREE.Mesh(shell(F, { t0: 0.02, t1: 0.97, a0: FRONT - 0.05, a1: FRONT + 0.05, off: 0.005, rings: 60, seg: 4, fold: drape }), dark); plk.castShadow = true; g.add(plk);
    const snapM = fabric('#b9b3a6', 'leather', { metalness: 0.8, roughness: 0.3 });
    for (let i = 0; i < 5; i++) {
      const t = 0.12 + i * 0.19, fr = T.frame(F, t), rz = T.r(F, t, FRONT) + 0.009 + drape(t, FRONT);
      const sn = new THREE.Mesh(new THREE.CylinderGeometry(0.0065, 0.0065, 0.004, 20), snapM); sn.rotation.x = PI / 2; sn.position.set(fr.c.x, fr.c.y, fr.c.z + rz); g.add(sn);
    }
  } else if (hood) {
    const hb = add(new THREE.SphereGeometry(1, 40, 24)); hb.scale.set(0.13, 0.075, 0.08); hb.position.set(0, top.c.y - 0.035, top.c.z - rBack - 0.03); hb.rotation.x = -0.35;
    const rim = add(new THREE.TorusGeometry(1, 0.25, 16, 60)); rim.scale.set(rSide + 0.01, (rFront + rBack) / 2 + 0.008, 0.1); rim.rotation.x = PI / 2 + 0.1; rim.position.set(0, top.c.y + 0.002, top.c.z - (rBack - rFront) / 2);
    const pocketT0 = T.tAtY(F, hemY + 0.06), pocketT1 = T.tAtY(F, hemY + 0.22);
    { const pk = new THREE.Mesh(shell(F, { t0: pocketT0, t1: pocketT1, a0: FRONT - 0.7, a1: FRONT + 0.7, off: 0.006, rings: 20, seg: 30, fold: drape }), fabric(new THREE.Color(color).multiplyScalar(0.9).getStyle(), kind)); pk.castShadow = true; g.add(pk); }
    const cord = fabric('#efefea', 'twill');
    for (const sd of [1, -1]) {
      const p0 = new THREE.Vector3(0.03 * sd, top.c.y - 0.01, top.c.z + rFront + 0.006);
      const t1 = T.tAtY(F, top.c.y - 0.17), fr = T.frame(F, t1), p1 = new THREE.Vector3(0.036 * sd, fr.c.y, fr.c.z + T.r(F, t1, FRONT) + 0.008);
      const c = new THREE.Mesh(new THREE.TubeGeometry(new THREE.LineCurve3(p0, p1), 12, 0.0035, 8), cord); c.castShadow = true; g.add(c);
      const tip = new THREE.Mesh(new THREE.CylinderGeometry(0.0045, 0.0045, 0.022, 12), fabric('#c9c9c4', 'leather')); tip.position.copy(p1).add(new THREE.Vector3(0, -0.011, 0)); g.add(tip);
    }
  }
  // graphics: front/back/sides at chest/centre/low, or on a sleeve
  for (const gr of (product && product.graphics) || []) {
    const tx = texFor(gr.img); if (!tx) continue;
    const img = tx.image, wM = clamp((+gr.widthCm || 24) / 100, 0.03, 0.5), hM = wM * (img.naturalHeight || img.height) / (img.naturalWidth || img.width);
    const place = gr.place || 'front', mat = decalMat(tx);
    if (place.endsWith('sleeve')) {
      const s = place === 'left-sleeve' ? 'L' : 'R', { SF, sf } = sleeves[s], len = T.frame(SF, 1).s - T.frame(SF, 0).s;
      const tc = long ? 0.25 : 0.55, th = Math.min(hM / 2 / len, long ? 0.22 : 0.4), out = 0, r = T.r(SF, tc, out), ha = Math.min(wM / 2 / r, 1.3);
      g.add(new THREE.Mesh(shell(SF, { t0: Math.max(0.03, tc - th), t1: Math.min(0.97, tc + th), a0: (s === 'L' ? out : PI) - ha, a1: (s === 'L' ? out : PI) + ha, off: 0.0018, rings: 16, seg: 20, decal: true, fold: (t, a) => Math.max(0, sf(t, a)) }), mat));
    } else {
      const yc = { chest: neckY - 0.19, center: neckY - 0.33, low: neckY - 0.48 }[gr.pos || 'chest'] ?? neckY - 0.19;
      const H0 = T.y(F, 1) - T.y(F, 0), tc = clamp(T.tAtY(F, yc), 0.1, 0.86), th = Math.min(hM / 2 / H0, 0.4);
      const ac = { front: FRONT, back: BACK, 'left-side': 0, 'right-side': PI }[place] ?? FRONT;
      const side = place.endsWith('side'), rad = T.r(F, tc, ac), ha = Math.min(wM / 2 / rad, side ? 1.1 : 1.5);
      g.add(new THREE.Mesh(shell(F, { t0: Math.max(0.02, tc - th), t1: Math.min(0.96, tc + th), a0: ac - ha, a1: ac + ha, off: 0.0016, rings: 24, seg: 36, decal: true, fold: drape }), mat));
    }
  }
  const dec = product && product.decal;
  if (dec === 'rebung') { const tx = motifTex('rebung', '#c8a24a').clone(); tx.repeat.set(7, 1); tx.needsUpdate = true; g.add(new THREE.Mesh(shell(F, { t0: 0.03, t1: 0.075, off: 0.0014, rings: 6, seg: 96, decal: true, fold: drape }), decalMat(tx))); }
  if (dec === 'pocket') { const t0 = T.tAtY(F, neckY - 0.25), t1 = T.tAtY(F, neckY - 0.15); add(shell(F, { t0, t1, a0: FRONT - 0.85, a1: FRONT - 0.4, off: 0.004, rings: 8, seg: 10, fold: drape }), fabric(new THREE.Color(color).multiplyScalar(0.94).getStyle(), kind)); }
  if (dec === 'malam') { const tx = motifTex('malam', new THREE.Color(color).lerp(WHITE, 0.085).getStyle()).clone(); tx.repeat.set(16, 11); tx.needsUpdate = true; g.add(new THREE.Mesh(shell(F, { t0: 0.02, t1: 0.96, off: 0.0012, rings: 80, seg: 64, decal: true, fold: drape }), decalMat(tx))); }
  return g;
}

export function cutBottom(style, color, kind, product, ctx) {
  const { fabric, fitOf } = ctx;
  const d = H.data, J = d.joints, g = new THREE.Group(), m = fabric(color, kind);
  const add = (geo, mat = m) => { const x = new THREE.Mesh(geo, mat); x.castShadow = x.receiveShadow = true; g.add(x); return x; };
  const fw = clamp(fitOf(product).w, 0.95, 1.3), loose = (fw - 0.95) / 0.35;
  const waistY = J['upperleg01.L'][1] + 0.075, crotchY = d.crotchY;
  const base = { straight: [0.008, 0.35], wide: [0.016, 0.6], relaxed: [0.016, 0.55], shorts: [0.014, 0.5] }[style] || [0.01, 0.4];
  // seat: from just under the crotch to the waistband
  const Fs = T.torso(crotchY - 0.04, waistY, { ease: u => (base[0] + loose * 0.01) * (1 - 0.75 * sstep(0.55, 1, u)), hang: base[1], hangFrom: 0.8, smooth: 3, gap: 0.003 });
  add(shell(Fs, { rings: 34, seg: 72 }));
  add(shell(Fs, { t0: 0.86, t1: 1, off: 0.0025, rings: 6, seg: 72 }));             // waistband
  add(edge(Fs, 0.99, 0.0025, { w: 0.01 }));
  const P = {
    straight: { s1: 1, ease: u => 0.011 + 0.008 * u + loose * 0.012, round: 0.35, hang: 0.6, flare: 0, fold: (t, a) => 0.0012 * Math.exp(-(((t - 0.5) / 0.08) ** 2)) * (1 + Math.sin(t * 70 + a * 2)) + 0.003 * sstep(0.86, 1, t) * (1 + Math.sin(t * 60 + a * 2 + Math.sin(a * 3))) },
    wide: { s1: 1, ease: u => 0.016 + loose * 0.015, round: 0.65, hang: 0.95, flare: 0.03, fold: (t, a) => 0.007 * sstep(0.25, 1, t) * (Math.sin(a * 6 + t * 2) + 0.5 * Math.sin(a * 11 + 1)) + 0.004 * sstep(0.88, 1, t) * Math.sin(t * 80 + a) },
    relaxed: { s1: 1, ease: u => 0.016 + loose * 0.015, round: 0.55, hang: 0.85, flare: 0.006, fold: (t, a) => 0.004 * sstep(0.5, 1, t) * (1 + Math.sin(a * 5 + t * 3)) + 0.004 * sstep(0.9, 1, t) * (1 + Math.sin(t * 70 + a * 2)) },
    shorts: { s1: 0.43, ease: u => 0.02 + loose * 0.012, round: 0.6, hang: 0.9, flare: 0.006, fold: (t, a) => 0.004 * sstep(0.3, 1, t) * Math.sin(a * 6 + 0.8) }
  }[style] || null;
  const p = P || { s1: 1, ease: 0.01, round: 0.3, hang: 0.5, flare: 0, fold: null };
  for (const s of ['L', 'R']) {
    const leg = d.legs[s], s1 = p.s1 >= 1 ? leg.len - 0.012 : leg.len * p.s1;
    const s0 = leg.s[leg.c.findIndex(c => c[1] < crotchY + 0.025)] || 0.1;   // legs start just under the seat
    const F = T.leg(s, s0, s1, { ease: u => (typeof p.ease === 'function' ? p.ease(u) : p.ease) * sstep(-0.3, 0.25, u), round: u => p.round * sstep(0, 0.3, u), hang: p.hang, flare: p.flare, smooth: 3 });
    add(shell(F, { rings: Math.round(90 * Math.min(1, s1 / leg.len) + 10), seg: 48, fold: p.fold }));
    add(edge(F, 0.988, 0.0045, { w: 0.012, seg: 48, fold: p.fold }));
    const out = s === 'L' ? 0 : PI;
    if (style === 'relaxed') add(shell(F, { t0: 0.4, t1: 0.64, a0: FRONT - 1.0, a1: FRONT + 1.0, off: 0.004, rings: 16, seg: 24, fold: p.fold }));
    if (style === 'wide') {
      add(shell(F, { t0: 0.34, t1: 0.5, a0: out - 0.6, a1: out + 0.6, off: 0.007, rings: 12, seg: 18, fold: p.fold }));
      add(shell(F, { t0: 0.325, t1: 0.36, a0: out - 0.64, a1: out + 0.64, off: 0.011, rings: 4, seg: 18, fold: p.fold }));
    }
    if (style === 'straight') add(shell(Fs, { t0: 0.45, t1: 0.82, a0: s === 'L' ? -PI / 2 + 0.25 : -PI / 2 - 0.95, a1: s === 'L' ? -PI / 2 + 0.95 : -PI / 2 - 0.25, off: 0.003, rings: 10, seg: 14 }));
  }
  return g;
}
