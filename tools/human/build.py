# Exports the MAKA template human (CC0, from MakeHuman) for the website:
#   human.glb  – body (with body UVs), eyelashes
#   human.json – anchors (head, eyes, feet) and "fit grids": cross-section outlines of the torso, arms and legs
#                that the site uses to build clothes which fit this exact body.
import json, os, sys, numpy as np, trimesh
from scipy.spatial import ConvexHull
from body import build, pose, relaxed, D

OUT = sys.argv[1] if len(sys.argv) > 1 else 'public/templates'
HEIGHT = 1.78

V, VT, F, FT, G = build()
P = relaxed(V)
Vp, J, T = pose(V, P)
sk = json.load(open(os.path.join(D, 'rigs/default.mhskel')))
Wt = json.load(open(os.path.join(D, 'rigs/default_weights.mhw')))['weights']

# metres, feet on the floor, uniform scale to HEIGHT
bodyIdx = sorted({v for f, g in zip(F, G) if g == 'body' for v in f})
Vp = Vp * 0.1
y0 = Vp[bodyIdx, 1].min(); Vp[:, 1] -= y0
k = HEIGHT / Vp[bodyIdx, 1].max(); Vp *= k
Jp = {}
for name, vids in sk['joints'].items():
    Jp[name] = Vp[vids].mean(0)
jh = lambda b: Jp[b + '____head']

# dominant bone per vertex
dom = np.full(len(V), '', dtype=object); best = np.zeros(len(V))
for b, lst in Wt.items():
    for i, w in lst:
        if w > best[i]: best[i] = w; dom[i] = b
isBody = np.zeros(len(V), bool); isBody[bodyIdx] = True

def faces_of(groups):
    tris = []
    for f, ft, g in zip(F, FT, G):
        if g in groups:
            for a, b, c in ([(0, 1, 2), (0, 2, 3)] if len(f) == 4 else [(0, 1, 2)]):
                tris.append(((f[a], ft[a]), (f[b], ft[b]), (f[c], ft[c])))
    return tris

def mesh_with_uv(groups, smooth_normals=True):
    tris = faces_of(groups)
    # welded normals from positions
    vt = np.array([[a[0], b[0], c[0]] for a, b, c in tris])
    wm = trimesh.Trimesh(Vp, vt, process=False)
    N = wm.vertex_normals
    key = {}; pos, uv, nor, idx, src = [], [], [], [], []
    for t in tris:
        for v, u in t:
            if (v, u) not in key:
                key[(v, u)] = len(pos); pos.append(Vp[v]); uv.append(VT[u]); nor.append(N[v]); src.append(v)
            idx.append(key[(v, u)])
    return np.array(pos), np.array(uv), np.array(nor), np.array(idx).reshape(-1, 3), np.array(src)

# ---------- ambient occlusion baked into vertex colours (soft creases, eye sockets, under the chin) ----------
def bake_ao(pos, nor, idx, n=48, dist=0.12):
    m = trimesh.Trimesh(pos, idx, process=False)
    try:
        from trimesh.ray.ray_pyembree import RayMeshIntersector
        ray = RayMeshIntersector(m)
    except Exception:
        ray = m.ray
    rng = np.random.default_rng(3)
    d = rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
    occ = np.zeros(len(pos))
    for j in range(n):
        dirs = np.tile(d[j], (len(pos), 1))
        flip = (dirs * nor).sum(1) < 0; dirs[flip] *= -1
        org = pos + nor * 0.0015
        locs, ri, _ = ray.intersects_location(org, dirs, multiple_hits=False)
        if len(ri):
            dd = np.linalg.norm(locs - org[ri], axis=1)
            hit = ri[dd < dist]
            occ[hit] += 1 - dd[dd < dist] / dist
        print(f'ao {j+1}/{n}', end='\r', file=sys.stderr)
    ao = 1 - occ / n
    return np.clip(ao, 0, 1)

pos, uv, nor, idx, src = mesh_with_uv({'body'})
ao = bake_ao(pos, nor, idx) if '--noao' not in sys.argv else np.ones(len(pos))

