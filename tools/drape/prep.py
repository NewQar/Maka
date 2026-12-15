# Inputs for the Blender drape: the garment (seams welded for the sim), the normal mannequin, and a "start" body:
# shrunk toward its bones and posed like the person the garment was made on, so it begins fully inside the cloth.
import sys, os; sys.path.insert(0,'/tmp/rig')
from gutil import *
from scipy.spatial.transform import Rotation as Rot
G=sys.argv[1]; ABD,FWD,CF,SHR=[float(a) for a in sys.argv[2:6]]
s=trimesh.load(f'/tmp/rig/{G}_s.glb',force='mesh',process=False); P=s.vertices.copy(); Fh=s.faces; UV=s.visual.uv
# grade the garment up to our mannequin's size (it was made for a smaller person)
GR=[float(a) for a in os.environ.get('GRADE','1.1,1.04,1.1').split(',')]
c=np.array([0, P[:,1].min(), P[:,2].mean()]); P=c+(P-c)*GR
# weld panels that meet (within 3 mm) so the sim sews them together
key=np.round(P/0.003).astype(np.int64); _,wmap=np.unique(key,axis=0,return_inverse=True); wmap=wmap.ravel()
nW=wmap.max()+1; PW=np.zeros((nW,3)); np.add.at(PW,wmap,P); PW/=np.bincount(wmap,minlength=nW)[:,None]
FW=wmap[Fh]; FW=FW[(FW[:,0]!=FW[:,1])&(FW[:,1]!=FW[:,2])&(FW[:,0]!=FW[:,2])]
# sew the seams CLO left a few mm apart: join boundary points that face each other across a gap
sys.path.insert(0,'/tmp/drape'); from seams import seam_pairs
from scipy.sparse.csgraph import connected_components
import scipy.sparse as sp
for md in (0.0045,):
    pr=seam_pairs(PW,FW,md)
    n_,lab=connected_components(sp.coo_matrix((np.ones(len(pr)),(pr[:,0],pr[:,1])),shape=(len(PW),)*2),directed=False)
    PW2=np.zeros((n_,3)); np.add.at(PW2,lab,PW); PW2/=np.bincount(lab,minlength=n_)[:,None]
    wmap=lab[wmap]; FW=lab[FW]; PW=PW2
    FW=FW[(FW[:,0]!=FW[:,1])&(FW[:,1]!=FW[:,2])&(FW[:,0]!=FW[:,2])]
    print('sewn', len(pr),'seam pairs')
idx={n:i for i,n in enumerate(names)}
kids={n:[c for c,p in zip(names,parents) if p==n] for n in names}
dom=np.array(names)[J[np.arange(len(J)),np.argmax(W,1)]]
CEN=V.copy()
for n in names:
    sel=dom==n
    if not sel.any(): continue
    a=H[idx[n]]
    if kids[n]: b=np.mean([H[idx[c]] for c in kids[n]],0)
    else:
        pa=parents[names.index(n)]; d=a-H[idx[pa]]; b=a+d/np.linalg.norm(d)*0.15
    ab=b-a; t=np.clip(((V[sel]-a)@ab)/(ab@ab),0,1); c=a+t[:,None]*ab
    CEN[sel]=c
def pose(Vin, abd, fwd, cfwd):
    loc={n:np.eye(3) for n in names}
    for n,sg in (('upperR',1),('upperL',-1)): loc[n]=Rot.from_euler('XYZ',[np.radians(fwd),0,np.radians(sg*abd)]).as_matrix()
    for n,sg in (('clavR',1),('clavL',-1)): loc[n]=Rot.from_euler('XYZ',[0,np.radians(-sg*cfwd),0]).as_matrix()
    for n,u,e,w in (('foreR','upperR','foreR','handR'),('foreL','upperL','foreL','handL')):   # straighten the elbow, like the garment's sleeves
        a=H[idx[e]]-H[idx[u]]; b=H[idx[w]]-H[idx[e]]
        loc[n]=Rot.align_vectors([a/np.linalg.norm(a)],[b/np.linalg.norm(b)])[0].as_matrix()
    Wm={}
    for n,pa in zip(names,parents):
        M=np.eye(4); M[:3,:3]=loc[n]; M[:3,3]=H[idx[n]]-(H[idx[pa]] if pa else 0); Wm[n]=(Wm[pa]@M) if pa else M
    S=np.stack([Wm[n]@np.vstack([np.c_[np.eye(3),-H[idx[n]]],[0,0,0,1]]) for n in names])
    Vh=np.c_[Vin,np.ones(len(Vin))]; out=np.zeros((len(Vin),3))
    for k in range(4): out+=W[:,k:k+1]*np.einsum('nij,nj->ni',S[J[:,k]],Vh)[:,:3]
    return out, Wm
from trimesh.ray.ray_pyembree import RayMeshIntersector
fac=np.full(len(V),SHR); PWt=PW
for it in range(8):
    Vs=CEN+(V-CEN)*fac[:,None]; start,_=pose(Vs,ABD,FWD,CF)
    r=RayMeshIntersector(trimesh.Trimesh(start,F,process=False))
    _,ri,_=r.intersects_location(PWt,np.tile([0.3,0.2,0.93],(len(PWt),1)),multiple_hits=True)
    ins=np.bincount(ri,minlength=len(PWt))%2==1
    print('pass',it,'cloth inside start body:',int(ins.sum()))
    if ins.sum()<20: break
    near=cKDTree(start).query_ball_point(PWt[ins],0.05)
    hit=np.unique(np.concatenate([np.array(a,int) for a in near]))
    fac[hit]*=0.5
endb,Wm=pose(V,ABD,FWD,CF)
print('forearm eulers', {n:np.round(Rot.from_matrix(np.linalg.inv(Wm[parents[names.index(n)]][:3,:3])@Wm[n][:3,:3]).as_euler('XYZ'),4).tolist() for n in ('foreR','foreL')}); IBM=np.stack([np.linalg.inv(Wm[n]) for n in names])
np.savez(f'/tmp/drape/{G}.npz', P=P, Fh=Fh, UV=UV, wmap=wmap, PW=PW, FW=FW, body=endb, rest=V, bodyF=F, start=start, IBM=IBM)
print('cloth', len(P),'-> welded', nW, '| body', len(V))
