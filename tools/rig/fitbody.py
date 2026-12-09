# Instead of reshaping the garment, reshape the mannequin to fit inside it (for one garment).
# 1) find the arm pose that puts the arms inside the sleeves, 2) sink the body wherever it pokes through the cloth,
# spreading the change smoothly, 3) save a mannequin variant + the untouched garment, both skinned to the same skeleton.
import sys, os, subprocess; sys.path.insert(0,'/tmp/rig')
from gutil import *
from glbw import write_skinned
from scipy.spatial.transform import Rotation as Rot
G=sys.argv[1]
CFG={'hoodie-knit': dict(src='/tmp/h3/hoodie3.obj', dz=-0.02, dy=0.0, gap=0.006, si='0.7')}[G]
m=trimesh.load(CFG['src'], force='mesh', process=False)
parts=m.split(only_watertight=False)
out_=lambda p: np.linalg.norm(p.vertices[:,[0,2]]/1000-[0,0.01],axis=1).mean()
used=set(); keep=[]
for a_,p in enumerate(parts):
    if a_ in used: continue
    tw=next((b_ for b_ in range(a_+1,len(parts)) if b_ not in used and len(parts[b_].faces)==len(p.faces) and np.median(cKDTree(parts[b_].vertices).query(p.vertices[::7])[0])<4.0),None)
    used.add(a_)
    if tw is None: keep.append(p)
    else: used.add(tw); keep.append(p if out_(p)>=out_(parts[tw]) else parts[tw])
print('panels', len(parts),'->',len(keep))
m=trimesh.util.concatenate(keep)
v=m.vertices/1000.+[0,CFG['dy'],CFG['dz']]
uv=m.visual.uv if getattr(m.visual,'uv',None) is not None else np.zeros((len(v),2))
trimesh.Trimesh(v,m.faces,visual=trimesh.visual.TextureVisuals(uv=uv),process=False).export(f'/tmp/rig/{G}_in.obj')
subprocess.run(['npx','obj2gltf','-i',f'/tmp/rig/{G}_in.obj','-o',f'/tmp/rig/{G}_raw.glb'],check=True,capture_output=True,cwd='/tmp/m3d')
subprocess.run(['npx','gltfpack','-i',f'/tmp/rig/{G}_raw.glb','-o',f'/tmp/rig/{G}_s.glb','-si',CFG['si'],'-slb','-noq','-kv'],check=True,capture_output=True,cwd='/tmp/m3d')
s=trimesh.load(f'/tmp/rig/{G}_s.glb',force='mesh',process=False); P=s.vertices.copy(); Fh=s.faces; UV=s.visual.uv
idx={n:i for i,n in enumerate(names)}
def pose(abd, fwd, cfwd=0.0):
    loc={n:np.eye(3) for n in names}
    for n,sg in (('upperR',1),('upperL',-1)): loc[n]=Rot.from_euler('XYZ',[np.radians(fwd),0,np.radians(sg*abd)]).as_matrix()
    for n,sg in (('clavR',1),('clavL',-1)): loc[n]=Rot.from_euler('XYZ',[0,np.radians(-sg*cfwd),0]).as_matrix()
    Wm={}
    for n,pa in zip(names,parents):
        M=np.eye(4); M[:3,:3]=loc[n]; M[:3,3]=H[idx[n]]-(H[idx[pa]] if pa else 0); Wm[n]=(Wm[pa]@M) if pa else M
    S=np.stack([Wm[n]@np.vstack([np.c_[np.eye(3),-H[idx[n]]],[0,0,0,1]]) for n in names])
    Vh=np.c_[V,np.ones(len(V))]; out=np.zeros((len(V),3))
    for k in range(4): out+=W[:,k:k+1]*np.einsum('nij,nj->ni',S[J[:,k]],Vh)[:,:3]
    return out, Wm, S
# 1) arm pose: the sleeve cloth should surround the arm. Score = how far arm points sit from the cloth (arm should be inside).
ct=cKDTree(P)
armpts=np.where(ARM&(y>1.0)&(y<1.45))[0]
best=None
for cf in (0,6,12):
  for fwd in range(-26,6,3):
    for abd in range(-6,10,2):
        pv,_,_=pose(abd,fwd,cf); d=ct.query(pv[armpts])[0]; sc=np.mean(np.minimum(d,0.12))
        if best is None or sc<best[0]: best=(sc,abd,fwd,cf)