def group_verts(g): return sorted({v for f, gg in zip(F, G) if gg == g for v in f})
eL = Vp[group_verts('helper-l-eye')]; eR = Vp[group_verts('helper-r-eye')]
eyes = [{'c': ((e.max(0) + e.min(0)) / 2).round(5).tolist(), 'r': round(float((e.max(0) - e.min(0)).max() / 2), 5)} for e in (eL, eR)]
col = np.stack([ao, ao, ao, np.ones(len(ao))], 1)

def hair_mesh():
    ey = eyes[0]['c'][1]; cz = head['c'][2]
    phi = np.degrees(np.abs(np.arctan2(pos[:, 0], pos[:, 2] - cz)))
    kp = np.array([[0, .066], [35, .063], [58, .052], [72, .034], [84, .014], [96, .016], [110, .01], [132, -.035], [158, -.07], [180, -.082]])
    hline = ey + np.interp(phi, kp[:, 0], kp[:, 1])
    near = (np.abs(pos[:, 0]) < 0.11) & (pos[:, 1] > ey - 0.12) & (np.linalg.norm(pos - np.array(head['c']), axis=1) < 0.16)
    t = np.clip((pos[:, 1] - hline) / 0.022, 0, 1); mask = near * t * t * (3 - 2 * t)
    keep = mask[idx].min(1) > 0.0
    keep &= mask[idx].max(1) > 0.05
    fi = idx[keep]; used = np.unique(fi); remap = -np.ones(len(pos), int); remap[used] = np.arange(len(used))
    hp = pos[used] + nor[used] * (0.0012 + 0.0038 * mask[used, None])
    hc = np.stack([np.ones(len(used)), np.ones(len(used)), np.ones(len(used)), mask[used]], 1)
    return hp, nor[used], remap[fi], uv[used], hc

def brow_mesh():
    # a thin strip following each eyebrow, laid on the skin (cast rays from the front onto the face)
    m = trimesh.Trimesh(pos, idx, process=False)
    try:
        from trimesh.ray.ray_pyembree import RayMeshIntersector; ray = RayMeshIntersector(m)
    except Exception: ray = m.ray
    P, U, I = [], [], []
    for e in eyes:
        c = np.array(e['c']); r = e['r']; sg = np.sign(c[0]); nu, nv = 18, 4
        base = len(P)
        for i in range(nu + 1):
            t = i / nu
            x = c[0] + sg * (-r * 1.05 + t * r * 2.9)
            yc = c[1] + r * (1.25 + 0.45 * np.sin(np.pi * min(1, t * 1.25) * 0.85)) - max(0, t - 0.7) * r * 1.1
            th = r * (0.42 - 0.22 * t)
            for j in range(nv + 1):
                y = yc + (j / nv - 0.5) * th
                o = np.array([[x, y, 0.4]]); dvec = np.array([[0, 0, -1.]])
                loc, ri, tri = ray.intersects_location(o, dvec, multiple_hits=False)
                p = loc[0] if len(loc) else np.array([x, y, c[2]])
                n = m.face_normals[tri[0]] if len(tri) else np.array([0, 0, 1.])
                P.append(p + n * 0.0007); U.append([t, j / nv])
        for i in range(nu):
            for j in range(nv):
                a = base + i * (nv + 1) + j; bb = a + nv + 1
                I += [[a, bb, a + 1], [bb, bb + 1, a + 1]] if sg > 0 else [[a, a + 1, bb], [bb, a + 1, bb + 1]]
    P = np.array(P); I = np.array(I); N = trimesh.Trimesh(P, I, process=False).vertex_normals
    return P, np.array(N), I, np.array(U)


