# Read one of our skinned garment .glb files and give its shape at the rest pose (arms as the mannequin stands).
import json, struct, numpy as np
CT={5126:np.float32,5123:np.uint16,5125:np.uint32,5121:np.uint8}; NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def read(path):
    b=open(path,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; js=json.loads(b[20:20+n]); off=20+n; bl=struct.unpack('<I',b[off:off+4])[0]; bin_=b[off+8:off+8+bl]
    def acc(i):
        a=js['accessors'][i]; v=js['bufferViews'][a['bufferView']]; dt=CT[a['componentType']]; k=NC[a['type']]
        o=v.get('byteOffset',0)+a.get('byteOffset',0); arr=np.frombuffer(bin_,dt,a['count']*k,o).reshape(a['count'],k) if k>1 else np.frombuffer(bin_,dt,a['count'],o)
        return arr.copy()
    pr=next(m for m in js['meshes'])['primitives'][0]; at=pr['attributes']
    out={k:acc(v) for k,v in at.items()}; out['F']=acc(pr['indices']).reshape(-1,3)
    sk=js['skins'][0]; out['IBM']=acc(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    out['jnames']=[js['nodes'][j].get('name') for j in sk['joints']]
    return out
def rest_shape(path, names, H, parents):
    g=read(path); idx={n:i for i,n in enumerate(names)}
    Wm=np.stack([np.eye(4) for _ in g['jnames']])
    for k,n in enumerate(g['jnames']): Wm[k][:3,3]=H[idx[n]]
    S=np.einsum('kij,kjl->kil',Wm,g['IBM'])
    P=g['POSITION'].astype(float); Ph=np.c_[P,np.ones(len(P))]; J=g['JOINTS_0'].astype(int); W=g['WEIGHTS_0'].astype(float)
    out=np.zeros((len(P),3))
    for k in range(4): out+=W[:,k:k+1]*np.einsum('nij,nj->ni',S[J[:,k]],Ph)[:,:3]
    return out, g['F'], g.get('TEXCOORD_0')
