import numpy as np, trimesh, sys, json, os
sys.path.insert(0,'/home/claude/work/shared'); import makaglb
from scipy.spatial import cKDTree
OUT='/home/claude/maka/public/models/v2/'; os.makedirs(OUT,exist_ok=True); W='/home/claude/work/hatshoe/'
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def vnormals(V,F,weld=1e-6):
    u,inv=np.unique(np.round(V/weld),axis=0,return_inverse=True); inv=inv.ravel(); n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N=np.zeros((len(u),3))
    for k in range(3): np.add.at(N,inv[F[:,k]],n)
    N=N[inv]; return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
def ao(parts,occl,dist=.12,rays=96,floor=None,seed=0,bias=.0012):
    """cosine hemisphere occlusion per vertex; parts = list of dict V,F,N; occl = extra (V,F) list. Two sided cloth: rays start off the surface along N."""
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    VV=[];FF=[];n=0
    for v,f in [(p['V'],p['F']) for p in parts]+list(occl): VV.append(v);FF.append(f+n);n+=len(v)
    if floor is not None: VV.append(np.array([[-2,floor,-2],[2,floor,-2],[2,floor,2],[-2,floor,2]]));FF.append(np.array([[0,1,2],[0,2,3]])+n)
    R=RayMeshIntersector(trimesh.Trimesh(np.vstack(VV),np.vstack(FF),process=False)); g=np.random.default_rng(seed); u=(np.arange(rays)+.5)/rays; ph=np.arange(rays)*2.399963; d=np.c_[np.sqrt(u)*np.cos(ph),np.sqrt(u)*np.sin(ph),np.sqrt(1-u)]
    for p in parts:
        N=p['N']; a=np.where(abs(N[:,:1])<.8,[[1.,0,0]],[[0,1.,0]]); T=np.cross(N,a);T/=np.linalg.norm(T,axis=1,keepdims=True);B=np.cross(N,T); A=np.zeros(len(N))
        for s in range(0,rays,16):
            D=np.einsum('rk,vkj->vrj',d[s:s+16],np.stack([T,B,N],1)).reshape(-1,3); O=np.repeat(p['V']+N*bias,min(16,rays-s),0); loc,ir,_=R.intersects_location(O,D,multiple_hits=False); t=np.full(len(O),np.inf); t[ir]=np.linalg.norm(loc-O[ir],axis=1); A+=np.clip(t/dist,0,1).reshape(len(N),-1).__pow__(.7).sum(1)
        p['AO']=A/rays
def smooth_attr(V,F,a,it=2):
    u,inv=np.unique(np.round(V/1e-6),axis=0,return_inverse=True); inv=inv.ravel(); E=np.unique(np.sort(np.r_[inv[F[:,:2]],inv[F[:,1:]],inv[F[:,[2,0]]]],1),axis=0); c=np.bincount(inv); x=np.bincount(inv,a)/c
    for _ in range(it):
        s=np.bincount(E[:,0],x[E[:,1]],len(u))+np.bincount(E[:,1],x[E[:,0]],len(u)); d=np.bincount(E.ravel(),minlength=len(u)); x=.5*x+.5*s/np.maximum(d,1)
    return x[inv]
def rigid(p,rig,bone):
    i=[str(n) for n in rig['names']].index(bone); n=len(p['V']); p['J']=np.tile([i,0,0,0],(n,1)); p['W']=np.tile([1.,0,0,0],(n,1)); return p
def save(asset,fig,parts,js,rig):
    f=OUT+f'{asset}-{fig}.json'
    if os.path.exists(f): js={**{k:v for k,v in json.load(open(f)).items() if k not in js},**js}      # keep keys others added (hijab fit)
    s=makaglb.write(OUT+f'{asset}-{fig}.glb',parts,rig); json.dump(js,open(OUT+f'{asset}-{fig}.json','w'),indent=1); print(asset,fig,sum(len(p['F']) for p in parts),'tris',s//1024,'KB',{p['name']:len(p['F']) for p in parts})
