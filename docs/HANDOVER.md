# MAKA: handover for the next Claude

Written 22 Dec 2026 at the end of a long chat with Awi. It holds everything you need to carry on, so you don't have to read that chat.
Read this file first. Then read `README.md` (how to run, deploy and use the admin), and only after that the code.

---

## 1. Who you're working with

- **Awi** (Yusuf Al-Qardhawi), based in Malaysia (UTC+8). He's the founder and designer of MAKA, and Lead Designer at Chetak Studio. He sees himself as an artist at heart.
- **How he talks:** casual, short, direct, often from his phone. Answer in **plain English, no jargon**, and keep replies short. Lead with the result and use a short list when it helps.
- **How he judges work:** by looking at it. Always render a screenshot of your change and send it. Don't describe what you *think* it looks like. He's picky about realism: fabric that looks plastic, holes, body poking through cloth, odd folds ("looks like gills") all get rejected.
- **He wants things done, not offered.** When the next step is clear, do it, push it live and show the result. Ask only when a wrong guess would waste a lot of work.

### Standing rules
- Never type or handle his passwords, API keys or tokens. He enters them himself, for example in Vercel's environment variables.
- Don't copy other brands' photos or artwork. Don't use `maka1.png` (a celebrity photo).
- Hosting is on **Vercel Hobby**, which is non-commercial. Mention this before real sales start; they'll need the Pro plan or another host.
- The real labels listed in the shop (The Cap City, SVG Worldwide, etc.) need their permission before a public launch.
- He doesn't have Blender and won't install it. Blender runs on *your* side (see §5).
- Git commits end with the attribution lines your environment gives you.

---

## 2. What MAKA is

A Malaysian streetwear brand plus a marketplace for local labels. It represents Southeast Asia, starting in Malaysia, and shows Malay, Chinese and Indian identity without shouting it.
- **Partners:** **Chetak Studio** (print and manufacturing: Haziq and Syafiqah co-founders, Elly sales, Tom/Pijol/Din designers, Qardhawi lead designer) and **Riwayat** (media partner: Naim Rudy and Ammar Riwayat co-founders, Irman lawyer, Qardhawi; TikTok @riwayatkitaaa).
- **Plans he has mentioned:** a first batch of about 200 pieces, an investor round, a live site with payments and shipping by March 2027, and profit in 2027.

---

## 3. The website

| | |
|---|---|
| Live | https://maka-delta.vercel.app |
| Repo | GitHub **NewQar/Maka**, branch `main`. Every push to `main` deploys to Vercel automatically. |
| Vercel | team `team_zA6Pg4FCf2OVJkcFH89ch8t4`, project `maka`. You can check deploys with the Vercel connector. |
| Stack | Node + Express (`server.js`), libSQL/Turso database (`db.js`), and plain HTML/JS with three.js r160 served from `public/three/` (no build step). |
| AI photo try-on | `tryon.js` tries Gemini (free) first, then OpenRouter image models, then FASHN. Limits: 1 for guests, 3 per 5 hours with an account. The RM2/day pass has only a *preview* checkout. Env vars are listed at the top of `tryon.js`. Test with `TRYON_MOCK=1`. |

### Pages and features
- `/` is the shop (`index.html`, `app.js`, `data.js`). It has the hero "Shop the look", category tiles, the first batch, the **fitting room**, the bag, the brand story with animation, the Riwayat and Chetak team sections and the Riwayat TikTok posts. The marketplace scrolls sideways on mobile.
- **Fitting room** (`app.js` → `wardrobe3d.js`): pick a hat, top, bottoms and shoes from "Mine" (clothes you own) or "Shop". There are 2D and 3D views, a "Real photo (AI)" view, figures Man / Woman / Woman with hijab, and skin tones.
- `/kota` is the Kota Map (`kota.js`, `kota-geo.js`). `/budaya` is the 3D Malaysian culture page (`budaya*.js`). The intro and story animations are in `intro.*`, `fx.*` and `ourstory.js`.
- `/admin` is the admin (`admin.html`, `admin.js`): pieces, labels, graphics (front/back/side artwork placed in cm), AI model photos and people.
- `/motion` is the **3D lab page** (`motion.html`). It tests garments on the moving mannequin with cloth-sway physics, Still/Idle, the Tall/Petite switch and the knit hoodie's "Pattern pieces" sheet. Add `?clean=1` to hide the UI for screenshots.
- `/lab` is older test work (`lab.html`, `tools/fit3d`).

