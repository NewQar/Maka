/* =====================================================================
   MAKA CONTENT — edit this file to change what the site says and sells.
   1. SETTINGS  2. PARTNERS (Riwayat, Chetak)  3. BRANDS  4. PRODUCTS
   5. PAGE (hero, perks, collections, story, news)  6. FITTING ROOM
   ===================================================================== */

/* ---------- 1. SETTINGS ---------- */
export const SETTINGS = {
  currency: 'RM',
  email: 'hello@maka.example',
  announce: 'Launch offer: 20% off the MAKA first batch until 30 November.',
  announceUntil: '2026-11-30',   // the bar hides itself after this day (Malaysia time). Leave '' to always show it.
  checked: 'Nov 2026'
};

/* ---------- 2. PARTNERS ---------- */
export const RIWAYAT = {
  name: 'Riwayat',
  tagline: "Stories that keep local brands in people's mouths.",
  feedTitle: 'Latest from Riwayat',
  feedSub: 'Tap a post to watch it, and follow Riwayat for more.',
  team: [
    { name: 'Naim Rudy', role: 'Co-founder' },
    { name: 'Ammar Riwayat', role: 'Co-founder' },
    { name: 'Irman', role: 'Lawyer' },
    { name: 'Qardhawi', role: 'Team member' }
  ],
  tiktok: 'https://www.tiktok.com/@riwayatkitaaa',
  instagram: '',
  /* url: paste a TikTok video link (open the video > Share > Copy link), e.g.
     https://www.tiktok.com/@riwayatkitaaa/video/1234567890123456789
     It plays right on the site. Leave '' and the card opens Riwayat's TikTok profile. */
  social: [
    { type: 'TikTok', url: '', caption: 'Behind the seams', brand: 'MAKA × Chetak', featured: true },
    { type: 'Instagram', url: '', caption: 'Night market lookbook', brand: 'Riwayat × MAKA', featured: true },
    { type: 'TikTok', url: '', caption: 'Collab announcement', brand: 'MAKA', featured: true },
    { type: 'Instagram', url: '', caption: 'Label spotlight', brand: 'Riwayat' },
    { type: 'TikTok', url: '', caption: 'The making-of', brand: 'Chetak Studio' },
    { type: 'Instagram', url: '', caption: 'Community recap', brand: 'Riwayat' }
  ]
};
export const CHETAK = {
  name: 'Chetak Studio',
  tagline: 'The hands that bring Malaysian designs to life.',
  panels: [
    { num: '01', title: 'Design', body: 'From concept sketches to print-ready artwork, our designers work with you to build a visual language that is yours.' },
    { num: '02', title: 'Print', body: 'Screen print, DTG, embroidery and heat transfer. We match the technique to the fabric and the feeling you want.' },
    { num: '03', title: 'Manufacture', body: 'Small-batch friendly. We cut, sew and QC every piece in-house so the first unit and the last unit look the same.' }
  ],
  aboutTitle: 'Built for local makers',
  aboutBody: [
    'Chetak Studio started as a small print shop in Petaling Jaya. We grew because Malaysian designers kept coming back, not just for the quality but because we took the time to understand what the design meant.',
    'Today we are the production partner for MAKA and a growing list of local labels. If you are a designer with an idea and not much more, we are the right people to call.',
    'We handle the whole chain: concept, artwork, sampling, printing, cutting, sewing. You handle the brand.'
  ],
  team: [
    { name: 'Haziq', role: 'Co-founder' },
    { name: 'Syafiqah', role: 'Co-founder' },
    { name: 'Qardhawi', role: 'Lead Designer' },
    { name: 'Tom', role: 'Designer' },
    { name: 'Pijol', role: 'Designer' },
    { name: 'Din', role: 'Designer' },
    { name: 'Elly', role: 'Sales' }
  ]
};

/* ---------- 3. BRANDS ---------- */
export const BRANDS = [
  { id: 'maka', name: 'MAKA', type: 'Shirts, jackets, caps', note: 'Quiet Malaysian streetwear. Printed by Chetak Studio.', city: 'kl' },
  { id: 'tcc', name: 'The Cap City', type: 'Caps', note: 'Started in 2013 in SS15, Subang Jaya, by Nigel Sparks.', url: 'https://thecapcity.com/', city: 'kl' },
  { id: 'svg', name: 'SVG Worldwide', type: 'Tees, denim, cargo', note: 'Premium streetwear from designer Ashraf Anuar.', url: 'https://savageworldwide.com.my/' },
  { id: 'pmc', name: 'Pestle & Mortar Clothing', type: 'Tees, shirts, caps', note: 'Heritage graphics and collabs since 2010.', url: 'https://pestlemortarclothing.com/' },
  { id: 'ftmd', name: 'Futuremade Studio', type: 'Pants, shirts, shorts', note: 'Utility cuts and muted colours, Petaling Jaya.', url: 'https://futuremadestudio.com/', city: 'kl' },
  { id: 'nerd', name: 'Nerdunit', type: 'Tees, caps, shorts', note: 'Kuala Lumpur graphic streetwear since 2013.', url: 'https://www.nerdunit.my/', city: 'kl' }
];