# trimesh can't keep both UVs and colours on one visual; write the GLB ourselves instead.
def write_glb(path):
    import struct
    bufs = []; views = []; accs = []; meshes = []; nodes = []
    def add(arr, comp, typ, target=None, norm=False):
        arr = np.ascontiguousarray(arr); off = sum(len(b) for b in bufs)
        data = arr.tobytes(); pad = (-len(data)) % 4; bufs.append(data + b'\0' * pad)
        v = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
        if target: v['target'] = target
        views.append(v)
        a = {'bufferView': len(views) - 1, 'componentType': comp, 'count': len(arr), 'type': typ}
        if norm: a['normalized'] = True
        if typ == 'VEC3' and comp == 5126: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
        accs.append(a); return len(accs) - 1
    def prim(p, n, i, u=None, c=None):
        at = {'POSITION': add(p.astype(np.float32), 5126, 'VEC3', 34962), 'NORMAL': add(n.astype(np.float32), 5126, 'VEC3', 34962)}
        if u is not None: at['TEXCOORD_0'] = add(u.astype(np.float32), 5126, 'VEC2', 34962)
        if c is not None: at['COLOR_0'] = add((np.clip(c, 0, 1) * 255).astype(np.uint8), 5121, 'VEC4', 34962, True)
        ii = i.astype(np.uint32).ravel()
        return {'attributes': at, 'indices': add(ii, 5125, 'SCALAR', 34963)}
    meshes.append({'name': 'body', 'primitives': [prim(pos, nor, idx, uv, col)]}); nodes.append({'name': 'body', 'mesh': 0})
    hp, hn, hi, hu, hc = hair_mesh()
    meshes.append({'name': 'hair', 'primitives': [prim(hp, hn, hi, hu, hc)]}); nodes.append({'name': 'hair', 'mesh': 1})
    bp, bn, bi, bu = brow_mesh()
    meshes.append({'name': 'brows', 'primitives': [prim(bp, bn, bi, bu)]}); nodes.append({'name': 'brows', 'mesh': 2})
    for side in 'lr':
        for k_ in (1, 2):
            p2, u2, n2, i2, _ = mesh_with_uv({f'helper-{side}-eyelashes-{k_}'})
            if len(i2):
                meshes.append({'name': 'lashes', 'primitives': [prim(p2, n2, i2)]}); nodes.append({'name': 'lashes', 'mesh': len(meshes) - 1})
    blob = b''.join(bufs)
    gl = {'asset': {'version': '2.0', 'generator': 'MAKA (MakeHuman CC0 base)'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}],
          'nodes': nodes, 'meshes': meshes, 'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(gl, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(blob), 0x004E4942)); f.write(blob)

# ---------- fit grids ----------
ANG = 64
def hull_radii(pts2, n=ANG):
    """distance from (0,0) to the convex hull of 2D points, at n evenly spaced angles"""
    if len(pts2) < 5: return None
    try: h = ConvexHull(pts2)
    except Exception: return None
    E = pts2[h.vertices]; E2 = np.roll(E, -1, 0)
    out = np.zeros(n)
    for j in range(n):
        a = 2 * np.pi * j / n; d = np.array([np.cos(a), np.sin(a)])
        best = 0
        for p, q in zip(E, E2):
            e = q - p; M = np.array([d, -e]).T
            if abs(np.linalg.det(M)) < 1e-12: continue
            s, t = np.linalg.solve(M, p)
            if s > 0 and -1e-9 <= t <= 1 + 1e-9: best = max(best, s)
        out[j] = best
    return out

def fill_rows(R):
    R = np.array([r if r is not None else np.full(ANG, np.nan) for r in R])
    for j in range(ANG):
        col_ = R[:, j]; ok = ~np.isnan(col_)
        if ok.any(): R[:, j] = np.interp(np.arange(len(col_)), np.where(ok)[0], col_[ok])
    return R

