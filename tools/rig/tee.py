# Make a tee from the mannequin's own body: cut the torso + upper arms out of the body surface, inflate it,
# let the fabric bridge the hollows, hang it straight down from the chest (oversized), extend the hem,
# then fold the edges back for thickness. Every tee point keeps the skin weights of the body point it came from.
import sys; sys.path.insert(0,'/tmp/rig'); sys.path.insert(0,'/tmp/sim')
import numpy as np, trimesh, scipy.sparse as sp
from scipy.spatial import cKDTree
from glbw import write_skinned
from fit2 import body_field
R=np.load('/tmp/rig/rig.npz'); V=R['V'].astype(float); F=R['F']; J=R['J']; W=R['W']; H=R['H']; names=list(R['names']); parents=list(R['parents'])
STYLE=sys.argv[1] if len(sys.argv)>1 else 'oversized'
P=dict(oversized=dict(ease=0.02, hem=0.95, sleeve=0.30, sleeve_ease=0.022, hang=0.45),
       regular=dict(ease=0.012, hem=1.00, sleeve=0.20, sleeve_ease=0.016, hang=0.5))[STYLE]
x,y,z=V[:,0],V[:,1],V[:,2]
body=trimesh.Trimesh(V,F,process=False); BN=body.vertex_normals
# --- which body points does the tee cover?
arm=((y<1.36)&(y>0.7)&(np.abs(x)>0.205))|((y>=1.36)&(np.abs(x)>0.17))
def along_arm(i):
    s=np.sign(x[i]); a=np.array([s*0.19,1.46,-0.035]); b=np.array([s*0.26,1.17,-0.07]); d=(b-a)/np.linalg.norm(b-a)
    return (V[i]-a)@d
t_arm=np.zeros(len(V)); ai=np.where(arm)[0]; t_arm[ai]=np.array([along_arm(i) for i in ai])
# crew neck: lower at the front
nz=V[:,2]+0.03; ang=np.arctan2(x, nz)              # 0 = front
neckY=1.598-0.042*np.clip(np.cos(ang),0,1)**1.5-0.008*np.abs(np.sin(ang))
neckdist=np.hypot(x, nz)
torso=(~arm)&(y>=1.0)&(y<neckY)
sleeve=arm&(t_arm<P['sleeve'])&(y>1.0)
keep=torso|sleeve
fk=keep[F].all(1); Fs=F[fk]
used=np.unique(Fs); remap=-np.ones(len(V),int); remap[used]=np.arange(len(used))
G=V[used].copy(); Gf=remap[Fs]; GJ=J[used]; GW=W[used]; isS=sleeve[used]; GN=BN[used]
print('cut', len(G),'verts', len(Gf),'faces')
# keep only the largest connected piece (drops stray bits)
gm=trimesh.Trimesh(G,Gf,process=False); comps=trimesh.graph.connected_components(gm.face_adjacency, nodes=np.arange(len(Gf)), min_len=1)
big=max(comps,key=len); Gf=Gf[np.sort(big)]
# --- inflate, then let the fabric bridge hollows while staying outside the body
field=body_field(V,F,600000); tree,pts,nrm=field
# the pants count as part of the body here, so the tee drapes over them instead of through them
import os
if os.path.exists('/home/claude/maka-repo/public/models/pants-made.glb') and STYLE!='bare':
    lay=trimesh.load('/home/claude/maka-repo/public/models/pants-made.glb', force='mesh', process=False)
    ps,fi=trimesh.sample.sample_surface(lay, 200000); pn=lay.face_normals[fi]
    d_,i_=tree.query(ps); flip=np.einsum('ij,ij->i',pn,nrm[i_])<0; pn[flip]*=-1
    keepp=ps[:,1]>0.88
    pts=np.vstack([pts,ps[keepp]]); nrm=np.vstack([nrm,pn[keepp]]); tree=cKDTree(pts)
G=G+GN*np.where(isS,P['sleeve_ease'],P['ease'])[:,None]
m=trimesh.Trimesh(G,Gf,process=False)
A=m.edges_sparse.astype(float); deg=np.asarray(A.sum(1)).ravel(); deg[deg==0]=1; L=sp.diags(1/deg)@A
bnd=np.zeros(len(G),bool); 
eu,ec=np.unique(np.sort(m.edges,axis=1),axis=0,return_counts=True); bnd[eu[ec==1].ravel()]=True
gap=np.where(isS,P['sleeve_ease']*0.6,P['ease']*0.6)
for it in range(40):
    S=L@G; G=np.where(bnd[:,None], 0.8*G+0.2*np.c_[S[:,0],G[:,1],S[:,2]], 0.45*G+0.55*S)
    d,i=tree.query(G); s=np.einsum('ij,ij->i',G-pts[i],nrm[i]); hit=s<gap; G[hit]+=(gap-s)[hit][:,None]*nrm[i][hit]
