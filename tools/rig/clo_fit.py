# Put the downloaded hoodie (made with arms out, slightly forward) on the rigged mannequin.
# It is skinned while the skeleton is posed like the hoodie, so when the arms go back down the sleeves follow.
import sys, json, struct; sys.path.insert(0,'/tmp/rig')
from gutil import *
from glbw import write_skinned
from scipy.spatial.transform import Rotation as Rot
import os
G=sys.argv[1]
CFG={
 'hoodie-clo-down': dict(src='/mnt/user-data/uploads/MAKA 3D Assets/Hoodie2/Hi_Hoodie.obj', abd=34, fwd=-12, scale=1.06, dz=0.03, dy=0.01, hood='down'),
 'hoodie-clo-up':   dict(src='/mnt/user-data/uploads/MAKA 3D Assets/Hoodie2/Hi_Hoodie.obj', abd=34, fwd=-12, scale=1.06, dz=0.03, dy=0.01, hood='up'),
 'tee-classic':     dict(src='/mnt/user-data/uploads/MAKA 3D Assets/Hi_T-shirt.obj', abd=34, fwd=-12, scale=1.06, dz=0.03, dy=0.0, hood=None),
 'hoodie-knit':     dict(src='/tmp/h3/hoodie3.obj', abd=0, fwd=-12, scale=[1.12,1.02,1.1], dz=-0.03, dy=0.0, hood=None, sleeve_fit=True, weld=3),
}[G]
HOOD=CFG['hood']
WELD=CFG.get('weld',4)
ABD, FWD = CFG['abd'], CFG['fwd']
# --- the hoodie, placed as before (it was made for a slightly bigger, arms-out body)
m=trimesh.load(CFG['src'], force='mesh', process=False)
parts=m.split(only_watertight=False)
def is_hood_up(p): b=p.bounds/1000; return b[1,1]>1.8
def is_hood_down(p): b=p.bounds/1000; return b[0,1]>1.45 and b[1,1]<1.7
keep=[p for p in parts if not (HOOD and (is_hood_down(p) if HOOD=='up' else is_hood_up(p)))]
# some files hold every panel twice (outside and inside of the fabric): keep only the outside copy
ctr=np.array([0,0,0.0]); out_=lambda p: np.linalg.norm(p.vertices[:,[0,2]]/1000-[0,0.01],axis=1).mean()
used=set(); dd=[]
for a_,p in enumerate(keep):
    if a_ in used: continue
    tw=next((b_ for b_ in range(a_+1,len(keep)) if b_ not in used and len(keep[b_].faces)==len(p.faces) and np.linalg.norm(keep[b_].bounds.mean(0)-p.bounds.mean(0))<15 and np.median(cKDTree(keep[b_].vertices).query(p.vertices[::7])[0])<4.0),None)
    used.add(a_)
    if tw is None: dd.append(p)
    else: used.add(tw); dd.append(p if out_(p)>=out_(keep[tw]) else keep[tw])