---

## 4a. Direction since 22 Dec 2026: flat mix and match first, 3D parked

Awi decided 3D modelling was taking too long to get right ("doesn't fit", texture, colour, dents). He asked for a flat mix-and-match closet instead, **without spinning gears**, with the 3D model kept "as a view people can still see but not the default view".
- **Default fitting room view:** `public/mix.js`. Hat, top, bottoms and shoes laid out as cut-outs. Arrows or swipe change one row, the lock keeps a piece, Shuffle changes the rest (it prefers outfits with about one strong colour), Save keeps up to 12 outfits in the browser, and one button adds the shop pieces to the bag. It shares `state` with the slot panels, the AI view and the 3D view.
- **The pictures:** `public/flat/*.webp`, coloured in the browser by `public/flat.js` (`flatKey` picks the picture for a style). Each file is a 2x2 sheet: light, shine, colour mask, outline. `flat.json` holds sizes in metres. One picture serves every colour. MAKA prints, patterns and uploaded **front** artwork are painted on there too.
- **They're used everywhere:** product cards, hero, story and the AI try-on's piece pictures. The 3D engine only starts when someone opens "3D model".
- **To make or change a piece:** `tools/flat` (paths point at `/tmp/cut/s`; needs Awi's source files). `load.py` reads the files, `make.py` builds the variants, `render.py` makes the studio picture with Blender Cycles from `conf.json`, `pack.py` writes the webp. Straight, wide, relaxed, cargo and shorts all come from his one pants file. Caps and the bucket hat are built in `make.py`.
- The sneaker is Khronos' "Materials Variants Shoe" (Shopify, CC BY 4.0, credited in the footer, its logos removed). "Boots" was taken out of "Mine" because there's no good picture for it.

## 4. The 3D fitting room (parked, second view)

**The model** is a rigged mannequin with 19 bones (hips, spine, chest, neck, head, and clav/upper/fore/hand/thigh/shin/foot for R and L). There are two figures:
- **Tall** (1.90 m): `public/models/mannequin-rigged.glb`. Used for **Man**.
- **Petite** (1.75 m): `mannequin-petite.glb`. A real female figure since 22 Dec 2026: the same faceless mannequin fitted onto female proportions (`tools/rig/female.py`, using MakeHuman's CC0 body shape only). Awi rejected the old one, which was the male body scaled down. Used for **Woman** and for **Woman + hijab**, where the hijab is the old engine's hijab moved onto her head.

**The garments** are real CLO / Style3D garment files that were **draped with Blender's cloth simulation**, one version for each figure:

| Shop style | File (Tall: `-made`, Petite: `-petite`) | Notes |
|---|---|---|
| tee (boxy, default) | `tee-clo-*` | CLO oversized tee on Tall. On Petite it is a boxier cut of the Classic CLO tee, because the oversized file drapes ragged. |
| tee, classic / slim / regular fit | `tee-classic-*` | |
| hoodie | `hoodie-clo-down-*` on Tall; **knit hoodie** on Petite | Petite has no CLO hoodie; she wears the knit hoodie instead. |
| knit hoodie | `hoodie-knit-*` | Awi's favourite. On Petite it's at its **original size**: the file was made for a smaller, feminine person. On Tall it's 17% bigger. Its texture is its own 2048px pattern atlas with brown aglets (`knit-detail.jpg`, `knit-normal.jpg`), and its pattern sheet is `pattern-knit-hoodie.png`. |
| straight / wide / relaxed / denim pants | `pants-*` | |
| shorts | `shorts-*` | The pants cut above the knee (`tools/drape/shorts.py`). |
| hats, shoes | (old drawn engine) | Fitted to the mannequin's head and feet in `wardrobe3d.js` (`onHead`, `onFeet`). |
| overshirt, denim jacket, coach jacket (Hujan) | `jacket-*` | Awi's own file (`Jeans+Denim+Jacket+OBJ.rar`), all 214 pieces. Fabric and lining colour come from the product. It has no textures of its own. |
| leather jacket | `biker-*` | Awi's own file (`2048.zip`), with its leather textures (`leather-*.jpg`, material in `public/leather.js`). The red parts take the chosen colour; white panels and zips stay. |

**Arm pose:** a garment draped with the arms in a set pose brings that pose with it (`BASEPOSE` in `wardrobe3d.js` and `motion.html`). The knit hoodie has one: arms slightly forward with straight elbows.

**Still pictures:** the hero, collection and story pictures, the product cards and the AI try-on piece pictures are rendered on a *private copy* of the mannequin (`new Wardrobe3D(group, {clone:true})` in `app.js`: `makeShot`, `draped`, `garmentShot`, run one at a time through `withShot`). Pieces that aren't draped (hats, shoes) still use the drawn engine (`engine.js`).

**Uploaded artwork:** front, back and side graphics are projected onto the draped tee with `DecalGeometry`. Sleeve prints aren't supported yet. Patterned colours (for example batik plaid) are projected flat from the front (`withPattern`).

Gotchas already fixed (don't bring them back):
- Garments must **not receive shadows**. Two-sided cloth shadowing itself shows up as blotches.
- If a `.glb` has no normals, compute them, or it renders black.
- Bind garments to the figure's own bones: `new THREE.Skeleton(fig.body.skeleton.bones, garment.skeleton.boneInverses)`.

---

## 5. How garments are made (the drape pipeline)

Everything runs **on your side** in Python. Awi never needs Blender.
- `pip install bpy trimesh scipy pillow --break-system-packages` (bpy is real Blender, v5.x, headless). Also `npm i obj2gltf gltfpack` in a scratch folder.
- **Run the scripts from `/tmp/rig` and `/tmp/drape`, because they use those paths.** Restore them first:
  ```bash
  mkdir -p /tmp/rig /tmp/drape /tmp/m3d
  cp tools/rig/*.py /tmp/rig/ && cp tools/drape/*.py tools/drape/*.sh /tmp/drape/
  cp tools/data/rig.npz tools/data/rig-petite.npz tools/data/hoodie-knit_s.glb /tmp/rig/ && cp tools/data/mannequin.glb /tmp/m3d/
  ```
  `tools/data/rig.npz` (Tall) and `rig-petite.npz` hold the body, faces, skin weights and joints. `gutil.py` loads the rig named by `RIG=` (default Tall). `petite.py` rebuilds Petite from Tall.
- **Source garment files** are on Awi's PC in `C:\Users\yusuf.alqardhawi\Downloads\MAKA 3D Assets` (Hoodie2/Hi_Hoodie.obj, Hi_T-shirt.obj, Pants/GLTF.zip, the knit hoodie zip and its textures, and the Oversizedshirt CLO files). Get them through the desktop bridge (`device_stage_files`) when the chat is linked to his PC. Otherwise ask him to attach them. The knit hoodie's cleaned source is already saved as `tools/data/hoodie-knit_s.glb`.
- **Newer and better: `tools/drape/drape2.py`** (`prep`, `sim`, `post`; run `sim` in the background, 3 to 5 minutes each). It lowers the arms during the simulation so armholes fold naturally, sews seams, and melts the pants' outline into the body so hems don't catch. Do `pants` first. `sources.py` and `oversized-source.py` turn Awi's files into the light meshes it needs. On Tall, save the points of `pants-made.glb` as `/tmp/drape/pants-tall2_final.npy` first. Finished files carry `_AO` (baked soft shadows) and, for the overshirt, `_TRIM` (1 = button). The top of a woman's garment needs a wider grade for her hips. `public/underlayer.js` hides the part of the pants a top covers.
- **Older steps for one garment** (`tools/drape`):
  1. `prep.py <name> <abd|auto> <fwd> <shoulderFwd> <shrink>` loads the garment, sews its seams (`seams.py`), poses the arms into the sleeves (`auto` searches for the best pose), and makes a slim "start" body that sits fully inside the cloth.
     - Env vars: `FIG=petite RIG=/tmp/rig/rig-petite.npz`, `GRADE=x,y,z` (resize), `DY` (move up/down).
     - For carrying a Tall garment over to Petite: `SRC=transfer`, plus `INFL` (start a bit off the body), `HULL=1` (bridge hollows), `STRAIGHT=0` (keep the elbows bent).
  2. `python3 -I sim.py <name> <growFrames> <settleFrames>` runs the Blender cloth sim. The body grows from the slim shape into the mannequin while gravity eases in. `PIN_TOP=0.035` holds a waistband so pants don't slide off. A Tall garment carried over keeps its natural shape as the cloth's rest shape. It takes about 4–6 minutes with ~20k cloth points.
  3. `post.py <name>` smooths out small crumples, pushes the cloth out of the body, fixes shading and skins it to the figure. It writes `public/models/<name>-made.glb` or `-petite.glb`. Use `NSELF=1` for carried-over garments.
  - `drape-petite.sh` is the batch that made the Petite set. `shorts.py` makes the shorts.
- **Checking:** run the site locally with `TRYON_MOCK=1 PORT=3100 node server.js` (start it with `setsid` so it survives), then screenshot with Playwright and Chromium using `--use-gl=swiftshader`. On `/motion?clean=1` you can drive it through `window.__lab` (`setFig`, `setMove`, `tone`, `camera`, `controls`). In the fitting room, click `#v3d` first, then the buttons `[data-fig]`, `[data-owns]`, `[data-ownc]`, `[data-pick][data-ci]`.

---

## 6. What Awi liked and rejected (so you don't repeat mistakes)

- ✅ Real CLO garment files with their natural folds, over clothes generated from the body. He wants **realism**, like Blender.
- ✅ Draping in Blender instead of reshaping the body or the garment by hand. ✅ The knit hoodie on the Petite figure. ✅ Still and Idle motions.
- ❌ The first hoodie, and clothes generated from the mannequin ("gills", "compressed battered shirt", plastic look, texture too small). ❌ The Walk, Wave and Pose animations (removed; maybe later). ❌ A MakeHuman realistic human (rejected earlier).
- He asked about **Sculta** (a Rust 3D tool for AI agents). It has no cloth sim, no skins and no textures, so it doesn't fit clothes. Stick with Blender (bpy).

---

## 7. Known issues and what's next

0. Flat view ideas not built yet: a back view, adding your own clothes from a photo, and tumpal stitching on the Topi Cap (it sits under the brim, so it doesn't show).

1. **The woman (Petite) is done** (22 Dec 2026): new figure, and tees, knit hoodie, pants and shorts draped again with `tools/drape/drape2.py`. The **man's** tees and CLO hoodie were redone the same way the same day; the white rings and ragged armholes are gone.
2. **Jackets and long sleeves are done** (22 Dec 2026) from Awi's two jacket files. `tools/drape/jackets.py source` wraps each jacket in one sheet, `drape2.py prep/sim/post` drapes the sheet, and every piece rides along. The chest is left out under a jacket (`underJacket` in `wardrobe3d.js`) so no skin shows at the zip. The Hujan jacket and all shirts share the denim jacket's shape. An earlier version cut from the hoodie (`tailor.py`, `sources.py` 'shirt') is no longer used on the site. Check the licence of every downloaded 3D file before the shop opens.
3. Hats and shoes are still drawn pieces; real 3D files could replace them later.
4. The fitting room has no cloth-sway physics (only `/motion` does). Optional.
5. Sleeve artwork isn't placed on draped garments yet.
6. Business side: a real payment gateway (Billplz / ToyyibPay / Stripe FPX), shipping and Vercel Pro before selling.
7. Small leftover he never confirmed: the Riwayat Instagram link (his message was cut off).

Old or unused files you can ignore: `mannequin-hoodie-knit.glb`, `tee-oversized-mannequin.glb`, `hoodie2-*`, `hoodie-down/up-made.glb`, `tee-oversized-made.glb`, `tools/fit3d`, `tools/rig/fitbody.py` (the old "reshape the body" approach).