# --- oversized hang: below the chest, fabric falls straight from the widest point above it
tor=~isS; cz=-0.01; HANG_TOP=1.32 if STYLE=='oversized' else 1.25
th=np.arctan2(G[:,0],G[:,2]-cz); r=np.hypot(G[:,0],G[:,2]-cz); NB=96; b=((th+np.pi)/(2*np.pi)*NB).astype(int)%NB
for k in range(NB):
    sel=np.where(tor&(b==k)&(G[:,1]<HANG_TOP))[0]
    if not len(sel): continue
    o=sel[np.argsort(-G[sel,1])]; rmax=np.maximum.accumulate(r[o])
    newr=r[o]+(rmax-r[o])*P['hang']
    G[o,0]=np.sin(th[o])*newr; G[o,2]=cz+np.cos(th[o])*newr
for it in range(8):
    S=L@G; G=np.where(bnd[:,None],G,0.6*G+0.4*S)
    d,i=tree.query(G); s=np.einsum('ij,ij->i',G-pts[i],nrm[i]); hit=s<gap; G[hit]+=(gap-s)[hit][:,None]*nrm[i][hit]
m=trimesh.Trimesh(G,Gf,process=False)
# --- boundary loops: hem (lowest), neck (highest), 2 sleeve ends
def loops(mesh):
    e=np.sort(mesh.edges,axis=1); u,c=np.unique(e,axis=0,return_counts=True); be=u[c==1]
    from collections import defaultdict
    g=defaultdict(list)
    for a,b2 in be: g[a].append(b2); g[b2].append(a)
    seen=set(); out=[]
    for s0 in list(g):
        if s0 in seen: continue
        lp=[s0]; seen.add(s0); prev=None; cur=s0
        while True:
            nx=[n for n in g[cur] if n!=prev and n not in seen]
            if not nx: break
            prev,cur=cur,nx[0]; lp.append(cur); seen.add(cur)
        if len(lp)>8: out.append(np.array(lp))
    return out
LP=loops(m); LP.sort(key=lambda l:G[l,1].mean())
# clean, smooth edges: hem level, sleeve ends flat across the arm, neckline a smooth curve
for li,l in enumerate(LP):
    for it in range(60):
        G[l]=0.5*G[l]+0.25*(np.roll(G[l],1,0)+np.roll(G[l],-1,0))
    if li==0: G[l,1]=G[l,1].mean()
    elif li in (1,2):
        c0=G[l].mean(0); u,sv,vt=np.linalg.svd(G[l]-c0); nrm0=vt[2]; G[l]-=np.outer((G[l]-c0)@nrm0,nrm0)
# blend the area next to each edge so the edge cleanup doesn't leave a step
ring=np.zeros(len(G),bool); ring[np.concatenate(LP)]=True
near=np.asarray((A@ring.astype(float))>0).ravel()&~ring
for it in range(6):
    S=L@G; G[near]=0.5*G[near]+0.5*S[near]
m=trimesh.Trimesh(G,Gf,process=False)
hem=LP[0]; print('loops',[ (len(l), round(G[l,1].mean(),2)) for l in LP])
Vn=list(G); Fn=list(Gf); Jn=list(GJ); Wn=list(GW)
def extrude(loop, newpos, wsrc=None):
    base=len(Vn); n=len(loop)
    for k,i in enumerate(loop): Vn.append(newpos[k]); Jn.append(GJ[i] if wsrc is None else wsrc[0][k]); Wn.append(GW[i] if wsrc is None else wsrc[1][k])
    # orient faces to match neighbouring winding: decide later by normal check
    for k in range(n):
        a,b=loop[k],loop[(k+1)%n]; c,d=base+k,base+(k+1)%n
        Fn.append([a,b,d]); Fn.append([a,d,c])
    return np.arange(base,base+n)
# hem: extend straight down to the hem line in a few rings
cur=hem; steps=4; y0=G[hem,1]; hw=(GJ[hem],GW[hem])
for s_ in range(1,steps+1):
    pos=G[hem].copy(); pos[:,1]=y0+(P['hem']-y0)*s_/steps
    cur=extrude(cur, pos, hw)          # each ring takes the skin weights of the hem point above it
