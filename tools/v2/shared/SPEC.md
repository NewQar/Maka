# MAKA real-3D: team spec (read fully before starting)

**Goal.** Awi (founder, artist, very picky eye) wants the clothes in the MAKA site's 3D fitting room to look like the *real garment is inside the screen*, not a Blender model. His complaints about today's version: looks sticky (cloth glued to the body), not ironed (random crumple), doesn't fit, looks bugged, has holes, collars not done properly. "Before" picture: `/home/claude/work/review/before-tall.jpg`. Realism comes from: clean pressed panels with a FEW large believable folds; crisp straight hems, collars and cuffs with real thickness and topstitching; cloth hanging off shoulders/hips with air between it and the body; fabric texture at true scale; believable wash/wear.

## Machine: 2 CPU cores, 7 GB RAM, no GPU, SIX workers sharing it
- Run every Blender sim, Cycles render, bake or Chrome 3D screenshot as `/home/claude/work/shared/heavy <cmd>` (max 2 at once, it queues). Never run them bare. Bash timeout up to 600000 ms; long sims: nohup in background through `heavy` and poll with sleep.
- Keep sim cloth <= ~25k verts. Small previews first (`--px 450 --s 16 --views 0,35`), full ones only to judge a finished piece. Write numeric loops with numpy or C, not Python loops.
- bpy 5.3.1 (`import bpy`), trimesh, scipy, cv2, cairocffi, node 22, playwright (`executable_path='/usr/bin/google-chrome'`, args `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist`) are installed. pip/npm/GitHub reachable, most other websites are not.
- Do NOT spawn further agents. Do NOT git commit/push. Edit only the files you own. Stop only processes you started, by pid.

## Where things are
- Repo: `/home/claude/maka` (branch served live at http://localhost:3100, already running; static files are read from disk). Old pipeline: `tools/drape/drape2.py`, `tools/rig/gutil.py`, scripts already restored in /tmp/rig and /tmp/drape. Reuse what helps, but its output quality is what was rejected: don't trust it.
- Awi's original garment files, unpacked: `/home/claude/work/src/` (pants, knit, over = CLO oversized tee, biker, denim, overtex, shoe) and `/mnt/user-data/uploads/MAKA 3D Assets/` (Hi_T-shirt.obj, Hoodie2/Hi_Hoodie.obj). These are clean, well made CLO files: **preserve their collars, hems, stitching and thickness.** The loader in `tools/flat/load.py` shows how each file is read (units, UVs, materials).
- `/home/claude/work/shared/`: `rig-tall.npz`, `rig-petite.npz` (V,F body; J,W skin; H joint positions; names, parents; y up, metres, faces +z), `makaglb.py` (load_rig / write / read), `cyc.py` (Cycles truth render, see its docstring).
- Your scratch folder: `/home/claude/work/<your name>/`.

## Asset contract (v2)
`/home/claude/maka/public/models/v2/<asset>-<tall|petite>.glb` + same-name `.json` + maps (`.webp`).
- Written with `makaglb.write`. Mesh parts by role: `cloth` (tinted with the product colour), `rib` (collar/cuffs, tinted), `trim` (buttons, rivets, eyelets, labels: own colour), `lining` etc. Rest pose = mannequin's pose, skinned to the 19 bones (weights from nearest body points, smoothed; a loose hem must not follow one leg's skin tightly).
- `TEXCOORD_0` = metres on the cloth, V along the grain (so weave tiles at true size). `TEXCOORD_1` = unique 0..1 atlas, glTF convention (v down), no overlaps, for baked maps.
- `_AO` vertex attribute 0..1 (baked soft occlusion incl. body), always.
- JSON: `{"parts":{"cloth":{"fabric":"jersey|rib|twill|denim|fleece|knit|nylon|leather|felt|canvas|rubber|metal|plastic","tint":true,"color":"#hex if not tint","rough":0.9,"sheen":0.3,"maps":{"color":..,"detail":..,"nrm":..,"rough":..,"alpha":..}}}, "covers":{"body":[["torso"...]]}, "notes":".."}`. All maps use UV1. `detail` = greyscale multiply (stitch lines, seam shading, puckering; 1 = untouched). `nrm` = tangent-space normal (OpenGL, +Y up) with seams/stitches/fine folds baked from the hi-res file. `color` = full-colour atlas (only for non-tinted pieces such as embroidered jeans).
- Budget per garment/figure: 25-60k triangles, .glb <= 2.5 MB, maps <= 1.5 MB total (webp; 2048 max, 4096 allowed only for the embroidered jeans colour map).
- Thickness: visible edges (neck, sleeve, hem, cuffs, waistband) must show a folded edge, never a paper-thin or ragged line. Keep the original's inner layer near edges, or solidify.
- No body poking through, no holes, no floating bits, both figures. Check numerically (signed distance to body >= 2 mm wherever cloth covers; boundary-loop count) AND by eye.