print('panels', len(keep), '->', len(dd)); keep=dd
sp_list=[p.vertices for p in keep if (p.bounds[0,0]/1000>0.06 or p.bounds[1,0]/1000<-0.06) and (p.bounds[1,0]-p.bounds[0,0])/1000<0.3]
sleeve_pts=np.vstack(sp_list) if sp_list else np.array([[9.0,9,9]])*1000
m=trimesh.util.concatenate(keep)
v=m.vertices/1000.; c=np.array([0,1.40,-0.018]); v=(v-c)*np.asarray(CFG['scale'])+c; v[:,2]+=CFG['dz']; v[:,1]+=CFG['dy']
uv=m.visual.uv if getattr(m.visual,'uv',None) is not None else np.zeros((len(v),2))
# slim it for phones, keeping seams
tmp=trimesh.Trimesh(v,m.faces,visual=trimesh.visual.TextureVisuals(uv=uv),process=False)
tmp.export(f'/tmp/rig/{G}_hd_in.obj')
import subprocess
subprocess.run(['npx','obj2gltf','-i',f'/tmp/rig/{G}_hd_in.obj','-o',f'/tmp/rig/{G}_hd_raw.glb'],check=True,capture_output=True,cwd='/tmp/m3d')
subprocess.run(['npx','gltfpack','-i',f'/tmp/rig/{G}_hd_raw.glb','-o',f'/tmp/rig/{G}_hd_s.glb','-si',__import__('os').environ.get('SI','0.4'),'-slb','-noq','-kv'],check=True,capture_output=True,cwd='/tmp/m3d')
s=trimesh.load(f'/tmp/rig/{G}_hd_s.glb',force='mesh',process=False); P=s.vertices.copy(); Fh=s.faces; UV=s.visual.uv
NRM0=s.vertex_normals.copy()
# sleeves narrower than this mannequin's arms: open each sleeve out around the arm (only where needed, smoothly)
if CFG.get('sleeve_fit'):
    for sgn in (1,-1):
        A0=np.array([sgn*0.19,1.46,-0.035]); B0=np.array([sgn*0.29,0.985,-0.012]); dvec=(B0-A0)/np.linalg.norm(B0-A0)
        am=ARM&(np.sign(x)==sgn)
        ta=(V[am]-A0)@dvec; ra=np.linalg.norm((V[am]-A0)-np.outer(ta,dvec),axis=1)
        bins=np.linspace(-0.05,0.55,61); armR=np.array([np.percentile(ra[(ta>=bins[k])&(ta<bins[k+1])],97) if ((ta>=bins[k])&(ta<bins[k+1])).sum()>5 else 0 for k in range(60)])
        rel=P-A0; t=rel@dvec; rad=rel-np.outer(t,dvec); r=np.linalg.norm(rad,axis=1)
        k=np.clip(((t+0.05)/0.01).astype(int),0,59); need=armR[k]+0.014
        sel=(np.sign(P[:,0])==sgn)&(t>0.02)&(t<0.52)&(r<0.12)&(np.abs(P[:,0])>0.15)
        grow=np.where(sel&(r<need), need-r, 0.0)
        ws=trimesh.Trimesh(P,Fh,process=False); As=ws.edges_sparse.astype(float); dgs=np.maximum(np.asarray(As.sum(1)).ravel(),1)
        for _ in range(3):
            g2=grow.copy()
            for _ in range(30): g2=0.5*g2+0.5*(As@g2)/dgs
            grow=np.maximum(grow,g2)
        P=P+rad/np.maximum(r,1e-6)[:,None]*(grow*sel)[:,None]
        print('sleeve opened', sgn, int((grow>0.001).sum()))
print('hoodie verts', len(P))
# --- pose the skeleton like the hoodie: upper arms out and a little forward
idx={n:i for i,n in enumerate(names)}
loc={}
for n in names:
    r=np.eye(3)
    if n=='upperR': r=Rot.from_euler('XYZ',[np.radians(FWD),0,np.radians(ABD)]).as_matrix()
    if n=='upperL': r=Rot.from_euler('XYZ',[np.radians(FWD),0,np.radians(-ABD)]).as_matrix()
    loc[n]=r
Wm={}
for n,pa in zip(names,parents):
    M=np.eye(4); M[:3,:3]=loc[n]; M[:3,3]=H[idx[n]]-(H[idx[pa]] if pa else 0)
    Wm[n]=(Wm[pa]@M) if pa else M
S=np.stack([Wm[n]@np.vstack([np.c_[np.eye(3),-H[idx[n]]],[0,0,0,1]]) for n in names])   # skin matrices
Vh=np.c_[V,np.ones(len(V))]
posed=np.zeros((len(V),3))
for k in range(4):
    Mk=S[J[:,k]]; posed+=W[:,k:k+1]*np.einsum('nij,nj->ni',Mk,Vh)[:,:3]
