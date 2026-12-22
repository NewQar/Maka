# Shared tools for making garments from the mannequin's own body surface.
import sys; sys.path.insert(0,'/tmp/rig'); sys.path.insert(0,'/tmp/sim')
import numpy as np, trimesh, scipy.sparse as sp
from scipy.spatial import cKDTree
from collections import defaultdict
try: from fit2 import body_field
except ImportError:   # helper from an older session: dense points on the body, with their normals
    def body_field(V,F,n):
        m=trimesh.Trimesh(V,F,process=False); p,f=trimesh.sample.sample_surface(m,n,seed=1); return cKDTree(p),p,m.face_normals[f]
import os; R=np.load(os.environ.get('RIG','/tmp/rig/rig.npz')); V=R['V'].astype(float); F=R['F']; J=R['J']; W=R['W']; H=R['H']; names=list(R['names']); parents=list(R['parents'])
x,y,z=V[:,0],V[:,1],V[:,2]
BODY=trimesh.Trimesh(V,F,process=False); BN=BODY.vertex_normals
ARM=((y<1.36)&(y>0.7)&(np.abs(x)>0.205))|((y>=1.36)&(np.abs(x)>0.17))
_field=None
def field():
    global _field
    if _field is None: _field=body_field(V,F,600000)
    return _field
def sst(a,b,v): t=np.clip((v-a)/(b-a),0,1); return t*t*(3-2*t)
class Cloth:
    def __init__(s, keep):
        fk=keep[F].all(1); Fs=F[fk]; used=np.unique(Fs); remap=-np.ones(len(V),int); remap[used]=np.arange(len(used))
        s.src=used; s.G=V[used].copy(); s.F=remap[Fs]; s.J=J[used]; s.W=W[used]; s.N=BN[used]
        m=trimesh.Trimesh(s.G,s.F,process=False)
        comps=trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(s.F)), min_len=1)
        s.F=s.F[np.sort(max(comps,key=len))]
        s._ops()
    def _ops(s):
        m=trimesh.Trimesh(s.G,s.F,process=False)
        A=m.edges_sparse.astype(float); deg=np.asarray(A.sum(1)).ravel(); deg[deg==0]=1; s.L=sp.diags(1/deg)@A; s.A=A
        eu,ec=np.unique(np.sort(m.edges,axis=1),axis=0,return_counts=True); s.bnd=np.zeros(len(s.G),bool); s.bnd[eu[ec==1].ravel()]=True
    def collide(s, gap):
        tree,pts,nrm=field(); d,i=tree.query(s.G); sd=np.einsum('ij,ij->i',s.G-pts[i],nrm[i])
        g=np.broadcast_to(gap,(len(s.G),)); hit=(sd<g)&(d<0.08)
        s.G[hit]+=(g[hit]-sd[hit])[:,None]*nrm[i][hit]
    def inflate(s, ease, its=40, keep_y=True):
        s.G=s.G+s.N*np.broadcast_to(ease,(len(s.G),))[:,None]; gap=np.broadcast_to(ease,(len(s.G),))*0.6
        for _ in range(its):
            S=s.L@s.G
            s.G=np.where(s.bnd[:,None], 0.8*s.G+0.2*np.c_[S[:,0],s.G[:,1],S[:,2]], 0.45*s.G+0.55*S)
            s.collide(gap)
        s.gap=gap
    def relax(s, its=8, w=0.4):
        for _ in range(its):
            S=s.L@s.G; s.G=np.where(s.bnd[:,None],s.G,(1-w)*s.G+w*S); s.collide(s.gap)
    def hang(s, sel, cx, cz, top, amount, nb=96):
        G=s.G; th=np.arctan2(G[:,0]-cx,G[:,2]-cz); r=np.hypot(G[:,0]-cx,G[:,2]-cz); b=((th+np.pi)/(2*np.pi)*nb).astype(int)%nb
        for k in range(nb):
            ii=np.where(sel&(b==k)&(G[:,1]<top))[0]
            if not len(ii): continue
            o=ii[np.argsort(-G[ii,1])]; rmax=np.maximum.accumulate(r[o]); nr=r[o]+(rmax-r[o])*amount
            G[o,0]=cx+np.sin(th[o])*nr; G[o,2]=cz+np.cos(th[o])*nr
    def loops(s):
        m=trimesh.Trimesh(s.G,s.F,process=False)
        e=np.sort(m.edges,axis=1); u,c=np.unique(e,axis=0,return_counts=True); be=u[c==1]
        g=defaultdict(list)
        for a,b in be: g[a].append(b); g[b].append(a)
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
    def clean_loop(s, l, flat=None, plane=False, its=60):
        G=s.G
        for _ in range(its): G[l]=0.5*G[l]+0.25*(np.roll(G[l],1,0)+np.roll(G[l],-1,0))
        if flat is not None: G[l,1]=flat if flat!='mean' else G[l,1].mean()
        if plane:
            c0=G[l].mean(0); _,_,vt=np.linalg.svd(G[l]-c0); n=vt[2]; G[l]-=np.outer((G[l]-c0)@n,n)
    def blend_near(s, idx, its=6):
        ring=np.zeros(len(s.G),bool); ring[idx]=True; near=np.asarray(s.A@ring.astype(float)>0).ravel()&~ring
        for _ in range(its): S=s.L@s.G; s.G[near]=0.5*s.G[near]+0.5*S[near]
    # building outside the cut: rings appended to a loop
    def start_build(s):
        s.Vn=list(s.G); s.Fn=[list(f) for f in s.F]; s.Jn=list(s.J); s.Wn=list(s.W); s.tag=[0]*len(s.G)
    def extrude(s, loop, newpos, src=None, tag=0):
        base=len(s.Vn); n=len(loop); src=loop if src is None else src
        for k,i in enumerate(loop):
            s.Vn.append(newpos[k]); s.Jn.append(s.Jn[src[k]]); s.Wn.append(s.Wn[src[k]]); s.tag.append(tag)
        for k in range(n):
            a,b=loop[k],loop[(k+1)%n]; c,d=base+k,base+(k+1)%n; s.Fn+= [[a,b,d],[a,d,c]]
        return np.arange(base,base+n)
    def finish(s, sub=True):
        Vn=np.array(s.Vn); Fn=np.array(s.Fn); Jn=np.array(s.Jn); Wn=np.array(s.Wn); tag=np.array(s.tag)
        mm=trimesh.Trimesh(Vn,Fn,process=False); trimesh.repair.fix_winding(mm); Fn=mm.faces
        if sub:
            nv=len(Vn); Vn,Fn=trimesh.remesh.subdivide(Vn,Fn)
            nn=np.r_[np.arange(nv), cKDTree(Vn[:nv]).query(Vn[nv:])[1]]; Jn=Jn[nn]; Wn=Wn[nn]; tag=tag[nn]
        tree,pts,nrm=field(); mm=trimesh.Trimesh(Vn,Fn,process=False); N=mm.vertex_normals
        d,i=tree.query(Vn); near=d<0.1
        if np.mean(np.einsum('ij,ij->i',N[near],nrm[i][near]))<0: Fn=Fn[:,::-1]; N=-N
        s.Vn,s.Fn,s.Jn,s.Wn,s.tag,s.Nn=Vn,Fn,Jn,Wn,tag,N
    def push_out(s, gap=0.005):
        tree,pts,nrm=field(); d,i=tree.query(s.Vn); sd=np.einsum('ij,ij->i',s.Vn-pts[i],nrm[i]); hit=(sd<gap)&(d<0.08)
        s.Vn[hit]+=(gap-sd[hit])[:,None]*nrm[i][hit]
    def edge_mask(s, rings=4):
        mm=trimesh.Trimesh(s.Vn,s.Fn,process=False); e=np.sort(mm.edges,axis=1); u,c=np.unique(e,axis=0,return_counts=True)
        m=np.zeros(len(s.Vn)); m[u[c==1].ravel()]=1; A=mm.edges_sparse.astype(float)
        for _ in range(rings): m=np.maximum(m,np.asarray(A@m>0).astype(float)*0.8*(m.max()))
        return np.clip(m,0,1)