/* ---------- 4. PRODUCTS ----------
   cat: Shirts | Jackets | Pants | Hats
   style (3D shape): tee, longsleeve, hoodie, coach, biker, straight, wide, relaxed, shorts, cap, fitted, bucket
   fabric: jersey, linen, fleece, nylon, cord, denim, twill, canvas
   colors: [name, hex, soldOut?]   was: old price   best: show in Best sellers
   decal: MAKA's own prints (rebung, malam, tumpal) or 'pocket'. Other labels' artwork is not drawn. */
export const PRODUCTS = [
  { id: 'rebung', brand: 'maka', cat: 'Shirts', style: 'tee', fabric: 'jersey', decal: 'rebung', name: 'Rebung Tee', price: 129, was: 162, best: 1,
    colors: [['Forest', '#1d3a30'], ['Bone', '#e4dfd2'], ['Black', '#1b1b1d']], desc: 'Heavyweight boxy cotton. A bamboo-shoot pattern reduced to one line at the hem.' },
  { id: 'malam', brand: 'maka', cat: 'Shirts', style: 'tee', fabric: 'jersey', decal: 'malam', name: 'Pasar Malam Shirt', price: 169, was: 212,
    colors: [['Hibiscus', '#7a2a2e'], ['Midnight', '#1c2733']], desc: 'A relaxed shirt with a night-market print you only notice up close.' },
  { id: 'hujan', brand: 'maka', cat: 'Jackets', style: 'coach', fabric: 'nylon', lining: '#b8913a', name: 'Hujan Coach Jacket', price: 289, was: 361, best: 1,
    colors: [['Forest', '#12261f'], ['Midnight', '#1c2733']], desc: 'Light and water-resistant, with a flash of songket gold on the lining.' },
  { id: 'topi', brand: 'maka', cat: 'Hats', style: 'cap', fabric: 'twill', decal: 'tumpal', name: 'Topi Cap', price: 89, was: 112, best: 1,
    colors: [['Hijau', '#2c5a4a'], ['Emas', '#a98a3c'], ['Merah', '#7a2a2e']], desc: 'Six-panel cap with tumpal stitching under the brim.' },

  { id: 'tcc-klf', brand: 'tcc', cat: 'Hats', style: 'fitted', fabric: 'twill', name: "TCC 'KL Legacy' Fitted Cap", price: 215, best: 1,
    colors: [['Black', '#1b1b1d'], ['Red', '#9e2a26'], ['Green', '#1f4d36'], ['Navy', '#1f2a44']], desc: 'Structured fitted cap from The Cap City\'s best-selling KL Legacy line.' },

  { id: 'svg-astral-tee', brand: 'svg', cat: 'Shirts', style: 'tee', fabric: 'jersey', name: 'Astral Kid Tee', price: 199,
    colors: [['Black', '#1b1b1d', 1], ['Cream', '#e9e2d0', 1]], desc: 'From the Astral Kid line. The 3D model shows the cut only, without the print.' },
  { id: 'svg-cargo', brand: 'svg', cat: 'Pants', style: 'wide', fabric: 'canvas', name: 'Astral Cargo Pants', price: 389, best: 1,
    colors: [['V2 Black', '#1f1f21'], ['Beige', '#c9b994', 1], ['Dark Green', '#2f3d2c', 1]], desc: 'Roomy cargo pants with side pockets.' },
  { id: 'svg-jeans', brand: 'svg', cat: 'Pants', style: 'straight', fabric: 'denim', name: 'Astral Jeans', price: 389,
    colors: [['Blue', '#3d5a80', 1], ['Black', '#232327', 1]], desc: 'Straight-leg denim from the Astral line.' },

  { id: 'pmc-pocket', brand: 'pmc', cat: 'Shirts', style: 'tee', fabric: 'jersey', decal: 'pocket', name: 'Monogram Logo Pocket Tee', price: 229,
    colors: [['Olive Green', '#5b6340']], desc: "Pestle & Mortar's pocket tee. The 3D model shows the cut and pocket, without the logo." },
  { id: 'pmc-rppc', brand: 'pmc', cat: 'Shirts', style: 'tee', fabric: 'jersey', name: 'RPPC Monogram Tee', price: 189,
    colors: [['Black', '#1b1b1d', 1], ['Cream', '#e9e2d0', 1]], desc: 'From the Royal Pahang Polo Club × Pestle & Mortar collection.' },
  { id: 'pmc-oxford', brand: 'pmc', cat: 'Shirts', style: 'longsleeve', fabric: 'linen', name: 'Monogram Logo Hi-Dense Oxford Shirt', price: 429,
    colors: [['Navy Blue', '#1f2a44']], desc: 'Long-sleeve oxford shirt.' },
  { id: 'pmc-cap', brand: 'pmc', cat: 'Hats', style: 'cap', fabric: 'twill', name: 'Monogram Cap', price: 209,
    colors: [['Black', '#1b1b1d']], desc: 'Curved-brim cap.' },
  { id: 'pmc-5p', brand: 'pmc', cat: 'Hats', style: 'cap', fabric: 'twill', name: 'Legacy 5P Cap', price: 111.3, was: 159,
    colors: [['Black', '#1b1b1d']], desc: 'Five-panel cap, currently on sale.' },

  { id: 'ftmd-knee', brand: 'ftmd', cat: 'Pants', style: 'relaxed', fabric: 'canvas', name: 'Relaxed Double Knee Pants', price: 399, best: 1,
    colors: [['Black', '#1f1f21'], ['Brown', '#5a4030']], desc: 'Relaxed work pants with a reinforced double knee.' },
  { id: 'ftmd-shorts', brand: 'ftmd', cat: 'Pants', style: 'shorts', fabric: 'twill', name: 'Soft Creased Shorts', price: 329,
    colors: [['Black', '#1f1f21'], ['Desert Brown', '#8a6a4a']], desc: 'Soft shorts with a pressed crease.' },
  { id: 'ftmd-raglan', brand: 'ftmd', cat: 'Shirts', style: 'longsleeve', fabric: 'linen', name: 'Raglan Easy Overshirt', price: 349,
    colors: [['Light Grey', '#b9bab6']], desc: 'Easy overshirt with raglan sleeves.' },
  { id: 'ftmd-cord', brand: 'ftmd', cat: 'Shirts', style: 'longsleeve', fabric: 'cord', name: 'Corduroy Heavy Shirt', price: 399,
    colors: [['Washed Violet', '#5d4f6b'], ['Washed Grey', '#77787a']], desc: 'Heavy corduroy shirt with a washed finish.' },

  { id: 'nerd-tee', brand: 'nerd', cat: 'Shirts', style: 'tee', fabric: 'jersey', name: '32C Signature Tee', price: 85, was: 99,
    colors: [['Black', '#1b1b1d']], desc: 'Everyday signature tee, on sale.' },
  { id: 'nerd-cap', brand: 'nerd', cat: 'Hats', style: 'cap', fabric: 'twill', name: '32C Daily Cap', price: 93, was: 109,
    colors: [['Black', '#1b1b1d']], desc: 'Everyday cap, on sale.' },
  { id: 'nerd-shorts', brand: 'nerd', cat: 'Pants', style: 'shorts', fabric: 'twill', name: '32C Energy Shorts', price: 85, was: 99,
    colors: [['Black', '#1f1f21'], ['Brown', '#5a4030']], desc: 'Easy shorts, on sale.' }
];
export const SIZES = { Shirts: ['S', 'M', 'L', 'XL'], Jackets: ['S', 'M', 'L', 'XL'], Pants: ['28', '30', '32', '34'], Hats: ['One size'], fitted: ['7', '7 1/8', '7 1/4', '7 3/8'] };
export const CATEGORIES = ['All', 'Shirts', 'Jackets', 'Pants', 'Hats'];

