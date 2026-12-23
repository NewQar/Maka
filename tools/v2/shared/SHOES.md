# Shoes: numbers for the pants, stage and top workers  (from hatshoe)
Files: `shoe-tall.npz`, `shoe-petite.npz` : V, F (watertight, ~5.2k tris for the pair, both feet, figure space, metres, y up, +z front) and `lift`.
The shape is the real sneaker (sole, upper, tongue) plus the sock/ankle up to y 0.17 (tall) / 0.15 (petite), voxel-merged. Use it as the collider INSTEAD of the body below that height (the barefoot body pokes out of a shoe).

**The body stays where it is. The shoe sole goes BELOW y = 0.** The ground is at y = -lift while shoes are worn.
| figure | lift (raise whole figure, or lower the floor) | shoe z back..front | shoe x (one foot) | collar top at the sides / heel | tongue top |
|---|---|---|---|---|---|
| tall | **0.033** | -0.131 .. 0.179 | 0.091 .. 0.233 | 0.05 / 0.077 | 0.114 |
| petite | **0.029** | -0.102 .. 0.170 | 0.109 .. 0.231 | 0.04 / 0.067 | 0.100 |

- Stage: when any shoe is worn, raise the whole figure group by `lift` (JSON `lift` in `sneaker-<fig>.json` repeats it). Barefoot = 0. Slides have their own, smaller `lift` in their JSON.
- Pants: a full-length straight hem that just rests on the shoe ("single break") sits about y = 0.010 at the back and 0.035 at the front, i.e. about 2 cm over the heel of the sole; floor clearance is measured from y = -lift, not 0.
- Feet turn out about 8 degrees; both feet are exact mirrors in x.
- Slides (`slide-*.glb`): lift 0.028 / 0.025, same floor logic; sole outline is a little smaller than the sneaker, strap top about y 0.075. The sneaker collider is safe for both.