def smoothloop(q, it=80):
    for _ in range(it): q=0.5*q+0.25*(np.roll(q,1,0)+np.roll(q,-1,0))
    return q
def onbody(q, off):
    tree,pts,nrm=field(); d,i=tree.query(q); return pts[i]+nrm[i]*off
def over_layer(Vn, Fn=None, path='/home/claude/maka-repo/public/models/pants-made.glb', gap=0.008, reach=0.06):
    """Push a top outward, smoothly, wherever it would sit inside (or too close to) the garment underneath."""
    lay=trimesh.load(path, force='mesh', process=False); LV=lay.vertices; LN=lay.vertex_normals
    tree,pts,nrm=field(); d,i=tree.query(LV)
    if np.mean(np.einsum('ij,ij->i',LN,nrm[i]))<0: LN=-LN
    t=cKDTree(LV); Vn=Vn.copy()
    m=trimesh.Trimesh(Vn,Fn,process=False); A=m.edges_sparse.astype(float); deg=np.maximum(np.asarray(A.sum(1)).ravel(),1)
    TN=m.vertex_normals; d,i=tree.query(Vn)
    if np.mean(np.einsum('ij,ij->i',TN,nrm[i]))<0: TN=-TN
    for _ in range(4):
        d,i=t.query(Vn); sd=np.einsum('ij,ij->i',Vn-LV[i],LN[i]); need=np.where((d<reach)&(sd<gap), gap-sd, 0.0)
        for _ in range(12): need=np.maximum(need, (A@need)/deg*0.92)        # spread so the push is a smooth bulge
        for _ in range(6): need=0.5*need+0.5*(A@need)/deg
        Vn+=TN*need[:,None]
    d,i=t.query(Vn); sd=np.einsum('ij,ij->i',Vn-LV[i],LN[i]); print('still under lower layer:', int(((d<reach)&(sd<0.002)).sum()))
    return Vn
def folds(P, specs, seed=3):
    """Irregular fabric folds: each fold is a soft ridge (or valley) along a 3D line segment.
    specs: list of (start, end, width, amplitude). Returns a displacement amount per point."""
    out=np.zeros(len(P))
    for a,b,w,amp in specs:
        a=np.asarray(a,float); b=np.asarray(b,float); ab=b-a; L=np.linalg.norm(ab); d=ab/L
        t=np.clip((P-a)@d,0,L); q=a+np.outer(t,d); r=np.linalg.norm(P-q,axis=1)
        along=np.clip(np.sin(np.pi*t/L),0,1)**0.7                      # fold fades at both ends
        out+=amp*np.exp(-(r/w)**2)*along
    return out
def random_folds(n, region, dir_mean, dir_jitter, length, width, amp, seed):
    rng=np.random.default_rng(seed); specs=[]
    for _ in range(n):
        c=np.array([rng.uniform(*region[0]),rng.uniform(*region[1]),rng.uniform(*region[2])])
        ang=dir_mean+rng.normal(0,dir_jitter); L=rng.uniform(*length)
        d=np.array([np.sin(ang),-np.cos(ang),0.0])
        specs.append((c-d*L/2,c+d*L/2,rng.uniform(*width),amp*rng.choice([-1,1])*rng.uniform(0.6,1.0)))
    return specs