print('arm pose: abd',best[1],'fwd',best[2],'shoulder fwd',best[3],'score mm',round(best[0]*1000,1))
posed,Wm,S=pose(best[1],best[2],best[3])
# 2) sink the body inside the cloth
cm=trimesh.Trimesh(P,Fh,process=False); cn=cm.vertex_normals.copy()
pb=trimesh.Trimesh(posed,F,process=False); bn=pb.vertex_normals.copy()
# cloth normals point away from the body
d,i=cKDTree(posed).query(P); flip=np.einsum('ij,ij->i',cn,bn[i])<0; cn[flip]*=-1
cs,fi=trimesh.sample.sample_surface(cm,500000); csn=cm.face_normals[fi].copy(); d,i=cKDTree(posed).query(cs); csn[np.einsum('ij,ij->i',csn,bn[i])<0]*=-1
tc=cKDTree(cs)
A=pb.edges_sparse.astype(float); deg=np.maximum(np.asarray(A.sum(1)).ravel(),1)
# arm axes in the posed body (shoulder joint -> wrist joint)
def wpos(n): return Wm[n][:3,3]
axes={sg:(wpos('upper'+sg), wpos('hand'+sg)) for sg in ('R','L')}
side=np.where(x>=0,'R','L')
isArm=ARM&(y>0.98)&(y<1.34)            # arm below the armpit (hands stay as they are; shoulders sink like the body)
isHand=ARM&(y<=0.98)
def armfrac(Bc):
    out=np.zeros(len(Bc)); radv=np.zeros_like(Bc); r=np.zeros(len(Bc))
    for sg in ('R','L'):
        a0,b0=axes[sg]; d0=(b0-a0)/np.linalg.norm(b0-a0); sel=isArm&(side==sg)
        rel=Bc[sel]-a0; t=rel@d0; rv=rel-np.outer(t,d0); radv[sel]=rv; r[sel]=np.linalg.norm(rv,axis=1)
    return radv, r
# the hoodie hides the torso and upper arms completely, so those parts of the body are simply left out
# (this is what games do: nothing hidden can poke through). Kept: head and neck, hands and wrists, hips and legs.
# that person has lower, narrower shoulders and a longer neck than our mannequin. So the shoulders, chest, back and
# upper arms (all under the hoodie) are left out, and a new neck is built: the mannequin's own neck shape at 1.65 m,
# carried straight down into the collar. Head, hands and legs stay exactly as they were.
c0=np.array([0.0,-0.015]); TOP=1.65
zone=(y>1.30)&(y<TOP+0.02)&~ARM
CUT=1.645; CUT2=1.655
keepv=(y>CUT2)|((y<0.93)&~ARM)|(ARM&(y<1.0))
Fk=F[keepv[F].all(1)]
pm=trimesh.Trimesh(posed,F,process=False); NA=64; angs=np.linspace(-np.pi,np.pi,NA,endpoint=False)
def ring(h):
    sec=pm.section([0,1,0],[0,h,0]); Pp=np.vstack([np.vstack([p0+(p1-p0)*t_ for t_ in np.linspace(0,1,12)]) for d_ in sec.discrete for p0,p1 in zip(d_[:-1],d_[1:])]); Pp=Pp[np.hypot(Pp[:,0]-c0[0],Pp[:,2]-c0[1])<0.16]
    a_=np.arctan2(Pp[:,2]-c0[1],Pp[:,0]-c0[0]); r_=np.hypot(Pp[:,0]-c0[0],Pp[:,2]-c0[1]); out=[]
    for t in angs:
        sel=np.abs((a_-t+np.pi)%(2*np.pi)-np.pi)<0.12; out.append(r_[sel].max())
    out=np.array(out); return np.convolve(np.r_[out[-2:],out,out[:2]],[.1,.2,.4,.2,.1],'valid')
base=ring(TOP)
hs=np.r_[np.linspace(1.34,1.57,14), np.linspace(1.58,1.705,26)]
RR=[]
for h in hs:
    RR.append(base*(1+0.10*sst(CUT,1.40,h))*0.99 if h<=CUT else np.minimum(base, ring(h))*(0.998 if h<CUT2+0.004 else 0.985))
