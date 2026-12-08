# Fit v2: accurate body collision (dense surface samples), seams stitched, gentle relax.
import numpy as np, trimesh
from scipy.spatial import cKDTree
def body_field(body_v, body_f, n=900000):
    b=trimesh.Trimesh(body_v, body_f, process=False)
    pts,fi=trimesh.sample.sample_surface_even(b, n) if False else trimesh.sample.sample_surface(b, n)
    return cKDTree(pts), pts, b.face_normals[fi]
def fit(P, F, field, iters=90, thick=0.009, grav=0.00012, seam=0.0025, pin=None, pinw=None, log=True):
    tree,pts,nrm=field
    m=trimesh.Trimesh(P,F,process=False)
    E=m.edges_unique
    pr=cKDTree(P).query_pairs(seam, output_type='ndarray')
    if len(pr): E=np.unique(np.sort(np.vstack([E,pr]),axis=1),axis=0)
    L0=np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1)
    adj=m.face_adjacency; ae=m.face_adjacency_edges; fa=F[adj[:,0]]; fb=F[adj[:,1]]
    B=np.stack([fa.sum(1)-ae.sum(1), fb.sum(1)-ae.sum(1)],1); B0=np.linalg.norm(P[B[:,0]]-P[B[:,1]],axis=1)
    X=P.copy()
    deg=np.maximum(np.bincount(E.ravel(),minlength=len(X)),1).astype(float)[:,None]
    degB=np.maximum(np.bincount(B.ravel(),minlength=len(X)),1).astype(float)[:,None]
    def solve(C,R,d):
        a,b=C[:,0],C[:,1]; v=X[b]-X[a]; l=np.linalg.norm(v,axis=1)+1e-9
        corr=v*((l-R)/l)[:,None]*0.5; acc=np.zeros_like(X); np.add.at(acc,a,corr); np.add.at(acc,b,-corr); return acc/d
    def collide(th):
        d,i=tree.query(X); n=nrm[i]; s=np.einsum('ij,ij->i',X-pts[i],n)
        hit=(s<th)&(d<0.06); X[hit]+=(th-s[hit])[:,None]*n[hit]; return hit
    for it in range(iters):
        X[:,1]-=grav
        X+=solve(E,L0,deg)*1.5
        X+=solve(B,B0,degB)*0.5
        hit=collide(thick)
        if pin is not None: X[pin]=X[pin]*(1-pinw[:,None])+P[pin]*pinw[:,None]
        if log and it%30==0: print(it,'touching',int(hit.sum()),flush=True)
    for _ in range(6): collide(thick)          # final clean pass: nothing inside the body
    d,i=tree.query(X); s=np.einsum('ij,ij->i',X-pts[i],nrm[i]); print('inside after fit:',int(((s<0.002)&(d<0.06)).sum()))
    return X
def tuck_body(body_v, body_f, cloth_v, gap=0.007, maxd=0.008):
    # last safety: where the body would still touch the cloth, sink it a few millimetres (hidden under the cloth)
    b=trimesh.Trimesh(body_v, body_f, process=False); vn=b.vertex_normals
    ct=cKDTree(cloth_v); d,i=ct.query(body_v)
    s=np.einsum('ij,ij->i',cloth_v[i]-body_v,vn)
    need=np.where((d<0.03)&(s<gap), np.minimum(gap-s, maxd), 0.0)
    A=b.edges_sparse.astype(float); deg=np.maximum(np.asarray(A.sum(1)).ravel(),1)
    for _ in range(3): need=np.maximum(need,(A@need)/deg*0.7)
    print('body points tucked:', int((need>1e-4).sum()), 'max mm', round(need.max()*1000,1))
    return body_v-vn*need[:,None]
