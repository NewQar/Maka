// "How we started": a short story film opened from the Story section. Tap or → for next, ← for back, Esc to close.
(() => {
  const btn = document.getElementById('storyBtn');
  if (!btn) return;
  const w = t => t.split(' ').map(x => `<span class="w"><span>${x}</span></span>`).join(' ');
  const SC = [
    { ch: 'The idea', html: `<span class="k">2026 · Kuala Lumpur</span><div class="duo"><i></i><i></i></div><h2>${w('Two dudes.')}<br>${w('One <em>idea.</em>')}</h2><p class="sub">A clothing brand that feels like Southeast Asia, made by people who grew up in it.</p>` },
    { ch: 'Home first', html: `<div class="voices"><span style="--i:0">Kita</span><span style="--i:1">我们</span><span style="--i:2">நாம்</span><span style="--i:3">Kami</span><span style="--i:4">大家</span><span style="--i:5">நாங்கள்</span></div><span class="k">Starting in Malaysia</span><h2>${w('Malay. Chinese.')}<br>${w('<em>Indian.</em>')}</h2><p class="sub">Different cultures, different languages, one local identity worth wearing.</p>` },
    { ch: 'Week one', html: `<span class="k">Week 1</span><h2>${w('Two <em>partners.</em>')}</h2><div class="pair"><div class="ptn l"><b>Chetak Studio</b><small>Manufacturing</small></div><div class="hub">MAKA</div><div class="ptn r"><b>Riwayat</b><small>Media</small></div></div><p class="sub">The hands that make it, and the voice that tells it.</p>` },
    { ch: 'Week two', html: `<span class="k">Week 2</span><div class="web"><div class="wb"><i></i><i></i><i></i><span>maka</span></div><div class="wg"><i></i><i></i><i></i><i></i><i></i><i></i></div></div><h2>${w('The site goes <em>live.</em>')}</h2>` },
    { ch: 'What’s next', html: `<span class="k">Now</span><h2>${w('A home for')}<br>${w('<em>local</em> brands.')}</h2><p class="sub">A marketplace for Malaysian labels, and a brand identity that starts here and grows across Southeast Asia.</p><button class="enter">Explore the marketplace</button>` }
  ];
  const LEN = 4600;
  let el, i, t, start;
  const show = n => {
    i = Math.max(0, Math.min(SC.length - 1, n));
    el.querySelectorAll('.sc').forEach((s, k) => s.classList.toggle('on', k === i));
    el.querySelectorAll('.segs b').forEach((b, k) => { b.className = k < i ? 'done' : k === i ? 'now' : ''; });
    el.querySelector('.chap').textContent = `0${i + 1} · ${SC[i].ch}`;
    clearTimeout(t); if (i < SC.length - 1) t = setTimeout(() => show(i + 1), LEN);
  };
  const close = () => {
    clearTimeout(t); el.classList.add('out'); document.removeEventListener('keydown', key);
    setTimeout(() => { el.remove(); document.documentElement.classList.remove('os-on'); btn.focus({ preventScroll: true }); }, 700);
  };
  const key = e => { if (e.key === 'Escape') close(); else if (e.key === 'ArrowRight') show(i + 1); else if (e.key === 'ArrowLeft') show(i - 1); };
  btn.onclick = () => {
    el = document.createElement('div'); el.id = 'ourstory'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'How MAKA started');
    el.style.setProperty('--len', LEN / 1000 + 's');
    el.innerHTML = `<div class="grain"></div><div class="glow"></div>
      <div class="segs">${SC.map(() => '<b><i></i></b>').join('')}</div>
      <div class="bar"><span class="mark">MAKA</span><button class="skip">Close ✕</button></div>
      ${SC.map((s, k) => `<section class="sc sc${k + 1}">${`<div>${s.html}</div>`}</section>`).join('')}
      <div class="chap"></div><button class="nav pv" aria-label="Back"></button><button class="nav nx" aria-label="Next"></button>`;
    document.body.appendChild(el); document.documentElement.classList.add('os-on');
    el.querySelector('.skip').onclick = close;
    el.querySelector('.pv').onclick = () => show(i - 1);
    el.querySelector('.nx').onclick = () => show(i + 1);
    el.querySelector('.enter').onclick = () => { close(); const m = document.getElementById('marketplace'); m && setTimeout(() => m.scrollIntoView({ behavior: 'smooth' }), 300); };
    document.addEventListener('keydown', key);
    requestAnimationFrame(() => requestAnimationFrame(() => { el.classList.add('in'); show(0); }));
    el.querySelector('.skip').focus({ preventScroll: true });
  };
})();