RR=np.array(RR); free=(hs>1.57)&(hs<CUT2-0.002)
for _ in range(60): RR[free]=0.25*np.roll(RR,1,0)[free]+0.5*RR[free]+0.25*np.roll(RR,-1,0)[free]
RR[free]=np.minimum(RR[free], np.maximum.accumulate(RR[::-1])[::-1][free]*1.0+1)
rings=[np.c_[c0[0]+rr*np.cos(angs), np.full(NA,h), c0[1]+rr*np.sin(angs)] for h,rr in zip(hs,RR)]
TV=np.vstack(rings); TF=[]
for k in range(len(hs)-1):
    for j in range(NA):
        a0=k*NA+j; a1=k*NA+(j+1)%NA; b0=a0+NA; b1=a1+NA; TF+= [[a0,b0,a1],[a1,b0,b1]]
TF=np.array(TF)
tm=trimesh.Trimesh(TV,TF,process=False)
if np.mean(np.einsum('ij,ij->i',tm.vertex_normals,TV-np.c_[np.full(len(TV),c0[0]),TV[:,1],np.full(len(TV),c0[1])]))<0: TF=TF[:,::-1]
# skin the new neck like the nearest original neck/upper-back skin
dn,inn=cKDTree(posed[zone|(y>TOP)&(y<TOP+0.03)]).query(TV); src_=np.where(zone|(y>TOP)&(y<TOP+0.03))[0][inn]
print('body faces kept', len(Fk),'of',len(F),'+ new neck', len(TF))
B=posed.copy(); scl=np.array([1.0])
d,i=tc.query(B); sd=np.einsum('ij,ij->i',cs[i]-B,csn[i]); print('still poking through:', int(((d<0.05)&(sd<0.0)&keepv).sum()))
# keep head, hands, feet exactly as they were
B[(y>1.70)|(y<0.75)|isHand]=posed[(y>1.70)|(y<0.75)|isHand]
# 3) write both, bound to the posed skeleton
IBM=np.stack([np.linalg.inv(Wm[n]) for n in names])
Mv=np.einsum('nk,nkij->nij', W, S[J])
Bb=np.einsum('nij,nj->ni', np.linalg.inv(Mv), np.c_[B,np.ones(len(B))])[:,:3]       # back to bind space of the posed skeleton
# (posed skeleton's bind = posed shape, so the body is written in posed space)
NB=trimesh.Trimesh(B,F,process=False).vertex_normals
TN=trimesh.Trimesh(TV,TF,process=False).vertex_normals.copy()
up_=TV[:,1]>CUT2-0.012; kk=np.where(keepv&(y>CUT2))[0]; _,jn=cKDTree(B[kk]).query(TV[up_]); bl=sst(CUT2-0.012,CUT2,TV[up_,1])[:,None]
TN[up_]=TN[up_]*(1-bl)+NB[kk[jn]]*bl; TN/=np.linalg.norm(TN,axis=1,keepdims=True)
B=np.r_[B,TV]; NB=np.r_[NB,TN]; Fk=np.r_[Fk,TF+len(posed)]; J=np.r_[J,J[src_]]; W=np.r_[W,W[src_]]
write_skinned(f'/home/claude/maka-repo/public/models/mannequin-{G}.glb', B, Fk, J, W, H, names, parents, name='mannequin', extra={'NORMAL':NB.astype(np.float32)}, ibm=IBM)
d,i=cKDTree(posed).query(P,k=8); wd=1/np.maximum(d,1e-4)**2
Wb=np.zeros((len(P),len(names)))
for k in range(8):
    for j in range(4): np.add.at(Wb,(np.arange(len(P)),J[i[:,k],j]), wd[:,k]*W[i[:,k],j])
top=np.argsort(-Wb,1)[:,:4]; Wt=np.take_along_axis(Wb,top,1); Wt/=Wt.sum(1,keepdims=True)
# shading: panels faced outward, normals smooth across seams
Fo=Fh.copy(); NRM=trimesh.Trimesh(P,Fo,process=False).vertex_normals   # keep the file's own winding; each panel shades on its own
n=write_skinned(f'/home/claude/maka-repo/public/models/{G}-made.glb', P, Fo, top.astype(np.uint16), Wt.astype(np.float32), H, names, parents, UV=UV, name=G, extra={'NORMAL':NRM.astype(np.float32)}, ibm=IBM)
print('saved', n//1024,'KB')