pb=trimesh.Trimesh(posed,F,process=False); pn=pb.vertex_normals
ptsS,fi=trimesh.sample.sample_surface(pb,600000); nrmS=pb.face_normals[fi]; treeS=cKDTree(ptsS)
# pants (rest pose, unaffected by arms) also count as body for the hem
lay=trimesh.load('/home/claude/maka-repo/public/models/pants-made.glb', force='mesh', process=False)
ps,fi=trimesh.sample.sample_surface(lay,200000); pnn=lay.face_normals[fi]; d_,i_=treeS.query(ps); pnn[np.einsum('ij,ij->i',pnn,nrmS[i_])<0]*=-1
k_=ps[:,1]>0.88; TP=np.vstack([ptsS,ps[k_]]); TN=np.vstack([nrmS,pnn[k_]]); tp=cKDTree(TP)

def broad_push(Xw, Aw, dgw, need_fn, its=4, smooth=80):
    """Inflate the cloth gently: the push is spread over a wide area so it never takes the body's shape."""
    cm=trimesh.Trimesh(Xw, wfaces[0], process=False); NN=cm.vertex_normals.copy()
    for _ in range(20): NN=0.5*NN+0.5*(Aw@NN)/dgw[:,None]
    NN/=np.linalg.norm(NN,axis=1,keepdims=True)+1e-9
    for it in range(its):
        need,dirs=need_fn(Xw)
        if it==0: print('  points to clear:', int((need>0).sum()))
        sgn=np.sign(np.einsum('ij,ij->i',NN,dirs)); sgn[sgn==0]=1
        m=need.copy()
        for _ in range(3):
            for _ in range(smooth): m=0.5*m+0.5*(Aw@m)/dgw
            m=np.maximum(m,need)
        Xw+=NN*(sgn*np.minimum(m,0.04))[:,None]
    return Xw
# --- smooth push off the posed body + pants
w=trimesh.Trimesh(P,Fh,process=False); w.merge_vertices(digits_vertex=WELD); _,mp=cKDTree(w.vertices).query(P)
X=w.vertices.copy(); A=w.edges_sparse.astype(float); deg=np.maximum(np.asarray(A.sum(1)).ravel(),1)
wfaces=[w.faces]
def need1(Xw):
    d,i=tp.query(Xw); sd=np.einsum('ij,ij->i',Xw-TP[i],TN[i]); return np.where((d<0.08)&(sd<0.006),0.006-sd,0.0), TN[i]
X=broad_push(X, A, deg, need1)
d,i=tp.query(X); sd=np.einsum('ij,ij->i',X-TP[i],TN[i]); print('inside after:', int(((d<0.08)&(sd<0)).sum()))
P=X[mp]
# --- skin weights from the posed body
d,i=cKDTree(posed).query(P,k=8); wd=1/np.maximum(d,1e-4)**2
Wb=np.zeros((len(P),len(names)))
for k in range(8):
    for j in range(4): np.add.at(Wb,(np.arange(len(P)),J[i[:,k],j]), wd[:,k]*W[i[:,k],j])