def frames(path, n):
    """points + frames (S sideways, B forward) along a polyline, like the engine's tubes"""
    path = np.array(path); seg = np.linalg.norm(np.diff(path, axis=0), axis=1); L = np.concatenate([[0], np.cumsum(seg)])
    out = []
    for i in range(n + 1):
        s = L[-1] * i / n; k_ = min(np.searchsorted(L, s, 'right') - 1, len(seg) - 1); u = (s - L[k_]) / seg[k_]
        c = path[k_] + (path[k_ + 1] - path[k_]) * u
        Tn = path[k_ + 1] - path[k_]
        # blend tangents near joints for smooth frames
        if u < 0.25 and k_ > 0: Tn = Tn / seg[k_] * (0.5 + 2 * u) + (path[k_] - path[k_ - 1]) / seg[k_ - 1] * (0.5 - 2 * u)
        if u > 0.75 and k_ < len(seg) - 1: Tn = Tn / seg[k_] * (0.5 + 2 * (1 - u)) + (path[k_ + 2] - path[k_ + 1]) / seg[k_ + 1] * (0.5 - 2 * (1 - u))
        Tn = Tn / np.linalg.norm(Tn)
        S = np.cross(Tn, [0, 0, 1.]); S = S / np.linalg.norm(S)
        if S[0] < 0: S = -S
        B = np.cross(S, Tn); B = B / np.linalg.norm(B)
        if B[2] < 0: B = -B
        out.append((c, Tn, S, B, s))
    return out

def tube_grid(path, sel, n, slab):
    P = Vp[sel]; rows = []; meta = []
    for c, Tn, S, B, s in frames(path, n):
        d = (P - c) @ Tn; m = np.abs(d) < slab
        q = P[m] - c; pts = np.stack([q @ S, q @ B], 1)
        if len(pts):  # drop stray points far from the limb (armpit / groin)
            rr = np.linalg.norm(pts, axis=1); pts = pts[rr < np.median(rr) * 1.6]
        rows.append(hull_radii(pts)); meta.append((c, S, B, s))
    R = fill_rows(rows)
    return {'c': [m[0].round(4).tolist() for m in meta], 'S': [m[1].round(4).tolist() for m in meta], 'B': [m[2].round(4).tolist() for m in meta],
            's': [round(m[3], 4) for m in meta], 'r': R.round(4).tolist()}

bone = lambda *names: np.array([isBody[i] and any(dom[i].startswith(nm) for nm in names) for i in range(len(V))])
torsoSel = bone('root', 'pelvis', 'spine', 'breast', 'clavicle', 'shoulder01', 'neck01', 'special')
# the top of the shoulders (the sleeve head) belongs to the torso outline too
torsoSel |= bone('upperarm01', 'upperarm02') & (Vp[:, 1] > jh('upperarm01.L')[1] - 0.075)
neck = jh('neck01')
mid = Vp[torsoSel & (np.abs(Vp[:, 0]) < 0.012) & (Vp[:, 1] < jh('spine05')[1])]
crotchY = float(mid[:, 1].min())
# torso: vertical rings from below the crotch to the neck base, centred front-to-back on each slice
ys = np.linspace(jh('upperleg01.L')[1] - 0.27, neck[1] + 0.03, 91)
# below the crotch the torso outline includes both thighs (a shirt hem hangs over them)
legTop = bone('upperleg01', 'upperleg02')
Pt = Vp[torsoSel | legTop]; rows = []; cs = []
for y in ys:
    m = np.abs(Pt[:, 1] - y) < 0.012; q = Pt[m]
    cz = (q[:, 2].max() + q[:, 2].min()) / 2 if len(q) else (cs[-1][2] if cs else 0)
    c = np.array([0, y, cz]); cs.append(c)
    rows.append(hull_radii(np.stack([q[:, 0], q[:, 2] - cz], 1)) if len(q) else None)
R = fill_rows(rows)
# smooth the centre line
czs = np.convolve(np.pad([c[2] for c in cs], 3, mode='edge'), np.ones(7) / 7, 'valid')
R2 = []
for i, y in enumerate(ys):  # re-sample radii around the smoothed centre
    m = np.abs(Pt[:, 1] - y) < 0.012; q = Pt[m]
    R2.append(hull_radii(np.stack([q[:, 0], q[:, 2] - czs[i]], 1)) if len(q) else None)
torso = {'c': [[0, round(float(y), 4), round(float(z), 4)] for y, z in zip(ys, czs)], 'r': fill_rows(R2).round(4).tolist()}

