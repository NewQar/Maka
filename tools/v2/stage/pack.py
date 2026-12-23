"""Makes the v2 garment files about half the size without a visible change: python3 tools/v2/stage/pack.py [file.glb ...]
Normals 16 bit, weights/bones/shade 8 bit, atlas uv 16 bit, triangle numbers 16 bit where they fit (KHR_mesh_quantization, which three.js
reads by itself). Positions and cloth metres stay exact. Safe to run again: packed files are left alone. Rewrites index.json at the end."""
import json,struct,sys,os,glob,numpy as np
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../../public/models/v2'); CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}; NC=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)
t0=t1=0
for f in sys.argv[1:] or sorted(glob.glob(D+'/*.glb')):
    if os.path.islink(f): continue
    b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); B=b[28+n:]; t0+=len(b)
    if 'KHR_mesh_quantization' in j.get('extensionsRequired',[]): t1+=len(b); continue
    def get(i): a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; dt=CT[a['componentType']]; k=NC[a['type']]; return np.frombuffer(B,dt,a['count']*k,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],k)
    role={}; 
    for m in j['meshes']:
        for p in m['primitives']:
            for k,i in p['attributes'].items(): role[i]=k
            role[p['indices']]='IDX'
    out=bytearray(); views=[]; q=lambda a,m,t:np.round(np.clip(a,-1 if m!=255 and m!=65535 else 0,1)*m).astype(t)
    for i,a in enumerate(j['accessors']):
        x=get(i); r=role.get(i); a.pop('byteOffset',None)
        if r=='NORMAL': x=np.c_[q(x,32767,np.int16),np.zeros(len(x),np.int16)]; a.update(componentType=5122,normalized=True); st=8
        elif r=='WEIGHTS_0': w=q(x/np.maximum(x.sum(1,keepdims=True),1e-9),255,np.int32); w[np.arange(len(w)),w.argmax(1)]+=255-w.sum(1); x=w.astype(np.uint8); a.update(componentType=5121,normalized=True); st=4
        elif r=='JOINTS_0': x=x.astype(np.uint8); a.update(componentType=5121); st=4
        elif r=='TEXCOORD_1' and x.min()>=0 and x.max()<=1: x=q(x,65535,np.uint16); a.update(componentType=5123,normalized=True); st=4
        elif r and r.startswith('_') and a['type']=='SCALAR' and x.min()>=0 and x.max()<=1: x=np.c_[q(x,255,np.uint8),np.zeros((len(x),3),np.uint8)]; a.update(componentType=5121,normalized=True); st=4
        elif r=='IDX': 
            if x.max()<65535: x=x.astype(np.uint16); a.update(componentType=5123)
            st=None
        else: st=None
        o=len(out); s=x.tobytes(); out.extend(s); out.extend(b'\0'*(-len(out)%4)); v=dict(buffer=0,byteOffset=o,byteLength=len(s)); 
        if r: v['target']=34963 if r=='IDX' else 34962
        if st: v['byteStride']=st
        a['bufferView']=len(views); views.append(v)
    j['bufferViews']=views; j['buffers']=[dict(byteLength=len(out))]
    for k in('extensionsRequired','extensionsUsed'): j[k]=sorted(set(j.get(k,[]))|{'KHR_mesh_quantization'})
    s=json.dumps(j,separators=(',',':')).encode(); s+=b' '*(-len(s)%4); z=b'glTF'+struct.pack('<II',2,28+len(s)+len(out))+struct.pack('<I',len(s))+b'JSON'+s+struct.pack('<I',len(out))+b'BIN\0'+bytes(out); open(f,'wb').write(z); t1+=len(z)
print('%.1f MB -> %.1f MB'%(t0/1e6,t1/1e6)); os.system('node '+os.path.join(os.path.dirname(os.path.abspath(__file__)),'manifest.mjs'))
