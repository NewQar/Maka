import json, struct, sys, numpy as np
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def load(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'glTF'
    off, js, bin_ = 12, None, None
    while off < len(b):
        ln, ty = struct.unpack_from('<II', b, off); ch = b[off + 8: off + 8 + ln]
        if ty == 0x4E4F534A: js = json.loads(ch)
        elif ty == 0x004E4942: bin_ = ch
        off += 8 + ln
    return js, bin_
def acc(js, bin_, i):
    a = js['accessors'][i]; bv = js['bufferViews'][a['bufferView']]
    dt = np.dtype(CT[a['componentType']]); n = NC[a['type']]
    start = bv.get('byteOffset', 0) + a.get('byteOffset', 0); stride = bv.get('byteStride', 0)
    if stride and stride != dt.itemsize * n:
        raw = np.frombuffer(bin_, np.uint8, count=stride * a['count'], offset=start).reshape(a['count'], stride)
        arr = raw[:, :dt.itemsize * n].copy().view(dt).reshape(a['count'], n)
    else:
        arr = np.frombuffer(bin_, dt, count=a['count'] * n, offset=start).reshape(a['count'], n)
    if a.get('normalized'):
        arr = arr.astype(np.float32) / np.iinfo(dt).max
    return arr.astype(np.float64) if dt.kind == 'f' or a.get('normalized') else arr
def quat_mat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def node_mat(n):
    if 'matrix' in n: return np.array(n['matrix']).reshape(4, 4).T
    M = np.eye(4); s = n.get('scale', [1, 1, 1]); r = n.get('rotation', [0, 0, 0, 1]); t = n.get('translation', [0, 0, 0])
    M[:3, :3] = quat_mat(r) @ np.diag(s); M[:3, 3] = t; return M
def meshes(path):
    js, bin_ = load(path)
    nodes = js.get('nodes', []); out = []
    def walk(i, P):
        n = nodes[i]; M = P @ node_mat(n)
        if 'mesh' in n:
            skinned = 'skin' in n
            for pr in js['meshes'][n['mesh']]['primitives']:
                at = pr['attributes']; V = acc(js, bin_, at['POSITION'])[:, :3]
                if not skinned: V = (M[:3, :3] @ V.T).T + M[:3, 3]
                F = acc(js, bin_, pr['indices']).reshape(-1, 3) if 'indices' in pr else np.arange(len(V)).reshape(-1, 3)
                out.append(dict(V=V, F=F.astype(np.int64), attrs=sorted(at), mat=pr.get('material'), skinned=skinned, name=n.get('name', '')))
        for c in n.get('children', []): walk(c, M)
    for r in js['scenes'][js.get('scene', 0)]['nodes']: walk(r, np.eye(4))
    return js, out

def world_mats(js):
    nodes = js['nodes']; W = {}
    par = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
    def wm(i):
        if i not in W: W[i] = (wm(par[i]) if i in par else np.eye(4)) @ node_mat(nodes[i])
        return W[i]
    for i in range(len(nodes)): wm(i)
    return W
def skinned_on(garment_path, figure_path):
    """garment vertices as the site shows them: bound to the figure's own bones in rest pose"""
    gjs, gbin = load(garment_path); fjs, _ = load(figure_path)
    fW = world_mats(fjs); fname = {n.get('name'): i for i, n in enumerate(fjs['nodes'])}
    sk = gjs['skins'][0]; ibm = acc(gjs, gbin, sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    J = np.stack([fW[fname[gjs['nodes'][j]['name']]] @ ibm[k] for k, j in enumerate(sk['joints'])])
    out = []
    for n in gjs['nodes']:
        if 'mesh' not in n: continue
        for pr in gjs['meshes'][n['mesh']]['primitives']:
            at = pr['attributes']; V = acc(gjs, gbin, at['POSITION'])[:, :3]
            jo = acc(gjs, gbin, at['JOINTS_0']).astype(int); we = acc(gjs, gbin, at['WEIGHTS_0']).astype(float)
            we = we / np.maximum(we.sum(1, keepdims=True), 1e-9)
            Vh = np.c_[V, np.ones(len(V))]; R = np.zeros((len(V), 3))
            for k in range(4): R += we[:, k:k+1] * np.einsum('nij,nj->ni', J[jo[:, k]], Vh)[:, :3]
            F = acc(gjs, gbin, pr['indices']).reshape(-1, 3).astype(np.int64)
            out.append(dict(V=R, F=F))
    return out
