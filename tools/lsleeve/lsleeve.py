# make a long-sleeve tee from a draped tee: stretch each sleeve down the arm to the wrist, taper it,
# bend it at the elbow, move the cuff band to the end, and re-weight the forearm part to the forearm bone
import numpy as np, sys, json
from glbtool import load, acc
from glbwrite import save
from collections import defaultdict
src, dst = sys.argv[1], sys.argv[2]
CUFF_R = float(sys.argv[3]); FIG = sys.argv[4]
js, b = load(src); b = bytearray(b)
pr = js['meshes'][0]['primitives'][0]; at = pr['attributes']
V = acc(js, b, at['POSITION']).copy(); N = acc(js, b, at['NORMAL']).copy(); UV = acc(js, b, at['TEXCOORD_0']).copy()
JO = acc(js, b, at['JOINTS_0']).astype(int).copy(); WE = acc(js, b, at['WEIGHTS_0']).astype(float).copy()
F = acc(js, b, pr['indices']).reshape(-1, 3).astype(int)
sk = js['skins'][0]; jn = [js['nodes'][j]['name'] for j in sk['joints']]
ibm = acc(js, b, sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
J = {jn[k]: np.linalg.inv(ibm[k])[:3, 3] for k in range(len(jn))}
# connected pieces (panels)
par = np.arange(len(V))
def find(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for t in F:
    a, c, d = find(t[0]), find(t[1]), find(t[2]); par[c] = a; par[find(d)] = a
roots = np.array([find(i) for i in range(len(V))])
def rot_between(a, c):
    a = a / np.linalg.norm(a); c = c / np.linalg.norm(c); v = np.cross(a, c); s = np.linalg.norm(v); co = a @ c
    if s < 1e-9: return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]) / s; ang = np.arctan2(s, co)
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K
smooth = lambda e0, e1, x: np.clip((x - e0) / (e1 - e0), 0, 1) ** 2 * (3 - 2 * np.clip((x - e0) / (e1 - e0), 0, 1))
report = {}; MOVED = []; CUFF = []
for side, sg in (('R', 1), ('L', -1)):
    S, E, W = J['upper' + side], J['fore' + side], J['hand' + side]
    u = (E - S) / np.linalg.norm(E - S); u2 = (W - E) / np.linalg.norm(W - E); Lu = np.linalg.norm(E - S); Lf = np.linalg.norm(W - E)
    # the sleeve panel: pieces whose middle sits out along this arm
    cand = [r for r in set(roots) if sg * V[roots == r][:, 0].mean() > 0.15]
    idx = np.where(np.isin(roots, cand))[0]
    d = V[idx] - S; t = d @ u; rad = d - np.outer(t, u)
    # the hem is slanted round the arm; straighten it, so stretching doesn't turn a small slant into a long one
    t0 = max(0.03, np.percentile(t, 40))
    e1 = np.cross(u, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(u, e1)
    th = np.arctan2(rad @ e2, rad @ e1); nb_ = 36; ab = ((th + np.pi) / (2 * np.pi) * nb_).astype(int) % nb_
    ht = np.array([t[ab == k].max() if (ab == k).any() else np.nan for k in range(nb_)])
    ht = np.where(np.isnan(ht), np.nanmean(ht), ht)
    for _ in range(3): ht = (np.roll(ht, 1) + 2 * ht + np.roll(ht, -1)) / 4
    fa = (th + np.pi) / (2 * np.pi) * nb_ - 0.5; i0 = np.floor(fa).astype(int) % nb_; fr = fa - np.floor(fa)
    hloc = ht[i0] * (1 - fr) + ht[(i0 + 1) % nb_] * fr; Tm = ht.mean()
    t = np.where(t > t0, t0 + (t - t0) * (Tm - t0) / np.maximum(hloc - t0, 1e-3), t)
    t_hem = np.percentile(t, 99.5); hem = idx[t > t_hem - 0.012]
    hemR = np.linalg.norm(rad[t > t_hem - 0.012], axis=1).mean()
    band = 0.03
    L = Lu + Lf - 0.015                                    # cuff ends just above the wrist
    # path: straight down the upper arm, a smooth turn round the elbow, straight down the forearm
    dd = 0.06; P0, P1, P2 = E - dd * u, E, E + dd * u2
    pts = [S + s * u for s in np.linspace(0, Lu - dd, 200)]
    pts += [(1 - q) ** 2 * P0 + 2 * (1 - q) * q * P1 + q ** 2 * P2 for q in np.linspace(0, 1, 60)[1:]]
    pts += [P2 + s * u2 for s in np.linspace(0, Lf + 0.1, 200)[1:]]
    pts = np.array(pts); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); arc = np.r_[0, np.cumsum(seg)]
    tan = np.gradient(pts, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    def at_len(s):
        i = np.clip(np.searchsorted(arc, s), 1, len(arc) - 1); f = (s - arc[i - 1]) / (arc[i] - arc[i - 1])
        return pts[i - 1] * (1 - f) + pts[i] * f, tan[i]
    # new length along the arm
    t1 = t_hem - band
    tn = np.where(t <= t0, t, np.where(t <= t1, t0 + (t - t0) * (L - band - t0) / (t1 - t0), t + (L - t_hem)))
    # split each point's offset from the bone into the sleeve's own middle line c(t) plus its offset q round that line
    bins = np.linspace(t.min(), t.max() + 1e-6, 40); bi = np.clip(np.digitize(t, bins) - 1, 0, len(bins) - 2)
    cm = np.array([rad[bi == k].mean(0) if (bi == k).any() else np.zeros(3) for k in range(len(bins) - 1)])
    for _ in range(3): cm = np.r_[cm[:1], (cm[:-2] + 2 * cm[1:-1] + cm[2:]) / 4, cm[-1:]]
    cen = cm[bi]; q = rad - cen
    ring = (t > t_hem - band - 0.04) & (t < t_hem - band); qR = np.linalg.norm(q[ring], axis=1).mean()
    ramp = smooth(t0, L - band, tn)
    rad = cen * (1 - ramp)[:, None] + q * (1 - (1 - CUFF_R / qR) * ramp)[:, None]; scale = np.ones(len(t))
    # uv: keep the cloth texture the same size by moving uv the same way along the sleeve
    A = np.c_[np.ones(len(t)), t]; g = np.linalg.lstsq(A, UV[idx], rcond=None)[0][1]
    for k, vi in enumerate(idx):
        if tn[k] <= t0: continue
        C, T = at_len(tn[k]); R = rot_between(u, T); MOVED.append(vi)
        if tn[k] > L - 0.07: CUFF.append(vi)
        V[vi] = C + R @ (rad[k] * scale[k]); N[vi] = R @ N[vi]; UV[vi] = UV[vi] + g * (tn[k] - t[k])
        # weights: hand over from the original (shoulder/upper arm) to upper arm, then to forearm past the elbow
        wf = smooth(Lu - 0.06, Lu + 0.06, tn[k]); mix = smooth(t0, t0 + 0.06, tn[k])
        w = defaultdict(float)
        for j, ww in zip(JO[vi], WE[vi]): w[j] += ww * (1 - mix)
        w[jn.index('upper' + side)] += mix * (1 - wf); w[jn.index('fore' + side)] += mix * wf
        top = sorted(w.items(), key=lambda kv: -kv[1])[:4]; s_ = sum(x for _, x in top)
        JO[vi] = [j for j, _ in top] + [0] * (4 - len(top)); WE[vi] = [x / s_ for _, x in top] + [0] * (4 - len(top))
    report[side] = dict(qR=round(qR, 3), verts=len(idx), t_hem=round(t_hem, 3), L=round(L, 3), hemR=round(hemR, 3), t0=round(t0, 3))
# keep the cloth off the arm: push any sleeve point closer than CLEAR to the figure's skin out along the skin, then smooth
from glbtool import meshes
fm = meshes(FIG)[1][0]; FV, FF = fm['V'], fm['F']
fn = np.zeros_like(FV); tn_ = np.cross(FV[FF[:, 1]] - FV[FF[:, 0]], FV[FF[:, 2]] - FV[FF[:, 0]])
for k in range(3): np.add.at(fn, FF[:, k], tn_)
fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
moved = np.array(sorted(set(MOVED)))
lo, hi = V[moved].min(0) - 0.06, V[moved].max(0) + 0.06; near = np.where(((FV > lo) & (FV < hi)).all(1))[0]
nb = defaultdict(set)
for t in F:
    for a in t:
        for c in t:
            if a != c: nb[a].add(c)
CLEAR = 0.009
def push():
    out = np.zeros((len(moved), 3))
    for s0 in range(0, len(moved), 500):
        P = V[moved[s0:s0 + 500]]; D = ((P[:, None, :] - FV[near][None]) ** 2).sum(2); k = near[D.argmin(1)]
        d = ((P - FV[k]) * fn[k]).sum(1); out[s0:s0 + 500] = np.maximum(CLEAR - d, 0)[:, None] * fn[k]
    return out
off = push(); print('points too close to the arm:', int((np.linalg.norm(off, axis=1) > 0).sum()), 'max push mm', round(np.linalg.norm(off, axis=1).max() * 1000, 1))
# give points that sit together (both layers of a hem, both sides of a seam) the same push: take the biggest push
# within 1.5 cm, then soften it with a Gaussian so the sleeve moves out smoothly. A few rounds, as pushes change the nearest skin.
def spread(off):
    P = V[moved]; mag = np.linalg.norm(off, axis=1); new = np.zeros_like(off); sm = np.zeros_like(off)
    for s0 in range(0, len(moved), 400):
        D = ((P[s0:s0 + 400, None, :] - P[None]) ** 2).sum(2)
        new[s0:s0 + 400] = off[np.where(D < 0.015 ** 2, mag[None], -1).argmax(1)]
    for s0 in range(0, len(moved), 400):
        D = ((P[s0:s0 + 400, None, :] - P[None]) ** 2).sum(2); Wg = np.exp(-D / (2 * 0.01 ** 2)); Wg[D > 0.03 ** 2] = 0
        sm[s0:s0 + 400] = (Wg @ new) / Wg.sum(1, keepdims=True)
    k = np.linalg.norm(new, axis=1) / np.maximum(np.linalg.norm(sm, axis=1), 1e-9)   # never less than the biggest push nearby
    return sm * np.maximum(k, 1)[:, None] ** 0 * np.where(np.linalg.norm(sm, axis=1) < np.linalg.norm(new, axis=1), k, 1)[:, None]
import os
for rnd in range(0 if os.environ.get("NOPUSH") else 4):
    off = push() if rnd else off
    if not (np.linalg.norm(off, axis=1) > 1e-4).any(): break
    V[moved] += spread(off)
print('after: still too close', int((np.linalg.norm(push(), axis=1) > 1e-4).sum()))
print(report)
def put(name, arr, dtype):
    a = js['accessors'][at[name]]; bv = js['bufferViews'][a['bufferView']]
    st = bv.get('byteOffset', 0) + a.get('byteOffset', 0); stride = bv.get('byteStride', 0)
    raw = np.ascontiguousarray(arr.astype(dtype)); n = raw.shape[1] * raw.dtype.itemsize
    assert not stride or stride == n, (name, stride, n)
    b[st:st + raw.nbytes] = raw.tobytes()
    if 'min' in a: a['min'] = raw.min(0).tolist(); a['max'] = raw.max(0).tolist()
from glbtool import CT
put('POSITION', V, np.float32); put('NORMAL', N / np.linalg.norm(N, axis=1, keepdims=True), np.float32); put('TEXCOORD_0', UV, np.float32)
put('JOINTS_0', JO, CT[js['accessors'][at['JOINTS_0']]['componentType']])
wct = js['accessors'][at['WEIGHTS_0']]['componentType']
if wct == 5126: put('WEIGHTS_0', WE, np.float32)
else:
    mx = np.iinfo(CT[wct]).max; q = np.round(WE * mx).astype(int); q[:, 0] += mx - q.sum(1); put('WEIGHTS_0', q, CT[wct])
save(dst, js, b)
