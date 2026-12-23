"""Shared GLB reader/writer. write(path, parts, rig) with parts = [dict(name, V, F, N, UV0, UV1=None, J, W, AO=None, extra={'_X':(n,k)})].
One SkinnedMesh per part (part name = mesh/material name). load_rig('tall'|'petite') -> npz dict."""
import numpy as np, json, struct, os
HERE=os.path.dirname(os.path.abspath(__file__))
def load_rig(fig): d=np.load(f'{HERE}/rig-{fig}.npz',allow_pickle=True); return {k:d[k] for k in d.files}
def write(path, parts, rig):
    H=rig['H']; names=[str(n) for n in rig['names']]; par=[str(p) for p in rig['parents']]; par=[None if p in('','None') else p for p in par]
    b=bytearray(); views=[]; acc=[]
    def add(a,ct,ty,tg=None,mm=False,norm=False):
        o=len(b); r=a.tobytes(); b.extend(r); b.extend(b'\0'*(-len(b)%4)); v=dict(buffer=0,byteOffset=o,byteLength=len(r)); 
        if tg: v['target']=tg
        views.append(v); x=dict(bufferView=len(views)-1,componentType=ct,count=len(a),type=ty)
        if mm: x['min']=a.min(0).tolist(); x['max']=a.max(0).tolist()
        acc.append(x); return len(acc)-1
    f=lambda a:np.ascontiguousarray(a,np.float32); T={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4'}
    meshes=[];mats=[]
    for i,p in enumerate(parts):
        W=f(p['W']); W=W/W.sum(1,keepdims=True); N=f(p['N']); N=N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
        at=dict(POSITION=add(f(p['V']),5126,'VEC3',34962,True),NORMAL=add(N,5126,'VEC3',34962),JOINTS_0=add(np.ascontiguousarray(p['J'],np.uint16),5123,'VEC4',34962),WEIGHTS_0=add(W,5126,'VEC4',34962),TEXCOORD_0=add(f(p['UV0']),5126,'VEC2',34962))
        if p.get('UV1') is not None: at['TEXCOORD_1']=add(f(p['UV1']),5126,'VEC2',34962)
        ex=dict(p.get('extra') or {}); 
        if p.get('AO') is not None: ex['_AO']=np.asarray(p['AO']).reshape(-1,1)
        for k,a in ex.items(): a=f(a).reshape(len(p['V']),-1); at[k]=add(a[:,0] if a.shape[1]==1 else a,5126,T[a.shape[1]],34962)
        ix=add(np.ascontiguousarray(p['F'],np.uint32).ravel(),5125,'SCALAR',34963); meshes.append(dict(name=p['name'],primitives=[dict(attributes=at,indices=ix,material=i)])); mats.append(dict(name=p['name'],doubleSided=True,pbrMetallicRoughness=dict(roughnessFactor=.9,metallicFactor=0)))
    I=np.tile(np.eye(4,dtype=np.float32),(len(names),1,1)); I[:,:3,3]=-H; ib=add(np.ascontiguousarray(I.transpose(0,2,1)).reshape(-1,16),5126,'MAT4')
    n0=len(parts); ix={n:i for i,n in enumerate(names)}; nodes=[dict(name=p['name'],mesh=i,skin=0) for i,p in enumerate(parts)]
    for i,n in enumerate(names):
        nd=dict(name=n,translation=[float(x) for x in H[i]-(H[ix[par[i]]] if par[i] else 0)]); k=[n0+j for j in range(len(names)) if par[j]==n]
        if k: nd['children']=k
        nodes.append(nd)
    roots=[n0+i for i in range(len(names)) if not par[i]]
    g=dict(asset=dict(version='2.0',generator='MAKA v2'),scene=0,scenes=[dict(nodes=list(range(n0))+roots)],nodes=nodes,meshes=meshes,materials=mats,skins=[dict(joints=list(range(n0,n0+len(names))),inverseBindMatrices=ib,skeleton=roots[0])],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(b))])
    j=json.dumps(g).encode(); j+=b' '*(-len(j)%4); open(path,'wb').write(b'glTF'+struct.pack('<II',2,28+len(j)+len(b))+struct.pack('<I',len(j))+b'JSON'+j+struct.pack('<I',len(b))+b'BIN\0'+bytes(b)); return os.path.getsize(path)
def read(path):
    """-> list of dicts (name, POSITION, NORMAL, TEXCOORD_0, ..., F). Positions are already the rest pose for v2 files and for public/models/*."""
    b=open(path,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; js=json.loads(b[20:20+n]); B=b[28+n:]
    CT={5120:np.int8,5122:np.int16,5126:np.float32,5123:np.uint16,5125:np.uint32,5121:np.uint8}; NC=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)
    def ac(i):
        a=js['accessors'][i]; v=js['bufferViews'][a['bufferView']]; k=NC[a['type']]; dt=np.dtype(CT[a['componentType']]); o=v.get('byteOffset',0)+a.get('byteOffset',0); st=v.get('byteStride') or k*dt.itemsize
        r=np.frombuffer(B,np.uint8,st*(a['count']-1)+k*dt.itemsize,o); r=np.lib.stride_tricks.as_strided(r,(a['count'],k*dt.itemsize),(st,1)); q=np.ascontiguousarray(r).view(dt).reshape(a['count'],k).copy(); return np.maximum(q.astype(np.float32)/np.iinfo(dt).max,-1) if a.get('normalized') else q
    out=[]
    for m in js['meshes']:
        for p in m['primitives']: d={k:ac(v) for k,v in p['attributes'].items()}; d['F']=ac(p['indices']).reshape(-1,3).astype(int); d['name']=m.get('name','mesh'); out.append(d)
    return out
