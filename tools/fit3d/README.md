# Fitting 3D clothes onto the MAKA mannequin

Used to make the files in `public/models/` for the /lab page. Runs offline (Python + Node), not on the site.

1. `pose.py` raises the mannequin's arms into the A-pose the garment was made in (CLO garments are made on an A-pose body).
2. `build.py <name> <tee|down|up>` places the garment, slims it with gltfpack (borders locked so seams don't crack),
   then `fit2.py` fits it: pushes it out of the body, stitches seams, and relaxes it like fabric with a little gravity.
   Finally the hidden parts of the mannequin under the cloth are sunk a few millimetres so nothing pokes through.
3. Each garment gets its own posed mannequin: `<name>.glb` + `<name>-mannequin.glb`.

Needs: `pip install trimesh scipy`, `npm i obj2gltf gltfpack`. Paths at the top of build.py point at the source files.