# rib neckband: the neckline rises 1.8 cm and leans in to sit against the neck
nk=LP[-1]; c0=G[nk].mean(0)
band=G[nk].copy(); dirn=band-c0; dirn[:,1]=0; dirn/=np.linalg.norm(dirn,axis=1,keepdims=True)+1e-9
def onneck(q, off):
    d_,i_=tree.query(q); return pts[i_]+nrm[i_]*off
up=np.array([0,1.0,0])
b1=onneck(band+up*0.006-dirn*0.012, 0.007)+dirn*0.0015
b2=onneck(band+up*0.012-dirn*0.022, 0.007)
b3=b2-dirn*0.0035+up*0.0008          # rounded top edge (thickness), no fold-under
def smoothloop(q, it=80):
    for _ in range(it): q=0.5*q+0.25*(np.roll(q,1,0)+np.roll(q,-1,0))
    return q
b1,b2,b3=smoothloop(b1),smoothloop(b2),smoothloop(b3)
ww=(GJ[nk],GW[nk])
r1=extrude(nk,b1,ww); r2=extrude(r1,b2,ww); r3=extrude(r2,b3,ww)
# fold the edges back a little so they show thickness (hem and sleeve ends)
for l in [cur]+[LP[1],LP[2]]:
    pts_=np.array([Vn[i] for i in l]); cc=pts_.mean(0); dd=pts_-cc; dd[:,1]*=0 if l is cur else 1
    dd/=np.linalg.norm(dd,axis=1,keepdims=True)+1e-9
    lip=pts_-dd*0.006+(np.array([0,0.012,0]) if l is cur else 0)
    ww=(np.array([Jn[i] for i in l]),np.array([Wn[i] for i in l]))
    extrude(l, lip, ww)
nb=len(Vn)
Vn=np.array(Vn); Fn=np.array(Fn); Jn=np.array(Jn); Wn=np.array(Wn)
isBand=np.zeros(len(Vn),bool); isBand[r1]=True; isBand[r2]=True; isBand[r3]=True
NECK=np.array(nk); CUFFS=[np.array(LP[1]),np.array(LP[2])]
mm=trimesh.Trimesh(Vn,Fn,process=False); trimesh.repair.fix_winding(mm); Fn=mm.faces
# fix overall orientation: normals should point away from the body
d,i=tree.query(Vn); out_=np.mean(np.einsum('ij,ij->i',mm.vertex_normals,nrm[i]))
if out_<0: Fn=Fn[:,::-1]
print('outward check', round(out_,3))
# --- creases: drape folds toward the hem, drag lines from the armpits, soft rings on the sleeves
mm=trimesh.Trimesh(Vn,Fn,process=False)
sub_v, sub_f, attrs = trimesh.remesh.subdivide(Vn, Fn, vertex_attributes={'J':Jn.astype(float),'W':Wn,'band':isBand.astype(float)})
# joints can't be averaged: give each new point the joints/weights of the nearest original point
nn=cKDTree(Vn).query(sub_v)[1]; Jn=Jn[nn]; Wn=Wn[nn]; isBand=isBand[nn]
Vn,Fn=sub_v,sub_f
mm=trimesh.Trimesh(Vn,Fn,process=False); Nn=mm.vertex_normals
d_,i_=tree.query(Vn); 
if np.mean(np.einsum('ij,ij->i',Nn,nrm[i_]))<0: Nn=-Nn
X,Y,Z=Vn[:,0],Vn[:,1],Vn[:,2]
th=np.arctan2(X,Z+0.01)
def sst(a,b,v): t=np.clip((v-a)/(b-a),0,1); return t*t*(3-2*t)
isSl=np.abs(X)>0.2
# 1) drape: soft vertical folds, stronger toward the hem
f=0.006*sst(1.18,0.98,Y)*(0.6*np.sin(6*th+1.3)+0.4*np.sin(10*th+0.4))*(~isSl)
# 2) drag lines from each armpit, angled down toward the middle
for sgn in (1,-1):
    A=np.array([sgn*0.17,1.34,-0.01]); rel=Vn-A
    u=np.array([-sgn*0.75,-0.66,0]); u/=np.linalg.norm(u); perp=np.array([0.66*-sgn*-1,-0.75,0])*0+np.array([0.66,0.75*sgn*-1,0])*sgn
    along=rel@u; acr=rel@np.array([u[1],-u[0],0])
    g=np.exp(-(along/0.09)**2)*np.exp(-(acr/0.07)**2)*(along>0)*(~isSl)
    f+=0.004*g*np.sin(acr/0.04*2*np.pi)
