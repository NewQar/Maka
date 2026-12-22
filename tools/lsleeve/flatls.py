# flat cut-out picture for the long-sleeve tee, in the same 4-part format as public/flat/*.webp
import numpy as np, json, sys
from PIL import Image
from glbtool import load, acc
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
src, out = sys.argv[1], sys.argv[2]; PXM = 1000; SS = 2
js, b = load(src); pr = js['meshes'][0]['primitives'][0]; at = pr['attributes']
V = acc(js, b, at['POSITION']); F = acc(js, b, pr['indices']).reshape(-1, 3).astype(int)
AO = acc(js, b, at['_AO'])[:, 0] if '_AO' in at else np.ones(len(V))
AO = np.clip(AO / np.percentile(AO, 95), 0, 1)
pad = 0.02; x0, x1 = V[:, 0].min() - pad, V[:, 0].max() + pad; y0, y1 = V[:, 1].min() - pad, V[:, 1].max() + pad
W, H = int((x1 - x0) * PXM * SS), int((y1 - y0) * PXM * SS)
X = (V[:, 0] - x0) * PXM * SS; Y = (y1 - V[:, 1]) * PXM * SS; Z = V[:, 2]
T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nn = np.linalg.norm(n, axis=1, keepdims=True)
vn = np.zeros_like(V)
for k in range(3): np.add.at(vn, F[:, k], n)
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
# soften the shading normals so small body shapes under the cloth don't show
from collections import defaultdict
src_i = np.r_[F[:, 0], F[:, 1], F[:, 2], F[:, 1], F[:, 2], F[:, 0]]; dst_i = np.r_[F[:, 1], F[:, 2], F[:, 0], F[:, 0], F[:, 1], F[:, 2]]
deg = np.bincount(src_i, minlength=len(V)).astype(float)
for _ in range(10):
    acc_ = np.zeros_like(vn); np.add.at(acc_, src_i, vn[dst_i]); vn = 0.5 * vn + 0.5 * acc_ / np.maximum(deg, 1)[:, None]
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
Ld = np.array([-0.3, 0.45, 0.85]); Ld /= np.linalg.norm(Ld); Hh = Ld + np.array([0, 0, 1]); Hh /= np.linalg.norm(Hh)
ndl = vn @ Ld; face = np.sign(vn[:, 2] + 1e-6)   # inside of the back panel faces away: light it as cloth seen from inside
lam = 0.42 + 0.58 * np.clip(np.abs(ndl), 0, 1) ** 0.8
light_v = lam * (0.55 + 0.45 * AO) * np.where(face > 0, 1.0, 0.72)
shine_v = np.clip(np.abs(vn @ Hh), 0, 1) ** 10 * 0.035 * (face > 0)
Lb = np.zeros((H, W)); Sb = np.zeros((H, W)); Ab = np.zeros((H, W)); zb = np.full((H, W), -np.inf)
for i in range(len(F)):
    if nn[i, 0] < 1e-14: continue
    x, y, z = X[F[i]], Y[F[i]], Z[F[i]]
    xa, xb = max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), W - 1); ya, yb = max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), H - 1)
    if xb < xa or yb < ya: continue
    gx, gy = np.meshgrid(np.arange(xa, xb + 1) + .5, np.arange(ya, yb + 1) + .5)
    d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
    if abs(d) < 1e-12: continue
    w0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d; w1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d; w2 = 1 - w0 - w1
    m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
    if not m.any(): continue
    zz = w0 * z[0] + w1 * z[1] + w2 * z[2]; sub = zb[ya:yb + 1, xa:xb + 1]; up = m & (zz > sub); sub[up] = zz[up]
    lv, sv = light_v[F[i]], shine_v[F[i]]
    Lb[ya:yb + 1, xa:xb + 1][up] = (w0 * lv[0] + w1 * lv[1] + w2 * lv[2])[up]; Sb[ya:yb + 1, xa:xb + 1][up] = (w0 * sv[0] + w1 * sv[1] + w2 * sv[2])[up]; Ab[ya:yb + 1, xa:xb + 1][up] = 1
def down(a): return a.reshape(H // SS, SS, W // SS, SS).mean((1, 3))
H2, W2 = H // SS * SS, W // SS * SS; Lb, Sb, Ab = Lb[:H2, :W2], Sb[:H2, :W2], Ab[:H2, :W2]; H, W = H2, W2
al = down(Ab); Lw = down(Lb * Ab) / np.maximum(al, 1e-6); Sw = down(Sb * Ab) / np.maximum(al, 1e-6)
# match the brightness of the existing classic tee picture
ref = np.asarray(Image.open(os.path.join(REPO, 'public', 'flat', 'tee-classic.webp')).convert('L'), float); rh, rw = ref.shape[0] // 2, ref.shape[1] // 2
rl, ra = ref[:rh, :rw], ref[rh:, rw:]; target = np.median(rl[ra > 230])
cur = np.median((np.clip(Lw, 0, 1) ** (1 / 2.2) * 255)[al > 0.9]); Lw = Lw * (target / cur) ** 2.2
# carry colour a little past the outline
for _ in range(6):
    mk = al < 0.9
    for arr in (Lw, Sw):
        nb = np.stack([np.roll(arr, s, a) for s in (1, -1) for a in (0, 1)]); arr[mk] = np.where(arr[mk] > 0, arr[mk], nb.max(0)[mk])
ys, xs = np.where(al > 0.02); ya, yb, xa, xb = max(ys.min() - 2, 0), ys.max() + 3, max(xs.min() - 2, 0), xs.max() + 3
sl = np.s_[ya:yb, xa:xb]; Lw, Sw, al = Lw[sl], Sw[sl], al[sl]; h, w = al.shape
e8 = lambda v, g=2.2: (np.clip(v, 0, 1) ** (1 / g) * 255 + .5).astype(np.uint8)
im = np.vstack([np.hstack([e8(Lw), e8(Sw)]), np.hstack([np.full((h, w), 255, np.uint8), e8(al, 1)])])
Image.fromarray(im).convert('RGB').save(out, quality=88, method=6)
left = x0 + xa / PXM; top = y1 - ya / PXM
print(json.dumps(dict(w=w, h=h, pxm=PXM, left=round(left, 4), top=round(top, 4), rawtop=round(float(V[:, 1].max()), 4))))