arms = {}; legs = {}
for s_, sg in (('L', 1), ('R', -1)):
    ap = [jh(f'upperarm01.{s_}'), jh(f'lowerarm01.{s_}'), jh(f'wrist.{s_}')]
    arms[s_] = tube_grid(ap, bone(f'upperarm01.{s_}', f'upperarm02.{s_}', f'lowerarm01.{s_}', f'lowerarm02.{s_}'), 48, 0.012)
    k0 = next(i for i, s in enumerate(arms[s_]['s']) if s >= 0.06)   # near the shoulder the slices catch the armpit
    for i in range(k0): arms[s_]['r'][i] = arms[s_]['r'][k0]
    lp = [jh(f'upperleg01.{s_}') + np.array([0, 0.04, 0]), jh(f'lowerleg01.{s_}'), jh(f'foot.{s_}'), jh(f'foot.{s_}') + np.array([0, -0.05, 0])]
    side = np.array([isBody[i] and (Vp[i, 0] * sg > 0.004) for i in range(len(V))])
    legSel = bone(f'upperleg01.{s_}', f'upperleg02.{s_}', f'lowerleg01.{s_}', f'lowerleg02.{s_}') | (bone('pelvis', 'root') & side & (Vp[:, 1] < jh(f'upperleg01.{s_}')[1]))
    legs[s_] = tube_grid(lp, legSel, 70, 0.012)

# head, hair line and feet anchors
headV = Vp[bone('head', 'neck03')]
cran = headV[headV[:, 1] > eyes[0]['c'][1] + 0.025]
head = {'top': round(float(headV[:, 1].max()), 4),
        'c': [0, round(float((cran[:, 1].max() + eyes[0]['c'][1]) / 2), 4), round(float((cran[:, 2].max() + cran[:, 2].min()) / 2), 4)],
        'rx': round(float(np.abs(cran[:, 0]).max()), 4), 'rz': round(float((cran[:, 2].max() - cran[:, 2].min()) / 2), 4),
        'front': round(float(headV[:, 2].max()), 4)}
feet = {}
for s_, sg in (('L', 1), ('R', -1)):
    fv = Vp[bone(f'foot.{s_}', f'toe')]; fv = fv[fv[:, 0] * sg > 0]
    heel = fv[fv[:, 2] < fv[:, 2].min() + 0.02].mean(0); toe = fv[fv[:, 2] > fv[:, 2].max() - 0.035].mean(0)
    d = (toe - heel); d[1] = 0; L = np.linalg.norm(d); d /= L
    feet[s_] = {'heel': heel.round(4).tolist(), 'toe': toe.round(4).tolist(), 'len': round(float(fv[:, 2].max() - fv[:, 2].min()), 4), 'back': round(float(fv[:, 2].min()), 4),
                'w': round(float(fv[:, 0].max() - fv[:, 0].min()), 4), 'rotY': round(float(np.arctan2(d[0], d[2])), 4), 'ankle': jh(f'foot.{s_}').round(4).tolist()}

J = {n: jh(n).round(4).tolist() for n in ['neck01', 'neck02', 'head', 'spine01', 'spine03', 'spine05', 'upperleg01.L', 'upperleg01.R', 'lowerleg01.L', 'lowerleg01.R', 'foot.L', 'foot.R', 'upperarm01.L', 'upperarm01.R', 'lowerarm01.L', 'lowerarm01.R', 'wrist.L', 'wrist.R', 'clavicle.L', 'clavicle.R']}
info = {'license': 'CC0 1.0 (built from MakeHuman base mesh and targets)', 'height': HEIGHT, 'joints': J, 'eyes': eyes, 'head': head, 'feet': feet,
        'crotchY': round(float(crotchY), 4), 'torso': torso, 'arms': arms, 'legs': legs}
os.makedirs(OUT, exist_ok=True)
json.dump(info, open(os.path.join(OUT, 'human.json'), 'w'), separators=(',', ':'))
write_glb(os.path.join(OUT, 'human.glb'))
print('\nok', os.path.getsize(os.path.join(OUT, 'human.glb')), os.path.getsize(os.path.join(OUT, 'human.json')))
