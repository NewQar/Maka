// Kota Map: an interactive map of Malaysia. Tap a city to see its labels, its pieces and the craft it's known for.
// Labels get a city in the admin (Labels > City). Cities with no labels yet ask shoppers to suggest one.
export const CITIES = [
  { id: 'kl', name: 'Kuala Lumpur', area: 'Klang Valley', motif: 'rebung', line: 'Where the scene is loudest.', about: 'Malls, night markets and mamak tables, all in one night. Most of MAKA’s first labels started here, from SS15 to PJ.', craft: ['Street graphics', 'Caps', 'Utility fits'] },
  { id: 'penang', name: 'George Town', area: 'Penang', motif: 'tile', line: 'Heritage on every corner.', about: 'Old shophouses, street art and Peranakan tiles. A city where old and new sit side by side.', craft: ['Peranakan tiles', 'Nyonya kebaya', 'Street art'] },
  { id: 'ipoh', name: 'Ipoh', area: 'Perak', motif: 'wave', line: 'Slow city, sharp taste.', about: 'Old town cafés, limestone hills and an easy pace. Laid-back fits that still look put together.', craft: ['Old town', 'Limestone hills', 'Kopi culture'] },
  { id: 'melaka', name: 'Melaka', area: 'Melaka', motif: 'tile', line: 'Where the trade routes met.', about: 'Malay, Chinese, Peranakan, Portuguese and Indian stories in one old port town.', craft: ['Peranakan beadwork', 'Kebaya', 'Jonker Street'] },
  { id: 'seremban', name: 'Seremban', area: 'Negeri Sembilan', motif: 'rebung', line: 'Roofs like buffalo horns.', about: 'Home of Minangkabau heritage, with its sweeping curved roofs and strong sense of custom.', craft: ['Minangkabau roofs', 'Adat', 'Songket'] },
  { id: 'jb', name: 'Johor Bahru', area: 'Johor', motif: 'wave', line: 'A border city, always moving.', about: 'Busy, fast and next door to Singapore. People here dress for the heat and the hustle.', craft: ['Night markets', 'Border energy', 'Ghazal'] },
  { id: 'kb', name: 'Kota Bharu', area: 'Kelantan', motif: 'songket', line: 'Craft runs deep here.', about: 'Batik, songket, silverwork and the giant wau kites. Some of Malaysia’s best-known crafts come from Kelantan.', craft: ['Batik', 'Songket', 'Wau kites'] },
  { id: 'kt', name: 'Kuala Terengganu', area: 'Terengganu', motif: 'songket', line: 'Woven by hand.', about: 'Songket weavers, batik makers and wooden boat builders along the coast.', craft: ['Songket', 'Batik', 'Boat building'] },
  { id: 'kuantan', name: 'Kuantan', area: 'Pahang', motif: 'wave', line: 'East coast, easy days.', about: 'Long beaches and a calm east coast pace. Pahang is known for its own woven cloth, tenun Pahang.', craft: ['Tenun Pahang', 'Beaches', 'Batik'] },
  { id: 'alorsetar', name: 'Alor Setar', area: 'Kedah', motif: 'rebung', line: 'Green to the horizon.', about: 'Paddy fields as far as you can see. Simple, practical, made for the sun.', craft: ['Paddy fields', 'Wau', 'Kampung life'] },
  { id: 'kuching', name: 'Kuching', area: 'Sarawak', motif: 'pua', line: 'Patterns with meaning.', about: 'Iban pua kumbu weaving and Orang Ulu beadwork, where every pattern tells a story.', craft: ['Pua kumbu', 'Orang Ulu beadwork', 'Sape'] },
  { id: 'miri', name: 'Miri', area: 'Sarawak', motif: 'bead', line: 'Northern Sarawak.', about: 'A gateway to the highlands of the Orang Ulu, known for their beadwork and the sape.', craft: ['Beadwork', 'Sape', 'Highlands'] },
  { id: 'kk', name: 'Kota Kinabalu', area: 'Sabah', motif: 'bead', line: 'Under the mountain.', about: 'Kadazan-Dusun and Rungus beadwork, with Mount Kinabalu watching over everything.', craft: ['Rungus beadwork', 'Kadazan-Dusun', 'Mount Kinabalu'] }
];
const PT_KEY = { kl: 'kl', penang: 'penang', ipoh: 'ipoh', melaka: 'melaka', seremban: 'seremban', jb: 'jb', kb: 'kb', kt: 'kt', kuantan: 'kuantan', alorsetar: 'alorsetar', kuching: 'kuching', miri: 'miri', kk: 'kk' };
const MOTIF = {
  rebung: '<path d="M0 40 L10 8 L20 40 M20 40 L30 8 L40 40" fill="none" stroke="currentColor" stroke-width="1.4"/>',
  tile: '<circle cx="20" cy="20" r="7" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M20 0 Q28 12 20 20 Q12 12 20 0 M20 40 Q28 28 20 20 Q12 28 20 40 M0 20 Q12 12 20 20 Q12 28 0 20 M40 20 Q28 12 20 20 Q28 28 40 20" fill="none" stroke="currentColor" stroke-width="1"/>',
  songket: '<path d="M20 2 L38 20 L20 38 L2 20 Z M20 12 L28 20 L20 28 L12 20 Z" fill="none" stroke="currentColor" stroke-width="1.4"/>',
  pua: '<path d="M0 30 L10 10 L20 30 L30 10 L40 30 M10 10 l0 -6 l5 0 M30 10 l0 -6 l-5 0" fill="none" stroke="currentColor" stroke-width="1.4"/>',
  bead: '<circle cx="10" cy="10" r="3" fill="currentColor"/><circle cx="30" cy="30" r="3" fill="currentColor"/><circle cx="30" cy="10" r="1.6" fill="currentColor"/><circle cx="10" cy="30" r="1.6" fill="currentColor"/>',
  wave: '<path d="M0 14 Q10 4 20 14 T40 14 M0 32 Q10 22 20 32 T40 32" fill="none" stroke="currentColor" stroke-width="1.4"/>'
};
const motifBg = m => `url("data:image/svg+xml,${encodeURIComponent(`<svg xmlns='http://www.w3.org/2000/svg' width='40' height='40' viewBox='0 0 40 40'>${MOTIF[m].replace(/currentColor/g, '#d6a53a').replace(/"/g, "'")}</svg>`)}")`;

export async function initKota({ root, brands, products, productCard, esc }) {
  const { MAP } = await import('./kota-geo.js');
  const W = MAP.w, H = MAP.h, FULL = [0, 0, W, H];
  const at = id => MAP.pts[PT_KEY[id]];
  const labelsIn = id => brands.filter(b => b.city === id);
  const piecesIn = id => { const ids = labelsIn(id).map(b => b.id); return products.filter(p => ids.includes(p.brand)).slice(0, 8); };
  let cur = null, vb = FULL.slice(), anim = 0, tour = 0;

  root.innerHTML = `
    <div class="kmap">
      <svg viewBox="${FULL.join(' ')}" role="group" aria-label="Map of Malaysia. Pick a city.">
        <defs><pattern id="kdots" width="6" height="6" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.15" fill="rgba(239,231,212,.55)"/></pattern>
          <radialGradient id="kglow"><stop offset="0" stop-color="#d6a53a" stop-opacity=".55"/><stop offset="1" stop-color="#d6a53a" stop-opacity="0"/></radialGradient></defs>
        <path class="near" d="${MAP.near}"/>
        <path class="land" d="${MAP.my}"/>
        <path class="land dots" d="${MAP.my}"/>
        <path class="route" id="kroute" d=""/>
        <circle class="halo" id="khalo" r="0" cx="0" cy="0"/>
        ${CITIES.map(c => { const [x, y] = at(c.id), n = labelsIn(c.id).length; return `<g class="pin${n ? ' has' : ''}" data-city="${c.id}" tabindex="0" role="button" aria-label="${esc(c.name)}, ${n} label${n === 1 ? '' : 's'}" transform="translate(${x} ${y})"><g class="pi">
          <circle class="hit" r="16"/><circle class="ring" r="9"/><circle class="dot" r="4.5"/>${n ? `<text class="n" y="-12">${n}</text>` : ''}<text class="nm" x="10" y="4">${esc(c.name)}</text></g></g>`; }).join('')}
      </svg>
      <div class="kctl"><button class="btn" id="ktour">▶ Take the tour</button><button class="btn" id="kall" hidden>Show all of Malaysia</button></div>
      <p class="khint">Tap a city</p>
    </div>
    <aside class="kpanel" id="kpanel" aria-live="polite"></aside>`;
  const svg = root.querySelector('svg'), panel = root.querySelector('#kpanel'), route = root.querySelector('#kroute'), halo = root.querySelector('#khalo');

  const setVB = v => { vb = v; svg.setAttribute('viewBox', v.map(n => n.toFixed(1)).join(' ')); root.style.setProperty('--kz', (v[2] / (svg.clientWidth || W)).toFixed(3)); };
  addEventListener('resize', () => setVB(vb));
  const fly = to => {
    cancelAnimationFrame(anim); const from = vb.slice(), t0 = performance.now(), D = 1100;
    const step = t => { const k = Math.min(1, (t - t0) / D), e = k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
      setVB(from.map((f, i) => f + (to[i] - f) * e)); if (k < 1) anim = requestAnimationFrame(step); };
    anim = requestAnimationFrame(step);
  };
  const viewFor = id => { const [x, y] = at(id), w = innerWidth < 700 ? 300 : 380, h = w * H / W; return [Math.max(-40, Math.min(W - w + 40, x - w / 2)), Math.max(-30, Math.min(H - h + 30, y - h / 2)), w, h]; };

  function intro() {
    const n = brands.filter(b => b.city).length, cities = new Set(brands.map(b => b.city).filter(Boolean)).size;
    panel.style.removeProperty('--motif');
    panel.innerHTML = `<p class="eyebrow">Kota Map</p><h3 class="kname">Malaysia, city by city</h3>
      <p class="kabout">Every city dresses differently. Tap a pin to see who makes clothes there, what they make, and the craft the place is known for.</p>
      <div class="kstats"><div><b>${n}</b><span>labels on the map</span></div><div><b>${cities}</b><span>cities so far</span></div><div><b>${CITIES.length}</b><span>cities to fill</span></div></div>
      <p class="kabout" style="opacity:.7">Know a label from your city? Tap your city and tell us.</p>`;
  }
  function show(id, fromTour) {
    const c = CITIES.find(x => x.id === id); if (!c) return;
    if (!fromTour) stopTour();
    cur = id; root.classList.add('zoomed'); root.querySelector('#kall').hidden = false;
    svg.querySelectorAll('.pin').forEach(p => p.classList.toggle('on', p.dataset.city === id));
    fly(viewFor(id));
    const [x, y] = at(id), [kx, ky] = at('kl');
    route.setAttribute('d', id === 'kl' ? '' : `M${kx} ${ky} Q${(kx + x) / 2} ${Math.min(ky, y) - Math.abs(x - kx) * .25 - 30} ${x} ${y}`);
    route.classList.remove('go'); void route.getBBox(); route.classList.add('go');
    halo.setAttribute('cx', x); halo.setAttribute('cy', y); halo.classList.remove('go'); void halo.getBBox(); halo.classList.add('go');
    const ls = labelsIn(id), ps = piecesIn(id);
    panel.style.setProperty('--motif', motifBg(c.motif));
    panel.innerHTML = `<div class="kmotif"></div><p class="eyebrow">${esc(c.area)}</p><h3 class="kname">${esc(c.name)}</h3><p class="kline">${esc(c.line)}</p>
      <p class="kabout">${esc(c.about)}</p><div class="kcraft">${c.craft.map(t => `<span>${esc(t)}</span>`).join('')}</div>
      ${ls.length ? `<h4 class="ksub">Labels from here <small>${ls.length}</small></h4><div class="klabels">${ls.map(b => `<div class="klab"><i>${esc(b.name.slice(0, 1))}</i><span><b>${esc(b.name)}</b><small>${esc(b.type || '')}</small></span>${b.url ? `<a href="${esc(b.url)}" target="_blank" rel="noopener" aria-label="${esc(b.name)} shop">↗</a>` : ''}</div>`).join('')}</div>` : `<h4 class="ksub">No labels here yet</h4><p class="kabout">${esc(c.name)} is waiting for its first MAKA label.</p>`}
      ${ps.length ? `<h4 class="ksub">Wear ${esc(c.name)}</h4><div class="kpieces">${ps.map(productCard).join('')}</div>` : ''}
      <form class="knom"><b>Know a label from ${esc(c.name)}?</b><input name="label" placeholder="Label name" maxlength="80" required aria-label="Label name"><input name="link" placeholder="Instagram, TikTok or shop link (optional)" maxlength="200" aria-label="Link"><button class="btn gold">Tell us</button><small class="kmsg" role="status"></small></form>`;
    panel.querySelector('.knom').onsubmit = async e => {
      e.preventDefault(); const f = e.target, msg = f.querySelector('.kmsg'), b = f.querySelector('button'); b.disabled = true;
      const r = await fetch('/api/nominate', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Maka': '1' }, body: JSON.stringify({ city: id, ...Object.fromEntries(new FormData(f)) }) }).catch(() => null);
      const j = r ? await r.json().catch(() => ({})) : {};
      if (r && r.ok) { f.reset(); msg.textContent = 'Thanks! We’ll reach out to them.'; } else { msg.textContent = j.error || 'That didn’t send. Try again.'; }
      b.disabled = false;
    };
    if (innerWidth < 900 && !fromTour) panel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }
  function reset() { stopTour(); cur = null; root.classList.remove('zoomed'); root.querySelector('#kall').hidden = true; svg.querySelectorAll('.pin').forEach(p => p.classList.remove('on')); route.setAttribute('d', ''); fly(FULL); intro(); }
  const order = ['kl', 'penang', 'ipoh', 'alorsetar', 'kb', 'kt', 'kuantan', 'jb', 'melaka', 'seremban', 'kuching', 'miri', 'kk'];
  function stopTour() { if (tour) { clearInterval(tour); tour = 0; root.querySelector('#ktour').textContent = '▶ Take the tour'; } }
  root.querySelector('#ktour').onclick = () => {
    if (tour) return stopTour();
    let i = cur ? (order.indexOf(cur) + 1) % order.length : 0; show(order[i], true);
    tour = setInterval(() => { i = (i + 1) % order.length; show(order[i], true); }, 4200);
    root.querySelector('#ktour').textContent = '❚❚ Stop the tour';
  };
  root.querySelector('#kall').onclick = reset;
  svg.addEventListener('click', e => { const g = e.target.closest('.pin'); if (g) show(g.dataset.city); });
  svg.addEventListener('keydown', e => { const g = e.target.closest('.pin'); if (g && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); show(g.dataset.city); } });
  new IntersectionObserver(es => { if (!es[0].isIntersecting) stopTour(); }).observe(root);
  setVB(FULL); intro();
  return { refresh: (b, p) => { brands = b; products = p; } };
}