/* ---------- 5. PAGE ---------- */
/* ---------- 5b. STREET PHOTOS (homepage "Worn in the city" section) ----------
   Real photos so the homepage isn't all 3D. These are free Unsplash photos used as
   placeholders until MAKA has its own shoot. To swap one:
     src: put your photo in public/photos/ and write '/photos/your-file.jpg'
          (or any full https link). Tall photos (portrait) work best.
     pos: which part of the photo to keep when it's cropped ('50% 30%' = middle, near the top).
     credit / creditUrl: who took it. Leave both '' for your own photos.
     cat: which marketplace category the "Shop" button opens.
   The first photo is the big one. */
const U = (id, w = 1200) => `https://images.unsplash.com/${id}?w=${w}&q=80&auto=format&fit=crop`;
export const STREET = {
  eyebrow: 'Worn in the city',
  title: 'Basics, on real people',
  text: 'Plain tees, light jackets, everyday fits. This is the kind of wardrobe MAKA is made to sit in.',
  photos: [
    { src: U('photo-1753487050407-8e92c66d9af4', 1400), pos: '50% 30%', place: 'Sentul, KL', title: 'Light layers for the afternoon rain', cat: 'Jackets', credit: 'Muhammad Faiz Zulkeflee', creditUrl: 'https://unsplash.com/@fzeo' },
    { src: U('photo-1602107525858-2de7d7cf21b3'), pos: '50% 25%', place: 'Everyday', title: 'The white tee', cat: 'Shirts', credit: 'John Arano', creditUrl: 'https://unsplash.com/@johnarano' },
    { src: U('photo-1621446511130-0ed6519bfeb6'), pos: '50% 30%', place: 'Weekend', title: 'Grey crew neck', cat: 'Shirts', credit: 'Corey Watson', creditUrl: 'https://unsplash.com/s/photos/corey-watson-streetwear' },
    { src: U('photo-1601995391856-a0df60b2c3dc'), pos: '50% 30%', place: 'Kuala Lumpur', title: 'All black, no noise', cat: 'Jackets', credit: 'afiq fatah', creditUrl: 'https://unsplash.com/@under_afiq' },
    { src: U('photo-1520823591453-587fd10f9ae4'), pos: '50% 35%', place: 'Out late', title: 'Clean and simple', cat: 'Shirts', credit: 'Nathan Dumlao', creditUrl: 'https://unsplash.com/@nate_dumlao' }
  ]
};