# 3) sleeves: soft rings that fade out toward the cuff
for sgn in (1,-1):
    a=np.array([sgn*0.19,1.46,-0.035]); b=np.array([sgn*0.26,1.17,-0.07]); dvec=(b-a)/np.linalg.norm(b-a)
    t=(Vn-a)@dvec; sel=(np.sign(X)==sgn)&isSl
    f+=0.0018*sel*np.sin(t/0.07*2*np.pi+1.6*np.sin(th*2+t*9))*sst(0.30,0.10,t)
# keep edges and band clean
edge=np.zeros(len(Vn),bool); e2=np.sort(mm.edges,axis=1); u2,c2=np.unique(e2,axis=0,return_counts=True); edge[u2[c2==1].ravel()]=True
A2=mm.edges_sparse.astype(float); near=edge.astype(float)
for _ in range(4): near=np.maximum(near,(A2@near>0).astype(float)*0.75*near.max())
f*=(1-np.clip(near,0,1))*(~isBand)
Vn=Vn+Nn*f[:,None]
# never into the body
d_,i_=tree.query(Vn); s_=np.einsum('ij,ij->i',Vn-pts[i_],nrm[i_]); hit=s_<0.006; Vn[hit]+=(0.006-s_[hit])[:,None]*nrm[i_][hit]
# UVs: cylinder around the body for the torso, around each arm for sleeves
# which points are sleeve: ask the body underneath
bi=cKDTree(V).query(Vn)[1]; sl=arm[bi]&~isBand
# UVs in metres so the knit is the same size everywhere: around the body / around each arm
th=np.arctan2(Vn[:,0],Vn[:,2]+0.01); UV=np.c_[th*0.17, Vn[:,1]]
ext=np.zeros(len(Vn))
for sgn in (1,-1):
    a=np.array([sgn*0.19,1.46,-0.035]); b=np.array([sgn*0.26,1.17,-0.07]); d=(b-a)/np.linalg.norm(b-a)
    sel=sl&(np.sign(Vn[:,0])==sgn); rel=Vn[sel]-a; t=rel@d
    e1=np.cross(d,[0,0,1.0]); e1/=np.linalg.norm(e1); e2=np.cross(d,e1)
    ang=np.arctan2(rel@e2, rel@e1); UV[sel]=np.c_[ang*0.07+sgn*3, t]
UV[isBand]=np.c_[th[isBand]*0.17, 10+Vn[isBand,1]]
# seam distances (metres) for stitching: hem, cuff, neck seam, shoulder seam
BIG=1.0
dHem=np.where(sl|isBand, BIG, Vn[:,1]-P['hem'])
dCuff=np.full(len(Vn),BIG)
for cf in CUFFS:
    cp=Vn[cf]; c0=cp.mean(0); u_,s_,vt=np.linalg.svd(cp-c0); n0=vt[2]
    if (np.array([0,1.45,0])-c0)@n0<0: n0=-n0
    sel=sl&(np.sign(Vn[:,0])==np.sign(c0[0])); dCuff[sel]=(Vn[sel]-c0)@n0
def densify(loop):
    q=Vn[loop]; r=np.roll(q,-1,0); return np.vstack([q+(r-q)*k/6 for k in range(6)])
dNeck=cKDTree(densify(NECK)).query(Vn)[0]; dNeck[isBand]*=-1
e_=mm.edges_unique if False else trimesh.Trimesh(Vn,Fn,process=False).edges_unique
diff=e_[sl[e_[:,0]]!=sl[e_[:,1]]]
sp_=0.5*(Vn[diff[:,0]]+Vn[diff[:,1]]); sp_=sp_[sp_[:,1]>1.25] if len(sp_) else sp_
dSh=cKDTree(sp_).query(Vn)[0] if len(sp_) else np.full(len(Vn),BIG)
dSh[isBand]=BIG
SEAM=np.c_[dHem,dCuff,dNeck,dSh].astype(np.float32)
n=write_skinned(f'/home/claude/maka-repo/public/models/tee-{STYLE}-made.glb', Vn, Fn, Jn, Wn, H, names, parents, UV=UV, name=f'tee_{STYLE}', extra={'_SEAM':SEAM})
print('saved', n//1024,'KB', len(Vn),'verts')
