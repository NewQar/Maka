# Build the MAKA template human from MakeHuman's CC0 base mesh and targets.
# Output (metres, y up, facing +z, feet on y=0): posed vertex positions + mesh groups, saved to body.npz
import json, os, sys, numpy as np

D = os.environ.get('MH_DATA', 'makehuman/makehuman/data')  # a clone of github.com/makehumancommunity/makehuman

def load_obj(path):
    V, VT, F, FT, G = [], [], [], [], []
    g = None
    for line in open(path):
        if line.startswith('v '): V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('vt '): VT.append([float(x) for x in line.split()[1:3]])
        elif line.startswith('g '): g = line.split()[1]
        elif line.startswith('f '):
            parts = [p.split('/') for p in line.split()[1:]]
            F.append([int(p[0]) - 1 for p in parts]); FT.append([int(p[1]) - 1 for p in parts]); G.append(g)
    return np.array(V), np.array(VT), F, FT, G

def target(name, w, V):
    if w == 0: return
    p = os.path.join(D, 'targets', name + '.target')
    for line in open(p):
        if line[0] in '#\n': continue
        i, x, y, z = line.split(); V[int(i)] += w * np.array([float(x), float(y), float(z)])

def build(gender='male', age='young', muscle=0.6, weight=0.5, height=0.6, prop=0.7,
          race={'asian': 0.55, 'caucasian': 0.2, 'african': 0.25}):
    V, VT, F, FT, G = load_obj(os.path.join(D, '3dobjs/base.obj'))
    # muscle / weight interpolation the way MakeHuman's macro modifier does it
    def lvl(v, lo, mid, hi):
        return {lo: max(0, 1 - v * 2), mid: 1 - abs(v - 0.5) * 2, hi: max(0, v * 2 - 1)}
    mus = lvl(muscle, 'minmuscle', 'averagemuscle', 'maxmuscle')
    wei = lvl(weight, 'minweight', 'averageweight', 'maxweight')
    for m, mw in mus.items():
        for w_, ww in wei.items():
            k = mw * ww
            if k <= 0: continue
            target(f'macrodetails/universal-{gender}-{age}-{m}-{w_}', k, V)
            hname = 'maxheight' if height >= 0.5 else 'minheight'
            target(f'macrodetails/height/{gender}-{age}-{m}-{w_}-{hname}', k * abs(height - 0.5) * 2, V)
            target(f'macrodetails/proportions/{gender}-{age}-{m}-{w_}-idealproportions', k * prop, V)
    for r, rw in race.items(): target(f'macrodetails/{r}-{gender}-{age}', rw, V)
    return V, VT, F, FT, G

def rot(axis, ang):
    axis = np.asarray(axis, float); axis /= np.linalg.norm(axis)
    x, y, z = axis; c, s = np.cos(ang), np.sin(ang); C = 1 - c
    return np.array([[c + x*x*C, x*y*C - z*s, x*z*C + y*s], [y*x*C + z*s, c + y*y*C, y*z*C - x*s], [z*x*C - y*s, z*y*C + x*s, c + z*z*C]])

def pose(V, poses):
    """poses: {bone: (axis, angle_rad)} applied in bone's local frame at its head. Linear blend skinning."""
    sk = json.load(open(os.path.join(D, 'rigs/default.mhskel')))
    W = json.load(open(os.path.join(D, 'rigs/default_weights.mhw')))['weights']
    J = {k: V[v].mean(0) for k, v in sk['joints'].items()}
    bones = sk['bones']
    head = {b: J[d['head']] for b, d in bones.items()}
    # world transforms (R, t) per bone: p' = R p + t
    T = {}
    def world(b):
        if b in T: return T[b]
        par = bones[b]['parent']
        R0, t0 = world(par) if par else (np.eye(3), np.zeros(3))
        if b in poses:
            ax, ang = poses[b]; Rl = rot(ax, ang); h = head[b]
            R = R0 @ Rl; t = R0 @ (h - Rl @ h) + t0
        else: R, t = R0, t0
        T[b] = (R, t); return T[b]
    for b in bones: world(b)
    out = np.zeros_like(V); tot = np.zeros(len(V))
    for b, lst in W.items():
        R, t = T[b]
        idx = np.array([i for i, _ in lst]); w = np.array([w for _, w in lst])
        out[idx] += w[:, None] * (V[idx] @ R.T + t); tot[idx] += w
    miss = tot < 1e-6
    out[~miss] /= tot[~miss, None]; out[miss] = V[miss]
    return out, J, T

if __name__ == '__main__':
    V, VT, F, FT, G = build()
    np.savez('/home/claude/mhbuild/raw.npz', V=V)
    print('height (dm):', V[:, 1].max() - V[:, 1].min())

def align(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b)
    ax = np.cross(a, b); s = np.linalg.norm(ax)
    if s < 1e-9: return (np.array([1., 0, 0]), 0.0)
    return (ax / s, float(np.arctan2(s, np.dot(a, b))))

def relaxed(V, armDeg=9, foreDeg=12, split=0.3, legDeg=2.2):
    """Arms down by the sides with a slight elbow bend."""
    sk = json.load(open(os.path.join(D, 'rigs/default.mhskel')))
    J = {k: V[v].mean(0) for k, v in sk['joints'].items()}
    P = {}
    for s, sg in (('L', 1), ('R', -1)):
        sh, el, wr = J[f'upperarm01.{s}____head'], J[f'lowerarm01.{s}____head'], J[f'wrist.{s}____head']
        u = el - sh
        cur = np.degrees(np.arctan2(abs(u[0]), -u[1]))
        drop = np.radians(cur - armDeg) * -sg
        P[f'shoulder01.{s}'] = ((0, 0, 1), drop * split)
        P[f'upperarm01.{s}'] = ((0, 0, 1), drop * (1 - split))
        R1 = rot((0, 0, 1), drop)
        ud = R1 @ u; ud /= np.linalg.norm(ud)
        # forearm: along the upper arm, tipped forward a little
        d2 = rot((1, 0, 0), -np.radians(foreDeg)) @ ud
        f = wr - el
        P[f'lowerarm01.{s}'] = align(f, R1.T @ d2)
        # bring the feet in under the hips a little, keep the soles flat
        hp, an = J[f'upperleg01.{s}____head'], J[f'foot.{s}____head']
        lg = an - hp; cur = np.arctan2(abs(lg[0]), -lg[1]); want = np.radians(legDeg)
        P[f'upperleg01.{s}'] = ((0, 0, 1), -(cur - want) * sg)
        P[f'foot.{s}'] = ((0, 0, 1), (cur - want) * sg)
    return P
