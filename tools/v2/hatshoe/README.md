Hats and footwear, v2 (run in this order; every script writes straight into public/models/v2):
- decim.py, sneaker_maps.py, sneaker.py, collider.py : the sneaker, from Khronos/Shopify "Materials Variants Shoe" (CC BY 4.0, logos removed) placed by shoeplace.py. collider.py writes work/shared/shoe-*.npz.
- slide.py : moulded slide cut to each figure's own foot.
- caps.py [cap|fitted] : six-panel caps, plus cap-tumpal (same cap, gold tumpal under the brim). bucket.py : bucket hat. hatlib.py holds the head frame and the stitch-map tools.
- hijabfit.py : works out how much each hat must grow to go over the hijab and writes `hijab` {scale,dy,dz} into the petite JSON files (pivot x 0, y 1.642, z 0.0565). Run it again whenever a hat or the hijab changes.
- view.py / shot.sh : Cycles previews that honour lift and bodyBelowY. orient.py : checks that triangle winding agrees with the normals.
- biker_fix.py : post-process for biker-*.glb (new ribbed cuffs, waistband without flare). Reads work/hatshoe/biker-orig, so refresh that copy first if layers rebuilds the biker.