export const PAGE = {
  hero: { title: 'Quiet streetwear, rooted in Malaysia.', subtitle: 'Modern pieces that carry our culture without shouting it.', text: 'Our first batch: two shirts, a jacket and a cap, made in small numbers. Try any of it on next to the clothes you already own.' },
  perks: [['Free delivery', 'Across Malaysia, on every order'], ['Try before you buy', 'A 3D fitting room for every piece'], ['Backing local makers', 'Every label here is independent']],
  collections: [
    { cat: 'Shirts', name: 'The Shirts', color: '#1d3a30', subtitle: 'Two designs, one quiet signature', text: 'Heavyweight cotton with Malaysian details you only notice up close.' },
    { cat: 'Jackets', name: 'The Jacket', color: '#1c2733', subtitle: 'Named for the afternoon rain', text: 'A light coach jacket in two colourways, made to move through the city.' },
    { cat: 'Hats', name: 'The Cap', color: '#4a3c1e', subtitle: 'Finished by hand', text: 'Three colours, with tumpal stitching under the brim.' }
  ],
  story: {
    title: 'Maka, and so we began.',
    paragraphs: [
      'In Malay, "maka" is the word that carries a story forward: and so, therefore, thus.',
      'We grew up between kopitiams, night markets and train platforms. So we made clothes that carry all of it quietly, with no slogans and no flags, only a pattern at the hem and a cut that fits anywhere.',
      'MAKA is also a home for the local brands we admire, so the whole world can find Malaysian fashion in one place.'
    ]
  },
  news: [
    { date: 'Nov 8, 2026', title: 'MAKA first batch opens soon', shot: 'hujan-0' },
    { date: 'Nov 3, 2026', title: 'Meet the local makers on our marketplace', shot: 'tcc-klf-1' },
    { date: 'Oct 28, 2026', title: 'The story behind the tumpal pattern', shot: 'topi-1' }
  ]
};

/* ---------- 6. FITTING ROOM: clothes a shopper already owns ---------- */
export const STYLES = {
  hat: [['cap', 'Cap', 'twill'], ['bucket', 'Bucket hat', 'canvas']],
  top: [['tee', 'Boxy tee', 'jersey'], ['tee-classic', 'Classic tee', 'jersey'], ['hoodie', 'Hoodie', 'fleece'], ['knit', 'Knit hoodie', 'knit'], ['longsleeve', 'Overshirt', 'linen'], ['longsleeve-denim', 'Denim jacket', 'denim'], ['biker', 'Leather jacket', 'leather']],
  bottom: [['straight', 'Straight pants', 'twill'], ['wide', 'Wide pants', 'canvas'], ['straight-denim', 'Jeans', 'denim'], ['shorts', 'Shorts', 'twill']],
  shoes: [['sneaker', 'Sneakers', 'leather'], ['boot', 'Boots', 'suede']]
};
export const OWN_COLORS = [['Black', '#1b1b1d'], ['Charcoal', '#44464b'], ['Grey', '#8a8d91'], ['White', '#ecebe6'], ['Bone', '#d9d3c4'], ['Navy', '#1f2a44'], ['Denim', '#3d5a80'], ['Olive', '#5f6442'], ['Khaki', '#a39571'], ['Brown', '#5a3e2b'], ['Red', '#a8301f']];
