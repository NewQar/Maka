"""Shared fitting engine for thick tops. Idea: keep the CLO/Style3D file's own pressed shape, regrade it (G), pose the sleeves (P), then let a node network
(1 node about every 11 mm of cloth, springs along the cloth only) settle on the body; the smooth node motion carries the full-detail mesh."""
import numpy as np,sys,os,time
from numba import njit
from scipy.sparse import coo_matrix,csr_matrix
from scipy.spatial import cKDTree
sys.path.insert(0,'/home/claude/work/shared'); from makaglb import load_rig
W='/home/claude/work/layers/'
def vnorm(V,F):
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N=np.zeros_like(V)
    for k in range(3): np.add.at(N,F[:,k],n)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
def smooth(e0,e1,x): t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
def weld(P,F,tol=2e-6):
    _,f,i=np.unique(np.round(P/tol).astype(np.int64),axis=0,return_index=True,return_inverse=True); i=i.ravel(); return P[f],i[F],i
def csr(E,D,n):
    g=coo_matrix((np.r_[D,D],(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)).tocsr(); 
    # duplicates were summed: rebuild with min
    e=np.sort(E,1); o=np.lexsort((D,e[:,1],e[:,0])); e=e[o]; d=D[o]; k=np.r_[True,(np.diff(e,axis=0)!=0).any(1)]; e=e[k]; d=d[k]
    g=coo_matrix((np.r_[d,d],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr(); return g.indptr.astype(np.int64),g.indices.astype(np.int64),g.data
def edges(F): e=np.sort(np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); return np.unique(e,axis=0)
def links(V,F,N,C,tmax=.005,seam=.004,pairs=None):
    """extra graph edges: through the cloth's own thickness, and across seams between separate pieces. C = component per vertex"""
    t=cKDTree(V); L=[]
    pr=t.query_pairs(max(tmax,seam),output_type='ndarray'); i,j=pr.T; d=V[j]-V[i]; l=np.linalg.norm(d,axis=1)
    nn=(N[i]*N[j]).sum(1); thick=(C[i]==C[j])&(nn<-.4)&((d*N[i]).sum(1)<=1e-5)&((d*N[j]).sum(1)>=-1e-5)&(l<tmax)
    s=(C[i]!=C[j])&(l<seam)
    if pairs is not None: s&=pairs(V,C,i,j)
    m=thick|s; return pr[m],np.maximum(l[m],1e-4),s[m]
@njit(cache=True)
def _dij(ptr,idx,w,src,R,dist,stamp,heapn,heapd,out):
    # limited Dijkstra, returns count of settled vertices in out; dist must be inf on entry, restored by the caller via out
    n=0; hs=1; heapn[0]=src; heapd[0]=0.; dist[src]=0.; 
    while hs>0:
        u=heapn[0]; du=heapd[0]; hs-=1; heapn[0]=heapn[hs]; heapd[0]=heapd[hs]; k=0
        while True:
            c=2*k+1
            if c>=hs: break
            if c+1<hs and heapd[c+1]<heapd[c]: c+=1
            if heapd[c]<heapd[k]: heapd[c],heapd[k]=heapd[k],heapd[c]; heapn[c],heapn[k]=heapn[k],heapn[c]; k=c
            else: break
        if stamp[u]: continue
        stamp[u]=1; out[n]=u; n+=1
        for q in range(ptr[u],ptr[u+1]):
            v=idx[q]; nd=du+w[q]
            if nd<R and nd<dist[v]:
                if dist[v]==np.inf: pass
                dist[v]=nd; k=hs; heapn[k]=v; heapd[k]=nd; hs+=1
                while k>0 and heapd[(k-1)//2]>heapd[k]: p=(k-1)//2; heapd[p],heapd[k]=heapd[k],heapd[p]; heapn[p],heapn[k]=heapn[k],heapn[p]; k=p
    return n
@njit(cache=True)
def poisson(ptr,idx,w,order,h):
    n=len(ptr)-1; cov=np.zeros(n,np.uint8); dist=np.full(n,np.inf); st=np.zeros(n,np.uint8); hn=np.zeros(400000,np.int64); hd=np.zeros(400000); out=np.zeros(n,np.int64); S=[]
    for s in order:
        if cov[s]: continue
        S.append(s); m=_dij(ptr,idx,w,s,h,dist,st,hn,hd,out)
        for k in range(m): cov[out[k]]=1; dist[out[k]]=np.inf; st[out[k]]=0
    return np.array(S)
@njit(cache=True)
def near(ptr,idx,w,S,R,cap):
    """for every node s in S: settled vertices within R -> triples (node index, vertex, dist)"""
    n=len(ptr)-1; dist=np.full(n,np.inf); st=np.zeros(n,np.uint8); hn=np.zeros(400000,np.int64); hd=np.zeros(400000); out=np.zeros(n,np.int64)
    A=np.zeros(cap,np.int32); B=np.zeros(cap,np.int32); D=np.zeros(cap,np.float32); c=0
    for a in range(len(S)):
        m=_dij(ptr,idx,w,S[a],R,dist,st,hn,hd,out)
        for k in range(m):
            v=out[k]
            if c<cap: A[c]=a; B[c]=v; D[c]=dist[v]; c+=1
        for k in range(m): dist[out[k]]=np.inf; st[out[k]]=0
        # vertices pushed but never settled within R are always settled (R test on push)
    return A[:c],B[:c],D[:c]
class Net:
    def __init__(s,V,F,C,h=.011,seam=.004,tmax=.005,pairs=None,skip=None,seed=0):
        t=time.time(); s.V,s.F=V,F; N=vnorm(V,F); E=edges(F); d=np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1); L,l,sm=links(V,F,N,C,tmax,seam,pairs); s.L=L; s.Ls=sm
        ptr,idx,w=csr(np.vstack([E,L]),np.maximum(np.r_[d,l],1e-5),len(V)); s.g=(ptr,idx,w); order=np.random.RandomState(seed).permutation(len(V))
        if skip is not None: order=order[~skip[order]]
        s.S=poisson(ptr,idx,w,order,h); s.h=h
        A,B,D=near(ptr,idx,w,s.S,3.4*h,60_000_000); inv=np.full(len(V),-1); inv[s.S]=np.arange(len(s.S)); m=inv[B]>=0; a,b=A[m],inv[B[m]]; k=a<b; s.E=np.c_[a[k],b[k]].astype(np.int64); s.Ed=D[m][k]
        # embed weights: up to 8 nearest nodes along the cloth
        o=np.lexsort((D,B)); A,B,D=A[o],B[o],D[o]; st=np.r_[0,np.flatnonzero(np.diff(B))+1]; rk=np.arange(len(B))-np.repeat(st,np.diff(np.r_[st,len(B)])); m=rk<10; A,B,D,rk=A[m],B[m],D[m],rk[m]
        s.K=np.zeros((len(V),10),np.int64); s.Kw=np.zeros((len(V),10)); dm=np.zeros(len(V)); np.maximum.at(dm,B,D); s.K[B,rk]=A; s.Kw[B,rk]=(1-D/(dm[B]*1.05+1e-9))**2
        bad=s.Kw.sum(1)<=0
        if bad.any(): q,ii=cKDTree(V[s.S]).query(V[bad]); s.K[bad,0]=ii; s.Kw[bad,0]=1
        s.Kw/=s.Kw.sum(1,keepdims=True); print('net: verts',len(V),'nodes',len(s.S),'springs',len(s.E),'links thick',(~sm).sum(),'seam',sm.sum(),'orphans',bad.sum(),'%.1fs'%(time.time()-t),flush=True)
    def rot(s,g,x):
        """local rotation of each node between rest positions g and current x (polar decomposition over spring neighbours)"""
        n=len(g); M=np.zeros((n,3,3)); i,j=s.E.T; dg=g[j]-g[i]; dx=x[j]-x[i]; w=1/np.maximum((dg**2).sum(1),1e-8); O=(dx[:,:,None]*dg[:,None,:])*w[:,None,None]
        O=O.reshape(-1,9)
        for k in range(9): M.reshape(n,9)[:,k]=np.bincount(i,O[:,k],n)+np.bincount(j,O[:,k],n)
        U,S,Vt=np.linalg.svd(M); d=np.sign(np.linalg.det(U@Vt)); U[:,:,2]*=d[:,None]; return U@Vt
    def carry(s,Vg,g,x,it=0):
        """move the full-detail mesh Vg (graded) by the node motion g -> x"""
        R=s.rot(g,x)
        out=np.zeros_like(Vg)
        for k in range(s.K.shape[1]): q=s.K[:,k]; out+=s.Kw[:,k,None]*(x[q]+np.einsum('nij,nj->ni',R[q],Vg-g[q]))
        return out
    def lap(s,X,it,lam=.5,mask=None):
        """smooth a per-node field along the cloth"""
        i,j=s.E.T; w=np.maximum(1-s.Ed/(2.2*s.h),0); n=len(X); X=X.copy(); dg=np.bincount(i,w,n)+np.bincount(j,w,n)+1e-9; sh=X.reshape(n,-1)
        for _ in range(it):
            a=np.stack([np.bincount(i,w*sh[j,k],n)+np.bincount(j,w*sh[i,k],n) for k in range(sh.shape[1])],1)/dg[:,None]; sh=sh+lam*(a-sh) if mask is None else sh+lam*mask[:,None]*(a-sh)
        return sh.reshape(X.shape)
# ---------------------------------------------------------------- body distance field
def hull_body(fig):
    '''torso as thick cloth sees it: every level bridged (no cleavage, no spine groove, no crotch)'''
    r=load_rig(fig); V=r['V'].astype(float); W_=np.zeros((len(V),19)); np.add.at(W_,(np.arange(len(V))[:,None],r['J']),r['W']); nm=[str(n) for n in r['names']]; bad=[i for i,n in enumerate(nm) if n[:-1] in('upper','fore','hand') or n=='head']
    m=W_[:,bad].sum(1)<.25; P=V[m]; ys=np.arange(.80,(1.50 if fig=='tall' else 1.40),.01); th=np.linspace(-np.pi,np.pi,180,endpoint=False); R=[]; Cc=[]
    from scipy.spatial import ConvexHull
    from scipy.ndimage import gaussian_filter
    for y in ys:
        q=P[abs(P[:,1]-y)<.009][:,[0,2]]; q=np.vstack([q,q*[-1,1]]); hv=q[ConvexHull(q).vertices]; c=np.array([0,(q[:,1].min()+q[:,1].max())/2]); d=np.stack([np.sin(th),np.cos(th)],1); a=hv-c; b=np.roll(hv,-1,0)-c; r_=np.full(len(th),1e9)
        n=np.stack([(b-a)[:,1],-(b-a)[:,0]],1); n/=np.linalg.norm(n,axis=1,keepdims=True); k=(n*a).sum(1); n[k<0]*=-1; k=abs(k); dn=d@n.T; r_=np.where(dn>1e-6,k/np.maximum(dn,1e-6),1e9).min(1); R.append(r_); Cc.append(c[1])
    R=gaussian_filter(np.array(R),(1.2,1.5),mode=('nearest','wrap')); Cc=gaussian_filter(np.array(Cc),1.5,mode='nearest'); Q=R+Cc[:,None]*np.cos(th)
    for k in range(len(ys)-2,-1,-1): Q[k]=np.maximum(Q[k],Q[k+1]-.0028)   # cloth hangs from the bust and shoulder blades instead of hugging in under them
    R=gaussian_filter(Q-Cc[:,None]*np.cos(th),(1.5,0)); X=np.stack([R*np.sin(th),np.repeat(ys[:,None],len(th),1),Cc[:,None]+R*np.cos(th)],-1); n=len(th); m=len(ys); I=np.arange(m*n).reshape(m,n); a,b,c,d=I[:-1],np.roll(I,-1,1)[:-1],I[1:],np.roll(I,-1,1)[1:]
    F=np.vstack([np.stack([a,b,d],-1).reshape(-1,3),np.stack([a,d,c],-1).reshape(-1,3)]); return X.reshape(-1,3),F,ys,R,Cc
def sdf(fig,h=.006):
    '''distance to the real body joined with its bridged torso'''
    f=W+f'sdfh-{fig}.npz'
    if os.path.exists(f): d=np.load(f); return d['G'],d['o'],float(d['h'])
    G,o,h=sdf_raw(fig,h); _,_,ys,R,Cc=hull_body(fig); n=G.shape; x,y,z=[o[k]+h*np.arange(n[k]) for k in range(3)]; H=np.full(n,.2,np.float32); th=np.linspace(-np.pi,np.pi,181)
    for j in range(n[1]):
        if y[j]<ys[0] or y[j]>ys[-1]: continue
        k=(y[j]-ys[0])/(ys[1]-ys[0]); a=int(min(k,len(ys)-2)); k-=a; r=R[a]*(1-k)+R[a+1]*k; c=Cc[a]*(1-k)+Cc[a+1]*k; X,Z=np.meshgrid(x,z-c,indexing='ij'); H[:,j]=(np.hypot(X,Z)-np.interp(np.arctan2(X,Z),th,np.r_[r,r[0]]))*.93
    H=np.clip(H,-.2,.2); fade=np.clip((ys[-1]-y)/.05,0,1)*np.clip((y-ys[0])/.03,0,1); H=H+(1-fade)[None,:,None]*.03; G=np.minimum(G,H); np.savez(f,G=G,o=o,h=h); return G,o,h
def sdf2(fig):
    '''two fields: [0] for body cloth (torso; arms only above the armpit), [1] for sleeve cloth (arm; torso only above the armpit)'''
    f=W+f'sdf2-{fig}.npz'
    if os.path.exists(f): d=np.load(f); return d['G'],d['o'],float(d['h'])
    G,o,h=sdf_raw(fig); H,_,_=sdf(fig); r=load_rig(fig); V=r['V'].astype(float); nm=[str(n) for n in r['names']]; B=np.zeros((len(V),19)); np.add.at(B,(np.arange(len(V))[:,None],r['J']),r['W']); arm=B[:,[i for i,n in enumerate(nm) if n[:-1] in('upper','fore','hand')]].sum(1)>.5
    ta,tt=cKDTree(V[arm]),cKDTree(V[~arm]); n=G.shape; ax=[o[k]+h*np.arange(n[k]) for k in range(3)]; out=np.empty((2,)+n,np.float32); ya=1.265 if fig=='tall' else 1.195
    for i in range(n[0]):
        q=np.stack(np.meshgrid(ax[0][i:i+1],ax[1],ax[2],indexing='ij'),-1).reshape(-1,3); a=np.minimum(ta.query(q,distance_upper_bound=.2)[0],.2).reshape(n[1:]); t=np.minimum(tt.query(q,distance_upper_bound=.2)[0],.2).reshape(n[1:]); A=np.where(a<t,G[i],a); T=np.where(t<=a,G[i],t); hull=np.where(H[i]<G[i]-1e-6,H[i],.2); up=np.clip((ax[1]-ya)/.03,0,1)[:,None]
        out[0,i]=np.minimum(np.minimum(T,hull),np.minimum(A,.2)+(1-up)*.2); out[1,i]=np.minimum(A,np.minimum(T,hull)+(1-up)*.2)
    np.savez(f,G=out,o=o,h=h); return out,o,h
def sdf_raw(fig,h=.006):
    f=W+f'sdf-{fig}.npz'
    if os.path.exists(f): d=np.load(f); return d['G'],d['o'],float(d['h'])
    r=load_rig(fig); V,F=r['V'].astype(float),r['F'].astype(int); N=vnorm(V,F); P=np.vstack([V,V[F].mean(1)]+[(V[F[:,a]]+V[F[:,b]])/2 for a,b in((0,1),(1,2),(2,0))]); Q=np.vstack([N,N[F].mean(1)]+[(N[F[:,a]]+N[F[:,b]])/2 for a,b in((0,1),(1,2),(2,0))]); t=cKDTree(P)
    o=np.array([-.5,.6,-.35]); n=np.ceil(np.array([1.0,1.4,.75])/h).astype(int)+1; G=np.empty(n,np.float32); ax=[o[k]+h*np.arange(n[k]) for k in range(3)]
    for i in range(n[0]):
        q=np.stack(np.meshgrid(ax[0][i:i+1],ax[1],ax[2],indexing='ij'),-1).reshape(-1,3); d,j=t.query(q,k=4,distance_upper_bound=.2); j=np.minimum(j,len(P)-1); ww=1/np.maximum(np.where(np.isfinite(d),d,1),1e-4)**2; s=((q[:,None]-P[j])*Q[j]).sum(2); s=(s*ww).sum(1)/ww.sum(1); dd=np.where(np.isfinite(d[:,0]),d[:,0],.2); G[i]=(np.where(s<0,-1,1)*np.where(dd<.004,abs(s),dd)).reshape(n[1],n[2])
    np.savez(f,G=G,o=o,h=h); return G,o,h
@njit(cache=True)
def samp(G,o,h,x,y,z):
    a=(x-o[0])/h; b=(y-o[1])/h; c=(z-o[2])/h; i=int(a); j=int(b); k=int(c)
    if i<0 or j<0 or k<0 or i>=G.shape[0]-1 or j>=G.shape[1]-1 or k>=G.shape[2]-1: return .2
    a-=i; b-=j; c-=k; r=0.
    for p in range(2):
        for q in range(2):
            for s in range(2): r+=G[i+p,j+q,k+s]*(a if p else 1-a)*(b if q else 1-b)*(c if s else 1-c)
    return r
@njit(cache=True)
def sdq(G,o,h,X):
    r=np.empty(len(X))
    for i in range(len(X)): r[i]=samp(G,o,h,X[i,0],X[i,1],X[i,2])
    return r
@njit(cache=True)
def push(G4,fld,o,h,x,off,fr,xo):
    e=h*.7
    for i in range(len(x)):
        G=G4[fld[i]]
        d=samp(G,o,h,x[i,0],x[i,1],x[i,2])
        if d<off[i]:
            gx=samp(G,o,h,x[i,0]+e,x[i,1],x[i,2])-samp(G,o,h,x[i,0]-e,x[i,1],x[i,2]); gy=samp(G,o,h,x[i,0],x[i,1]+e,x[i,2])-samp(G,o,h,x[i,0],x[i,1]-e,x[i,2]); gz=samp(G,o,h,x[i,0],x[i,1],x[i,2]+e)-samp(G,o,h,x[i,0],x[i,1],x[i,2]-e)
            l=(gx*gx+gy*gy+gz*gz)**.5+1e-9; m=min(off[i]-d,.004); x[i,0]+=gx/l*m; x[i,1]+=gy/l*m; x[i,2]+=gz/l*m
            if fr>0:
                for k in range(3): x[i,k]+=(xo[i,k]-x[i,k])*fr
@njit(cache=True)
def pairs_(x,rad,rest,rp,ri,cell):
    n=len(x); M=200003; head=np.full(M,-1,np.int64); nx=np.full(n,-1,np.int64); c=np.floor(x/cell).astype(np.int64)
    for i in range(n): k=(c[i,0]*73856093^c[i,1]*19349663^c[i,2]*83492791)%M; nx[i]=head[k]; head[k]=i
    A=[];B=[];R=[]
    for i in range(n):
        for a in range(-1,2):
            for b in range(-1,2):
                for d in range(-1,2):
                    p,q,r=c[i,0]+a,c[i,1]+b,c[i,2]+d; j=head[(p*73856093^q*19349663^r*83492791)%M]
                    while j>=0:
                        if j>i and c[j,0]==p and c[j,1]==q and c[j,2]==r:
                            l2=(x[i,0]-x[j,0])**2+(x[i,1]-x[j,1])**2+(x[i,2]-x[j,2])**2; rr=rad[i]+rad[j]
                            if l2<(rr*1.35)**2:
                                ok=True
                                for z in range(rp[i],rp[i+1]):
                                    if ri[z]==j: ok=False; break
                                if ok:
                                    g=((rest[i,0]-rest[j,0])**2+(rest[i,1]-rest[j,1])**2+(rest[i,2]-rest[j,2])**2)**.5
                                    A.append(i);B.append(j);R.append(min(rr,g))
                        j=nx[j]
    return np.array(A,np.int64),np.array(B,np.int64),np.array(R,np.float64)
@njit(cache=True)
def solve(x,xo,v,E,L,K,tgt,kt,G,fld,o,h,off,A,B,R,g,dt,damp,iters,fr):
    n=len(x)
    for i in range(n):
        for k in range(3): xo[i,k]=x[i,k]; x[i,k]+=v[i,k]*dt*damp
        x[i,1]-=g*dt*dt
    for it in range(iters):
        rev=it%2
        for q in range(len(E)):
            c=len(E)-1-q if rev else q; i,j=E[c,0],E[c,1]; dx=x[j,0]-x[i,0]; dy=x[j,1]-x[i,1]; dz=x[j,2]-x[i,2]; l=(dx*dx+dy*dy+dz*dz)**.5+1e-9; s=.5*K[c]*(l-L[c])/l
            x[i,0]+=dx*s; x[i,1]+=dy*s; x[i,2]+=dz*s; x[j,0]-=dx*s; x[j,1]-=dy*s; x[j,2]-=dz*s
        for c in range(len(A)):
            i,j=A[c],B[c]; dx=x[j,0]-x[i,0]; dy=x[j,1]-x[i,1]; dz=x[j,2]-x[i,2]; l=(dx*dx+dy*dy+dz*dz)**.5+1e-9
            if l<R[c]: s=.4*(l-R[c])/l; x[i,0]+=dx*s; x[i,1]+=dy*s; x[i,2]+=dz*s; x[j,0]-=dx*s; x[j,1]-=dy*s; x[j,2]-=dz*s
        for i in range(n):
            if kt[i]>0:
                for k in range(3): x[i,k]+=kt[i]*(tgt[i,k]-x[i,k])
        push(G,fld,o,h,x,off,fr if it==iters-1 else 0.,xo)
    for i in range(n):
        for k in range(3): v[i,k]=(x[i,k]-xo[i,k])/dt
def settle(net,g,x0,fig,off=.006,rad=.0055,steps=200,iters=20,grav=.5,bend=.12,memb=.9,kt=None,tgt=None,damp=.92,fr=.35,bendk=None,seq=None,log=True,sc=None,sleeve=None):
    """g = graded rest nodes, x0 = posed start. kt per-node pull to tgt (default x0). seq(step,x,kt)->None lets callers drive targets."""
    G,o,h=sdf2(fig); n=len(g); fld=np.zeros(n,np.int64) if sleeve is None else (sleeve>.5).astype(np.int64); E=net.E; L=np.linalg.norm(g[E[:,0]]-g[E[:,1]],axis=1); near_=net.Ed<1.9*net.h; K=np.where(near_,memb,bend)
    if bendk is not None: K=np.where(near_,K,np.clip(bend*.5*(bendk[E[:,0]]+bendk[E[:,1]]),0,.9))
    if sc is not None: L=L*.5*(sc[E[:,0]]+sc[E[:,1]])
    p=np.random.RandomState(1).permutation(len(E)); E=E[p]; L=L[p]; K=K[p]; off=np.broadcast_to(np.asarray(off,float),n).copy(); rad=np.broadcast_to(np.asarray(rad,float),n).copy()
    rp,ri,_=csr(net.E,np.ones(len(net.E)),n); x=x0.astype(float).copy(); v=np.zeros_like(x); xo=x.copy(); kt=np.zeros(n) if kt is None else kt.copy(); tgt=x0.copy() if tgt is None else tgt.copy(); t=time.time()
    for s in range(steps):
        if seq: seq(s,x,kt,tgt)
        if s%2==0: A,B,R=pairs_(x,rad,g,rp,ri,2*rad.max()*1.35)
        o1=np.minimum(off,off*(.3+.7*min(1,s/40.))); solve(x,xo,v,E,L,K,tgt,kt,G,fld,o,h,o1,A,B,R,grav,1/60.,damp if s>steps*.3 else damp*.8,iters,fr)
        if log and (s%50==0 or s==steps-1): print('  step',s,'move %.2fmm'%(np.linalg.norm(v,axis=1).mean()/60*1e3),'strain %.3f'%(abs(np.linalg.norm(x[E[:,0]]-x[E[:,1]],axis=1)/L-1)[K>=memb*.99].mean()),'pairs',len(A),'%.1fs'%(time.time()-t),flush=True)
    return x
# ---------------------------------------------------------------- grade + pose
class Curve:
    """polyline with arclength and frames: t tangent, b close to +z, n = b x t (points out/up from the body for the right arm, x>0)"""
    def __init__(s,P,n=120):
        from scipy.interpolate import CubicSpline
        P=np.asarray(P,float); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; c=CubicSpline(u,P); q=c(np.linspace(0,u[-1],n*4)); a=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; s.L=a[-1]; g=np.linspace(0,s.L,n); s.P=np.stack([np.interp(g,a,q[:,k]) for k in range(3)],1); s.a=g
        T=np.gradient(s.P,g,axis=0); s.T=T/np.linalg.norm(T,axis=1,keepdims=True); z=np.array([0,0,1.]); b=z-s.T@z[:,None]*s.T; s.B=b/np.linalg.norm(b,axis=1,keepdims=True); s.N=np.cross(s.B,s.T)
    def param(s,X):
        """arclength parameter (continues past both ends) and offsets in the frame"""
        d,i=cKDTree(s.P).query(X); a=s.a[i]+((X-s.P[i])*s.T[i]).sum(1)
        for _ in range(4): 
            p,t,b,n=s.at(a); a=a+((X-p)*t).sum(1)*.8
        p,t,b,n=s.at(a); r=X-p; return a,(r*n).sum(1),(r*b).sum(1),(r*t).sum(1)
    def at(s,a):
        c=np.clip(a,0,s.L); f=lambda Y:np.stack([np.interp(c,s.a,Y[:,k]) for k in range(3)],1); t=f(s.T); t/=np.linalg.norm(t,axis=1,keepdims=True); b=f(s.B); b-=(b*t).sum(1,keepdims=True)*t; b/=np.linalg.norm(b,axis=1,keepdims=True); return f(s.P)+(a-c)[:,None]*t,t,b,np.cross(b,t)
def mir(X): Y=np.array(X,float).copy(); Y[...,0]*=-1; return Y
def grade_pose(V,cfg,fig,wt):
    """V source points, wt sleeve weight per point (0 body .. 1 sleeve). cfg: src curve pts (right arm), tgt curve pts, torso(V)->V', rs(t)=radial scale over 0..1 of sleeve. returns graded (source pose) and posed points"""
    g=cfg['torso'](V.copy()); p=g.copy(); cs=Curve(cfg['src']); s0=cfg['torso'](np.array([cfg['src'][0]]))[0]
    ct=Curve(cfg['tgt']); LG=ct.L*cfg.get('len',1.)/cs.L
    for sd in(1,-1):
        m=(V[:,0]*sd>0)&(wt>0); X=V[m] if sd>0 else mir(V[m]); a,n,b,r=cs.param(X); t=np.clip(a/cs.L,0,1); rs=cfg['rs'](t)[:,None]; c0,T,B,N=cs.at(a)
        # graded: same directions, sleeve longer/shorter and wider/narrower, starting from the moved shoulder
        Pg=s0+(c0-np.array(cfg['src'][0]))*LG+rs*(n[:,None]*N+b[:,None]*B)
        q,T2,B2,N2=ct.at(np.where(a<0,a*LG,a*ct.L/cs.L)); Pp=q+rs*(n[:,None]*N2+b[:,None]*B2)
        w=wt[m][:,None]
        if sd<0: Pg,Pp=mir(Pg),mir(Pp)
        g[m]=g[m]*(1-w)+Pg*w; p[m]=p[m]*(1-w)+Pp*w
    return g,p
def grad(G,o,h,X):
    e=h*.8; g=np.stack([sdq(G,o,h,X+e*np.eye(3)[k])-sdq(G,o,h,X-e*np.eye(3)[k]) for k in range(3)],1); return g/np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9)
def unpen(net,x,fig,off,it=60,sm=12,sm_end=2,log='',sleeve=None):
    """lift the cloth off the body with a broad, smooth swell instead of a local dent"""
    G4,o,h=sdf2(fig); x=x.copy(); off=np.broadcast_to(np.asarray(off,float),len(x)); sl=np.zeros(len(x),bool) if sleeve is None else sleeve>.5
    sdq2=lambda X:np.where(sl,sdq(G4[1],o,h,X),sdq(G4[0],o,h,X)); gr2=lambda X:np.where(sl[:,None],grad(G4[1],o,h,X),grad(G4[0],o,h,X))
    for k in range(it):
        d=sdq2(x); m=d<off
        if not m.any(): break
        u=np.zeros_like(x); u[m]=gr2(x)[m]*np.minimum(off[m]-d[m],.02)[:,None]; n=int(round(sm+(sm_end-sm)*k/it)); a=net.lap(u,n); wk=np.linalg.norm(a,axis=1); 
        q=(np.linalg.norm(u,axis=1)[m].mean())/max(wk[m].mean(),1e-9); x+=a*np.clip(q,1,3)*.6
    d=sdq2(x); print('unpen',log,'rounds',k+1,'left',(d<off-.001).sum(),'min %.1fmm'%(d.min()*1e3)); return x
def save(net,f,**k): 
    import pickle; pickle.dump(dict(net=net,**k),open(f,'wb'))
def load(f):
    import pickle; return pickle.load(open(f,'rb'))

def along(net,X,mask,T,it=30,lam=.5,pw=6):
    """smooth X along the direction field T only (keeps the roll of an edge, removes its waviness)"""
    i,j=net.E.T; d=X[j]-X[i]; d/=np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-9); wi=abs((d*T[i]).sum(1))**pw+1e-6; wj=abs((d*T[j]).sum(1))**pw+1e-6; n=len(X); X=X.copy(); dg=np.bincount(i,wi,n)+np.bincount(j,wj,n)+1e-9
    for q in range(2*it): X+=(lam if q%2==0 else -lam*1.06)*mask[:,None]*(np.stack([np.bincount(i,wi*X[j,k],n)+np.bincount(j,wj*X[i,k],n) for k in range(3)],1)/dg[:,None]-X)
    return X