# body panels only follow the arm bones right at the armhole; sleeves follow them fully
sp_=(sleeve_pts/1000.-c)*np.asarray(CFG['scale'])+c+[0,CFG['dy'],CFG['dz']]
dsl=cKDTree(sp_).query(P)[0]
armk=np.maximum(np.clip(1-dsl/0.04,0,1), np.clip((np.abs(P[:,0])-0.22)/0.04,0,1))
armb=[k for k,n in enumerate(names) if n[:-1] in ('upper','fore','hand')]
Wb[:,armb]*=armk[:,None]
top=np.argsort(-Wb,1)[:,:4]; Wt=np.take_along_axis(Wb,top,1); Wt/=Wt.sum(1,keepdims=True)
# --- check the hoodie in the arms-down pose too, and push it off the body there (back of the shoulders)
IBM_=np.stack([np.linalg.inv(Wm[n]) for n in names])
Srest=np.stack([np.vstack([np.c_[np.eye(3),H[k]],[0,0,0,1]])@IBM_[k] for k in range(len(names))])
Mv=np.einsum('nk,nkij->nij', Wt, Srest[top])                       # blended skin matrix per vertex
Q=np.einsum('nij,nj->ni', Mv, np.c_[P,np.ones(len(P))])[:,:3]
tr,ptsR,nrmR=field()
TP2=np.vstack([ptsR,ps[k_]]); TN2=np.vstack([nrmR,TN[len(ptsS):]]); tp2=cKDTree(TP2)
w2=trimesh.Trimesh(Q,Fh,process=False); w2.merge_vertices(digits_vertex=WELD); _,mp2=cKDTree(w2.vertices).query(Q)
Y_=w2.vertices.copy(); Y0=Y_.copy(); A2=w2.edges_sparse.astype(float); dg2=np.maximum(np.asarray(A2.sum(1)).ravel(),1)
wfaces=[w2.faces]
def need2(Xw):
    d,i=tp2.query(Xw); sd=np.einsum('ij,ij->i',Xw-TP2[i],TN2[i]); return np.where((d<0.08)&(sd<0.005),0.005-sd,0.0), TN2[i]
print('arms-down:'); Y_=broad_push(Y_, A2, dg2, need2)
D=(Y_-Y0)[mp2]
P=P+np.einsum('nij,nj->ni', np.linalg.inv(Mv[:,:3,:3]), D)
# smooth normals across panel seams (welded), so shading has no dark smudges
# --- smooth the back: Taubin smoothing (no shrinking) on the back of the body, fading out at the edges
wb=trimesh.Trimesh(P,Fh,process=False); wb.merge_vertices(digits_vertex=3); _,mpb=cKDTree(wb.vertices).query(P)
Bv=wb.vertices.copy(); Ab=wb.edges_sparse.astype(float); dgb=np.maximum(np.asarray(Ab.sum(1)).ravel(),1)
bx,by,bz=Bv.T
mask=sst(-0.02,-0.07,bz)*sst(0.93,0.99,by)*sst(1.58,1.5,by)*sst(0.26,0.2,np.abs(bx))
mask=np.maximum(mask, 0.7*sst(-0.0,-0.05,bz)*sst(0.2,0.26,np.abs(bx))*sst(1.0,1.08,by))   # backs of the sleeves, lighter
for _ in range(60):
    for lam in (0.55,-0.58):
        L_=(Ab@Bv)/dgb[:,None]-Bv; Bv+=lam*mask[:,None]*L_
# keep it off the body (rest pose ~ bind pose on the back)
d,i=tr.query(Bv) if False else (None,None)
P=Bv[mpb]
print('back smoothed', int((mask>0.5).sum()))
# panels came with mixed winding: face each panel outward (away from the body) before averaging normals
Fo=Fh.copy(); fc=P[Fo].mean(1); fnm=np.cross(P[Fo[:,1]]-P[Fo[:,0]],P[Fo[:,2]]-P[Fo[:,0]])
d,i=cKDTree(posed).query(fc); flip=np.einsum('ij,ij->i',fnm,pn[i])<0; Fo[flip]=Fo[flip][:,::-1]; Fh=Fo
print('faces flipped outward:', int(flip.sum()))
wn=trimesh.Trimesh(P,Fh,process=False); wn.merge_vertices(digits_vertex=WELD); _,mpn=cKDTree(wn.vertices).query(P)
NRM=wn.vertex_normals[mpn]
# bind = the posed skeleton: inverse of each bone's posed world matrix
IBM=np.stack([np.linalg.inv(Wm[n]) for n in names])
out=f'/home/claude/maka-repo/public/models/{G}-made.glb'
n=write_skinned(out, P, Fh, top.astype(np.uint16), Wt.astype(np.float32), H, names, parents, UV=UV, name='hoodie_clo', extra={'NORMAL':NRM.astype(np.float32)}, ibm=IBM)
print('saved', n//1024,'KB')
