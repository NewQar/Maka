// Motion layer: scroll reveals, hero type, city marquee, tilt, count-ups, cursor and the footer wordmark.
// Everything here is extra. If it doesn't run, the site still works and nothing stays hidden.
(() => {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fine = matchMedia('(pointer: fine)').matches;
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const root = document.documentElement;
  root.classList.add('fx');

  /* scroll progress */
  const bar = document.createElement('div'); bar.className = 'fxbar'; document.body.appendChild(bar);
  let lastY = scrollY, vel = 0;
  const onScroll = () => {
    const h = root.scrollHeight - innerHeight; bar.style.transform = `scaleX(${h > 0 ? scrollY / h : 0})`;
    vel = scrollY - lastY; lastY = scrollY;
  };
  addEventListener('scroll', onScroll, { passive: true }); onScroll();

  /* city marquee under the hero */
  const quick = $('#quick');
  if (quick) {
    const cities = ['Kuala Lumpur', 'George Town', 'Ipoh', 'Melaka', 'Johor Bahru', 'Kota Bharu', 'Kuala Terengganu', 'Kuching', 'Kota Kinabalu', 'Alor Setar', 'Kuantan', 'Seremban'];
    const run = cities.map((c, i) => `<span class="${i % 2 ? 'o' : ''}">${c}</span><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M10 1 L13 7 L19 10 L13 13 L10 19 L7 13 L1 10 L7 7 Z"/></svg>`).join('');
    const m = document.createElement('div'); m.className = 'fxmarq'; m.setAttribute('aria-hidden', 'true');
    m.innerHTML = `<a class="fxmarq-in" href="#kota" tabindex="-1"><div>${run}</div><div>${run}</div></a>`;
    quick.after(m);
    if (!reduce) {
      let x = 0, w = 0; const inner = m.querySelector('.fxmarq-in');
      const tick = () => {
        w = w || inner.firstElementChild.offsetWidth;
        x -= 0.6 + Math.min(14, Math.abs(vel) * 0.35); vel *= 0.9;
        if (w && -x >= w) x += w;
        inner.style.transform = `translate3d(${x}px,0,0)`; requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
      addEventListener('resize', () => { w = 0; });
    }
  }

  /* footer: giant wordmark */
  const foot = $('#mainFooter');
  if (foot) {
    const big = document.createElement('div'); big.className = 'fxword'; big.setAttribute('aria-hidden', 'true');
    big.innerHTML = [...'MAKA'].map((l, i) => `<span style="--i:${i}">${l}</span>`).join('');
    foot.querySelector('.wrap').appendChild(big);
    foot.insertAdjacentHTML('beforebegin', '<div class="fxband" aria-hidden="true"><svg viewBox="0 0 1200 40" preserveAspectRatio="none"><path d="M0 38 ' + Array.from({ length: 30 }, (_, i) => `L${i * 40 + 20} 4 L${i * 40 + 40} 38`).join(' ') + '"/></svg></div>');
  }

  if (reduce) return;

  /* hero headline: words rise in */
  const splitHero = () => {
    const h = $('#hh'); if (root.classList.contains('intro-on')) return false; if (!h || h.dataset.fx || !h.textContent.trim()) return false;
    h.dataset.fx = 1; let i = 0;
    const walk = node => [...node.childNodes].forEach(n => {
      if (n.nodeType === 3) {
        const frag = document.createDocumentFragment();
        n.textContent.split(/(\s+)/).forEach(t => { if (!t) return; if (/^\s+$/.test(t)) frag.append(t); else { const s = document.createElement('span'); s.className = 'fxw'; s.innerHTML = `<span style="--d:${i++ * 70}ms">${t}</span>`; frag.append(s); } });
        n.replaceWith(frag);
      } else if (n.nodeType === 1) walk(n);
    });
    walk(h); requestAnimationFrame(() => h.classList.add('fxin'));
    return true;
  };

  /* count-up numbers in the hero stats */
  const countUp = () => $$('#stats b').forEach(b => {
    const n = parseInt(b.textContent, 10); if (!n || b.dataset.fx) return; b.dataset.fx = 1;
    const t0 = performance.now(), D = 1200, sfx = b.textContent.replace(/^\d+/, '');
    const step = t => { const k = Math.min(1, (t - t0) / D); b.textContent = Math.round(n * (1 - Math.pow(1 - k, 3))) + sfx; if (k < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  });

  /* scroll reveals */
  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('fxon'); io.unobserve(e.target); } }), { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
  const REVEAL = '.sh, .card, .lab, .stgrid figure, .pc, .post, .quick > *, .story > *, .kmap, .kpanel, .news > *, .partners > *';
  const scan = () => {
    splitHero(); countUp();
    const groups = new Map();
    $$(REVEAL).forEach(el => {
      if (el.dataset.rv || el.closest('#modal, #drawer, .fit, #intro, #ourstory, #acct')) return;
      el.dataset.rv = 1; el.classList.add('rv');
      if (el.matches('.stgrid figure')) el.classList.add('rvclip');
      const p = el.parentElement, k = (groups.get(p) || 0); groups.set(p, k + 1);
      el.style.setProperty('--rd', Math.min(k, 6) * 70 + 'ms');
      const r = el.getBoundingClientRect();
      if (r.top < innerHeight && r.bottom > 0 && r.left < innerWidth) requestAnimationFrame(() => el.classList.add('fxon')); else io.observe(el);
    });
  };
  let q = 0; new MutationObserver(() => { cancelAnimationFrame(q); q = requestAnimationFrame(scan); }).observe($('#mainSite') || document.body, { childList: true, subtree: true });
  new MutationObserver(() => { if (!root.classList.contains('intro-on')) scan(); }).observe(root, { attributes: true, attributeFilter: ['class'] });
  scan();
  const wio = new IntersectionObserver(es => es.forEach(e => e.isIntersecting && e.target.classList.add('fxon')), { threshold: 0.3 });
  $$('.fxword, .fxband').forEach(el => wio.observe(el));

  if (!fine) return;

  /* hero look card: tilts toward the mouse */
  const look = $('.hero .look');
  if (look) {
    look.addEventListener('pointermove', e => { const r = look.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
      look.style.transform = `perspective(1100px) rotateY(${x * 7}deg) rotateX(${-y * 7}deg)`; look.style.setProperty('--gx', (x + .5) * 100 + '%'); look.style.setProperty('--gy', (y + .5) * 100 + '%'); });
    look.addEventListener('pointerleave', () => { look.style.transform = ''; });
  }

  /* magnetic main buttons */
  document.addEventListener('pointermove', e => {
    const b = e.target.closest('.btn.pri, .btn.gold'); if (!b || b.closest('.fit, #acct, #modal')) return;
    const r = b.getBoundingClientRect(); b.style.transform = `translate(${(e.clientX - r.left - r.width / 2) * .18}px, ${(e.clientY - r.top - r.height / 2) * .25}px)`;
  });
  document.addEventListener('pointerout', e => { const b = e.target.closest && e.target.closest('.btn.pri, .btn.gold'); if (b && !b.contains(e.relatedTarget)) b.style.transform = ''; });

  /* cursor: a small dot that says "View" over pieces */
  const cur = document.createElement('div'); cur.className = 'fxcur'; cur.innerHTML = '<span></span>'; document.body.appendChild(cur);
  let cx = innerWidth / 2, cy = innerHeight / 2, tx = cx, ty = cy;
  addEventListener('pointermove', e => {
    tx = e.clientX; ty = e.clientY; cur.classList.add('on');
    const t = e.target.closest && e.target.closest('.card .media, .stgrid figure, .kmap .pin, a, button, input, select, textarea, canvas, .fit');
    const view = t && t.matches('.card .media, .stgrid figure') && !e.target.closest('button');
    cur.classList.toggle('view', !!view); cur.firstChild.textContent = view ? (t.matches('.stgrid figure') ? 'Look' : 'View') : '';
    cur.classList.toggle('hide', !!t && !view);
  }, { passive: true });
  document.addEventListener('pointerleave', () => cur.classList.remove('on'));
  const loop = () => { cx += (tx - cx) * .22; cy += (ty - cy) * .22; cur.style.transform = `translate3d(${cx}px,${cy}px,0)`; requestAnimationFrame(loop); };
  requestAnimationFrame(loop);
})();
