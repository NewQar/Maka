// MAKA intro: plays once per visitor (or with ?intro in the address). Skip with the button, Esc or Enter.
(() => {
  const html = document.documentElement, el = document.getElementById('intro');
  if (!el || !html.classList.contains('intro-on')) return;
  const LABELS = ['MAKA', 'The Cap City', 'SVG Worldwide', 'Pestle & Mortar', 'Futuremade Studio', 'Nerdunit'];
  const SPOTS = [[18, 26, -6], [80, 22, 5], [12, 70, 4], [86, 64, -5], [30, 86, -3], [70, 88, 6]];
  const cloud = el.querySelector('.cloud');
  cloud.innerHTML = LABELS.map((n, i) => `<span class="ilab" style="--x:${SPOTS[i][0]}%;--y:${SPOTS[i][1]}%;--r:${SPOTS[i][2]}deg;--ty:${44 + i * 8}%">${n}</span>`).join('');

  const scenes = [...el.querySelectorAll('.sc')], chap = el.querySelector('.chap');
  const CH = ['01 · The streets', '02 · The makers', '03 · One place', '04 · Try it on', '05 · MAKA'];
  const AT = [0, 2600, 5000, 7400, 9800], END = 12600;
  let timers = [], done = false;
  const show = i => {
    scenes.forEach((s, k) => s.classList.toggle('on', k === i));
    el.className = el.className.replace(/\bs\d\b/g, '').trim() + ' s' + (i + 1);
    chap.textContent = CH[i];
  };
  const finish = () => {
    if (done) return; done = true;
    timers.forEach(clearTimeout);
    try { localStorage.setItem('maka-intro-seen', '1'); } catch { }
    el.classList.add('out');
    setTimeout(() => { html.classList.remove('intro-on'); el.remove(); document.removeEventListener('keydown', key); }, 950);
  };
  const key = e => { if (e.key === 'Escape' || e.key === 'Enter') finish(); };
  document.addEventListener('keydown', key);
  el.querySelector('.skip').onclick = finish;
  el.querySelector('.enter').onclick = finish;
  el.style.setProperty('--len', END / 1000 + 's');
  requestAnimationFrame(() => requestAnimationFrame(() => {
    el.classList.add('run'); show(0);
    AT.forEach((t, i) => i && timers.push(setTimeout(() => show(i), t)));
    timers.push(setTimeout(finish, END));
  }));
  el.querySelector('.skip').focus({ preventScroll: true });
})();
