// Mix and match: the outfit laid out as flat cut-outs. Swipe or use the arrows to change one piece at a time.
import { flatPiece } from './flat.js';
const ROWS = ['hat', 'top', 'bottom', 'shoes'];
const NAME = { hat: 'hat', top: 'top', bottom: 'bottoms', shoes: 'shoes' };
// how the outfit is laid out, in metres from the top of the picture
const TOP_Y = 0.185, COLLAR = 1.60, SHOES = 1.60, SHOES_UP = 1.40, TALL = 1.87;
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const lock = open => `<svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2.2" fill="${open ? 'none' : 'currentColor'}" stroke="currentColor" stroke-width="1.8"/><path d="${open ? 'M8 11V7.5a4 4 0 0 1 7.6-1.7' : 'M8 11V8a4 4 0 0 1 8 0v3'}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>`;

export function startMix({ el, deckOf, indexOf, pick, resolveAt, onLock }) {
  const locked = { hat: false, top: false, bottom: false, shoes: false };
  el.innerHTML = ROWS.map(k => `<div class="mxrow mx-${k}" data-row="${k}"><div class="mxtrack"></div></div>`).join('') +
    ROWS.map(k => `<div class="mxctl mxc-${k}" data-row="${k}"><button class="mxa" data-step="-1" aria-label="Previous ${NAME[k]}">‹</button><button class="mxl" data-lock aria-pressed="false" aria-label="Keep these ${NAME[k]} when shuffling" title="Keep when shuffling">${lock(true)}</button><button class="mxa" data-step="1" aria-label="Next ${NAME[k]}">›</button></div>`).join('');
  const row = k => el.querySelector(`.mxrow[data-row="${k}"]`), ctl = k => el.querySelector(`.mxctl[data-row="${k}"]`);
  let S = 1, W = 1, token = 0, legs = '';

  function topOf(k, q) {      // where a picture starts, in metres from the top
    if (k === 'hat') return Math.max(0, TOP_Y - 0.03 - q.h);
    if (k === 'top') return TOP_Y + (COLLAR - q.y);
    if (k === 'bottom') return TOP_Y + (COLLAR - q.y);
    return legs === 'shorts' ? SHOES_UP : SHOES;
  }
  const gapOf = () => W * 0.5 + S * 0.46;      // the next piece waits just outside the picture
  const scaleOf = k => k === 'shoes' ? 0.92 : 1;
  function measure() {
    W = el.clientWidth; S = el.clientHeight / (TALL + 0.07);
    const mid = { hat: 0.09, top: 0.50, bottom: legs === 'shorts' ? 1.02 : 1.24, shoes: legs === 'shorts' ? 1.53 : 1.73 };
    for (const k of ROWS) ctl(k).style.top = (mid[k] + 0.035) * S + 'px';
  }
  async function draw() {
    const my = ++token, b = resolveAt('bottom', deckOf('bottom')[indexOf('bottom')]), bq = b && await flatPiece('bottom', b).catch(() => null);
    if (my !== token) return; legs = bq ? bq.key : ''; measure();
    const gap = gapOf();
    await Promise.all(ROWS.map(async k => {
      const deck = deckOf(k), at = indexOf(k), n = deck.length, track = row(k).querySelector('.mxtrack');
      const near = n > 2 ? [-1, 0, 1] : [0];
      const list = await Promise.all(near.map(async d => { const r = resolveAt(k, deck[(at + d + n) % n]); return { d, r, q: r ? await flatPiece(k, r).catch(() => null) : null }; }));
      if (my !== token) return;
      track.style.transition = 'none'; track.style.transform = 'none';
      track.innerHTML = list.map(({ d, r, q }) => {
        if (!r) return d ? '' : `<span class="mxnone" style="top:${0.05 * S}px">No ${NAME[k]}</span>`;
        if (!q) return d ? '' : `<span class="mxnone" style="top:${(topOf(k, { h: .1, y: COLLAR }) + .1) * S}px">${r.label}</span>`;
        const z = scaleOf(k), w = q.w * z * S, h = q.h * z * S;
        return `<img src="${q.url}" class="${d ? 'side' : 'now'}" alt="${d ? '' : r.label.replace(/"/g, '&quot;')}" draggable="false" style="width:${w}px;height:${h}px;left:${W / 2 + (q.x * z) * S + d * gap}px;top:${(topOf(k, q) + 0.035) * S}px">`;
      }).join('');
    }));
  }
  const change = (k, d) => { const deck = deckOf(k), n = deck.length; pick(k, deck[(indexOf(k) + d + n) % n]); };
  function slide(k, d) {
    const t = row(k).querySelector('.mxtrack'); if (reduced) return change(k, d);
    t.style.transition = 'transform .26s cubic-bezier(.3,.7,.3,1)'; t.style.transform = `translateX(${-d * gapOf()}px)`;
    clearTimeout(t._t); t._t = setTimeout(() => change(k, d), 250);
  }
  el.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return; const k = b.closest('[data-row]').dataset.row;
    if (b.dataset.step) return slide(k, +b.dataset.step);
    locked[k] = !locked[k]; b.setAttribute('aria-pressed', String(locked[k])); b.innerHTML = lock(!locked[k]); onLock(k, locked[k]);
  });
  // swipe: the finger's height decides which piece moves
  let drag = null;
  el.addEventListener('pointerdown', e => {
    if (e.target.closest('button')) return;
    const y = (e.clientY - el.getBoundingClientRect().top) / S - 0.035, k = y < TOP_Y - 0.01 ? 'hat' : y < 0.88 ? 'top' : y < (legs === 'shorts' ? SHOES_UP : SHOES) + 0.01 ? 'bottom' : 'shoes';
    drag = { k, x: e.clientX, d: 0, id: e.pointerId, t: row(k).querySelector('.mxtrack') }; drag.t.style.transition = 'none';
  });
  el.addEventListener('pointermove', e => { if (!drag || e.pointerId !== drag.id) return; drag.d = e.clientX - drag.x; if (Math.abs(drag.d) > 6 && !el.hasPointerCapture(e.pointerId)) el.setPointerCapture(e.pointerId); drag.t.style.transform = `translateX(${drag.d}px)`; });
  const end = () => { if (!drag) return; const { k, d, t } = drag; drag = null; if (Math.abs(d) > Math.min(60, W * 0.12)) slide(k, d < 0 ? 1 : -1); else { t.style.transition = 'transform .2s'; t.style.transform = 'none'; } };
  el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end);
  new ResizeObserver(() => { if (el.clientWidth && (el.clientWidth !== W)) draw(); }).observe(el);
  return { draw, locked };
}

// one small picture of a whole outfit, for saved outfits
export async function outfitPicture(pieces, height = 260) {
  const s = height / TALL, cv = document.createElement('canvas'); cv.height = height; cv.width = Math.round(height * 0.5); const c = cv.getContext('2d');
  let legs = '';
  for (const k of ['bottom', 'shoes', 'top', 'hat']) {
    const r = pieces[k]; if (!r) continue; const q = await flatPiece(k, r).catch(() => null); if (!q) continue; if (k === 'bottom') legs = q.key;
    const im = new Image(); im.src = q.url; await im.decode(); const z = k === 'shoes' ? .92 : 1;
    c.drawImage(im, cv.width / 2 + q.x * z * s, (k === 'hat' ? Math.max(0, TOP_Y - 0.03 - q.h) : k === 'shoes' ? (legs === 'shorts' ? SHOES_UP : SHOES) : TOP_Y + (COLLAR - q.y)) * s, q.w * z * s, q.h * z * s);
  }
  return cv.toDataURL('image/webp', 0.9);
}
