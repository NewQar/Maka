# The 3D stage (fitting room look)

| File | What it does |
|---|---|
| `public/studio.js` | Light, floor, tone, and the still-picture blending. Draws one quick frame while turning, then blends 32 (phone) or 56 frames when the model stands still, then stops. |
| `public/fabrics.js` | Every cloth at true size, plus baked maps, prints, skin. Fabric settings are in `FABRIC`. |
| `public/wardrobe3d.js` | Finds the file for a style (`candidates`), loads it, dresses the model in one go. |
| `public/underlayer.js` | What hides under what: skin under clothes, pants under a top, shoes inside a trouser leg. Eases a wide waist under a narrow hem. |
| `public/prints3d.js` | MAKA's own marks (rebung line, malam print, pocket) on 3D clothes. |
| `public/fit.html` | `/fit?...` viewer for screenshots; parameters are listed inside. |

After adding or changing anything in `public/models/v2`, run these in order:
1. `python3 tools/v2/stage/pack.py` halves the .glb files and rewrites `index.json` (the list the site reads; without it a new file is not used).
2. `python3 tools/v2/stage/flatshots.py jeans-tecoma` makes the flat picture of a full-colour piece (needs the site running on port 3100).
3. `python3 tools/v2/stage/covertest.py` dresses every top with every bottom on both figures from 8 sides and fails if skin or pants show through.

Give a product its own 3D file with `asset: 'jeans-tecoma'`. `tiles.py` draws the weave pictures, `hijab.py` + `hijab_post.py` drape the hijab (`hijab` over tees and shirts, `hijab-over` over hoodies).
