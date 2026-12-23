> **FINAL v2.1** (2026-12-23 13:01; tecoma front-L and back-L were still v1 under the earlier v2 line, reload them): all three designs, all panels, swatches and boards on disk. Canvas, seam and level conventions unchanged since v1. If you loaded v1 images, reload: same file names.
> If the pipeline shrinks the art to a 2048-4096 atlas, downsample colour with an area filter, and shrink `panel-height.png` then derive the normal again (or renormalise the resized normal map).

# Leg art canvases (art -> pants). v1, conventions are FROZEN; artwork files keep updating in place.

Four panels per design, folder `/home/claude/work/art/<design>/<panel>/` with design = `tecoma` (first), `bungaraya`, `melur`
and panel = `front-R`, `front-L`, `back-R`, `back-L`. R/L = WEARER's right/left. Every image is seen FROM OUTSIDE, face side, upright, never mirrored.

Size: 42 cm wide x 112 cm tall = **1680 x 4480 px (40 px/cm)**, true scale. Pixel (0,0) = top-left. y runs DOWN from waist to hem.

## Where the outseam is
| panel | outseam edge | inseam side | s (cm from outseam) |
|---|---|---|---|
| front-R | image LEFT, x=0 | right | s = x |
| back-R  | image RIGHT, x=42 | left | s = 42 - x |
| front-L | image RIGHT, x=42 | left | s = 42 - x |
| back-L  | image LEFT, x=0 | right | s = x |

The outseam is a STRAIGHT vertical edge in the art. For a cloth point take s = distance from the outseam edge measured across the leg
(along the weft, in cm), y = level below the waist seam (below), then:
`u = s/42` (front-R, back-L) or `u = 1 - s/42` (front-L, back-R); `v_down = y_canvas/112` (glTF v). Do NOT stretch s to fit the panel width:
narrower legs simply use less of the canvas on the inseam side (art keeps running past the inseam, so nothing goes blank).

## Levels (y_canvas in cm, normalised v_down)
| line | y cm | v |
|---|---|---|
| waist seam (bottom edge of waistband) | 2.0 | 0.0179 |
| hip / seat widest | 21 | 0.1875 |
| crotch | 30.0 | 0.2679 |
| knee | 60.0 | 0.5357 |
| hem fold (finished edge) | 106.0 | 0.9464 |
| bleed below hem (turn-up / inside hem) | 106-112 | |

Map y piecewise-linearly between those lines for the figure's real pants. If the overall length differs from 104 cm by a factor k
(petite about 0.9), scale s by the same k (`s_canvas = s_real / k`) so blossoms stay round.

## Nominal leg widths the wash and art were composed for (cm from outseam to inseam)
front: hip 29, crotch 33, knee 28, hem 26 | back: hip 34, crotch 40, knee 32, hem 30.
Front crease line (centre of thigh fade) s = 15. Back centre s = 16.
Normalised inseam u' = s/42: front crotch .786, knee .667, hem .619; back crotch .952, knee .762, hem .714.

## Crossing the outseam
Each leg was painted as ONE 84 x 112 cm sheet with the outseam in the middle, then cut:
right leg = [ back-R | front-R ], left leg = [ front-L | back-L ].
So at the same y, the last pixel column of back-R continues into the first column of front-R, and front-L's last into back-L's first.
Branches and blossoms cross the seam on purpose. **Both sides must use the same y at the outseam**, then they line up by themselves.
If front and back seam lengths differ by a few mm, stretch y, do not shift. Do not put a gap (topstitch, seam allowance) into the UV:
s = 0 is the seam line itself on both sides.

## Keep-clear zones (no embroidery there)
Front: y < 14 (pocket mouth, waistband) and the fly. Back: y < 25 for s 6-30 (yoke + back pocket). So pockets, rivets and belt loops can sit on top.

## Files in each panel folder
Use these three: `panel-color.png` (sRGB, denim + rips + embroidery + soft contact shadow), `panel-normal.png` (tangent, OpenGL +Y up, 8-bit),
`panel-rough.png` (grey 8-bit). Also: `panel-height.png` (16-bit, value/65535*4 - 1 = mm above denim), `embro-color.png` (RGBA), `embro-height.png` (16-bit, value/65535*4 mm),
`embro-normal.png`, `denim-color.png` (no embroidery, no rips), `rips-mask.png` (255 = open area).
Rips are painted: warm shadow shows between the white threads, no alpha hole needed. `melur` has no rips.
Not in the art, please model or bake it yourself: topstitching, hem stitch, pocket, yoke, rivets, buttons. Outseam and hem abrasion and pucker ARE in the denim. Inseam abrasion is NOT (your inseam position varies): add a light edge there if wanted.
Also `/home/claude/work/art/<design>/swatch-color.png|swatch-normal.png`: 20 x 20 cm plain denim in the same wash (800 px, tiles) for waistband, loops, pockets, yoke, fly.
