# Template human

`public/templates/human.glb` and `human.json` are the realistic model used in the fitting room and admin preview.
They're built from the **MakeHuman** base mesh and shape targets, which are **CC0** (free for any use, including
commercial). No outside photos or paid assets are used.

To rebuild (e.g. to change the body shape or pose):

```bash
git clone --depth 1 https://github.com/makehumancommunity/makehuman
pip install numpy scipy trimesh embreex
MH_DATA=makehuman/makehuman/data python3 tools/human/build.py public/templates
```

Body shape is set in `body.py` → `build()` (gender, age, muscle, weight, height, ethnic mix) and the pose in
`relaxed()`. `human.json` holds cross-section outlines of the torso, arms and legs; `public/cut.js` cuts every
top and bottom from them, so clothes always fit this body.