## Fit
Tall = man 1.90 m; Petite = woman 1.75 m. A garment draped as real cloth: tops hang from shoulders and stand off chest/back; pants sit at the waist, hang straight from seat and thigh, never shrink-wrapped to calf or crotch. Legs must reach the shoe with a clean single break, not a bunched, torn cuff. Method that has the best chance: keep the original's own shape (already simulated and pressed in CLO), regrade/warp it smoothly to the figure (large-scale, low-frequency deformation: RBF/lattice/bone pose), then a SHORT gentle cloth settle with high bending stiffness and self-collision on a light proxy, transferring only the smooth displacement back to the hi-res mesh so hems and collars stay crisp. Free sims from a crumpled start are what made it look un-ironed.

## Proof
Before finishing, render with `cyc.py` (front, 3/4, side, back, plus close-ups of collar/hem/cuff with --focus), LOOK at the images with Read, be as harsh as Awi, and iterate. Compare with photos of real garments in your mind: would a shopper believe it? Save final proofs to your scratch folder as `proof-*.jpg`, scripts in `/home/claude/maka/tools/v2/<your name>/`, and finish with a short report: files made, what is genuinely good, what is still weak (be honest), what others need to know.

## Realtime preview (what shoppers will really see) — by `stage`
The new site look (studio light, fabrics, v2 loader) runs at `http://localhost:3100/fit?...`. Take a picture of your garment in it with:
```
/home/claude/work/shared/heavy python3 /home/claude/work/shared/shot.py out.png "fig=tall&top=tee-clo:#e8e4dc&bottom=jeans&hat=cap:#2c5a4a&shoes=sneaker" --views 0,35,90,180 [--px 700] [--s 24]
/home/claude/work/shared/heavy python3 /home/claude/work/shared/shot.py close.png "fig=petite&top=hoodie-knit" --focus 0,1.40,0.1,0.35 --views 20
```
- Slot value = `<asset name>[:#hex][:fabric]`; asset name = your file name without `-tall|-petite`. Leave a slot out to leave it empty. `hijab=#cdb9a0`, `skin=#c48b66`, `body=0`, `live=1` (quick picture while turning) also work.
- It prints `used` (`v2:` = your file was found, `old:`/`drawn` = fell back) and any loader or shader errors. ~10 s per view.
- Fabric names: jersey rib twill denim canvas linen nylon fleece felt corduroy knit leather rubber plastic metal. `"weave":false` = no tiled fabric on that part, `"bump"`/`"nrmScale"` (default 1) scale depth, `"lift"` and `"covers":{"bodyBelowY":y}` on shoes are honoured.
- The weave tile is laid on `TEXCOORD_0` in metres and fades out by itself when it is too small to see. Body skin under a garment, and pants under a top, are removed automatically (measured from the meshes); you don't need `covers`.
- `public/models/v2/index.json` lists what exists; `shot.py` refreshes it (or run `node tools/v2/stage/manifest.mjs`).
- `color` maps are used as they are for `tint:false` parts; for a part that is `tint:true` with a `color` map only its red areas take the product colour (biker).
