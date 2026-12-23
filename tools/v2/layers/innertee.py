"""The bit of plain tee that shows in an open collar: body surface lifted 2.5 mm, cut to a round neck, with a rib band."""
from core import *
import collar as K
PAR=dict(tall=dict(c=(0,-.020),r=(.086,.098),y0=1.615,lo=1.41,top=(1.540,1.60)),petite=dict(c=(0,.014),r=(.078,.074),y0=1.500,lo=1.335,top=(1.425,1.485)))
def tee(fig,rig):
    from embreex import rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
    p=PAR[fig]; V=rig['V'].astype(float); F=rig['F'].astype(int); N=vnorm(V,F); nm=[str(n) for n in rig['names']]; B=np.zeros((len(V),19)); np.add.at(B,(np.arange(len(V))[:,None],rig['J']),rig['W'])
    for n in('head',): B[:,nm.index('neck')]+=B[:,nm.index(n)]; B[:,nm.index(n)]=0
    e=lambda X:np.hypot((X[:,0]-p['c'][0])/p['r'][0],(X[:,2]-p['c'][1])/p['r'][1])-1
    f=e(V); f=np.where(V[:,1]>p['y0'],-1,f); arm=B[:,[i for i,n in enumerate(nm) if n[:-1] in('upper','fore','hand')]].sum(1); q=(V[F][:,:,1].min(1)>p['lo'])&(abs(V[F][:,:,0]).max(1)<.11)&(V[F][:,:,2].mean(1)>p['c'][1]-.03)&(arm[F].max(1)<.4)&(V[F][:,:,1].max(1)<p['y0']); F=F[q]
    # cut along f=0
    Pn=list(V); W_=list(B); Nn=list(N); C={}; out=[]
    def cut(a,b):
        k=(min(a,b),max(a,b))
        if k not in C: t=f[a]/(f[a]-f[b]); C[k]=len(Pn); Pn.append(V[a]+(V[b]-V[a])*t); Nn.append(N[a]+(N[b]-N[a])*t); W_.append(B[a]+(B[b]-B[a])*t)
        return C[k]
    for t in F:
        s=[f[i]>0 for i in t]; k=sum(s)
        if k==3: out.append(t)
        elif k:
            i=s.index(k==1); a,b,c=t[i],t[(i+1)%3],t[(i+2)%3]
            if k==1: out.append([a,cut(a,b),cut(a,c)])
            else: ab,ac=cut(a,b),cut(a,c); out+= [[ab,b,c],[ab,c,ac]]
    P=np.array(Pn); W_=np.array(W_); Nn=np.array(Nn); Nn/=np.linalg.norm(Nn,axis=1,keepdims=True); out=np.array(out); u,ix=np.unique(out,return_inverse=True); ix=ix.reshape(-1,3); P,W_,Nn=P[u],W_[u],Nn[u]; V1=P+Nn*.0020
    # rib band: follow the body from the cut up the neck a little
    sc=rs.EmbreeScene(); TriangleMesh(sc,V[rig['F'].astype(int)].astype(np.float32)); th=np.linspace(0,2*np.pi,145); G=[]; t=cKDTree(V)
    for z in np.linspace(1.05,.90,7):
        x=p['c'][0]+p['r'][0]*z*np.sin(th); zz=p['c'][1]+p['r'][1]*z*np.cos(th); o=np.c_[x,np.full(len(th),p['y0']),zz]; d=sc.run(o.astype(np.float32),np.tile([0,-1.,0],(len(o),1)).astype(np.float32),query='DISTANCE'); G.append(np.c_[x,p['y0']-np.where(d>1,np.nan,d),zz])
    G=np.array(G); from scipy.ndimage import gaussian_filter1d
    y=G[...,1]; 
    for r in range(len(y)): k=np.isfinite(y[r])&(y[r]<p['y0']-.002); y[r]=np.interp(th,th[k],y[r][k]) if k.sum()>20 else np.nan
    ok=np.isfinite(y).all(1); y=y[ok]; G=G[ok]; y=np.minimum(y,p['top'][1]+(p['top'][0]-p['top'][1])*(.5+.5*np.cos(th))+np.linspace(0,.012,len(y))[:,None]); y=gaussian_filter1d(y[:,:-1],5,axis=1,mode='wrap'); y=np.c_[y,y[:,0]]
    # keep the band 18 mm wide on the cloth, limited rise
    rise=np.minimum(y-y[0],np.linspace(0,1,len(y))[:,None]*.016); G[...,1]=y[0]+np.maximum(rise,np.linspace(0,1,len(y))[:,None]*.002); Gx=G.reshape(-1,3); d,j=t.query(Gx,k=4); w=1/np.maximum(d,1e-3)**2; w/=w.sum(1,keepdims=True); n=(N[j]*w[...,None]).sum(1); n/=np.linalg.norm(n,axis=1,keepdims=True); h=(((Gx[:,None]-V[j])*N[j]).sum(2)*w).sum(1); mv=np.maximum(.0030-h,0).reshape(G.shape[:2]); mv=np.maximum(mv,gaussian_filter1d(mv,3,axis=1,mode='wrap')); G=G+mv[...,None]*n.reshape(G.shape)
    m,k=G.shape[:2]; du=np.gradient(G,axis=1); dv=np.gradient(G,axis=0); Ng=np.cross(du,dv); Ng/=np.linalg.norm(Ng,axis=2,keepdims=True); Ng*=np.sign((Ng*n.reshape(G.shape)).sum())
    rows=[(G[i]+Ng[i]*.0013*np.sin(np.pi*(i+.8)/(m+.6)),Ng[i]) for i in range(m)]; inn=G[-1]-G[-2]; inn/=np.linalg.norm(inn,axis=1,keepdims=True); rows+=[(G[-1]+inn*.0012,(Ng[-1]+inn*2)),(G[-1]-Ng[-1]*.0018,-Ng[-1]),(G[-3]-Ng[-3]*.0018,-Ng[-3])]
    bp=np.vstack([r[0] for r in rows]); bn=np.vstack([r[1] for r in rows]); bn/=np.linalg.norm(bn,axis=1,keepdims=True); I=np.arange(len(bp)).reshape(len(rows),k); a,b,c,d_=I[:-1,:-1].ravel(),I[:-1,1:].ravel(),I[1:,:-1].ravel(),I[1:,1:].ravel(); bf=np.vstack([np.c_[a,b,d_],np.c_[a,d_,c]]); s=np.einsum('ij,ij->i',np.cross(bp[bf[:,1]]-bp[bf[:,0]],bp[bf[:,2]]-bp[bf[:,0]]),bn[bf].sum(1)).sum(); bf=bf if s>0 else bf[:,::-1]; bf=bf[bp[bf][:,:,2].mean(1)>p['c'][1]-.03]
    bw=B[t.query(bp)[1]]; q=lambda X:np.c_[X[:,0],X[:,1]]; print('  inner tee tris',len(ix)+len(bf),'neck front y %.3f back y %.3f'%(G[0,0,1],G[0,72,1]))
    U_,ii=np.unique(bf,return_inverse=True); bf=ii.reshape(-1,3); uvb=np.c_[np.tile(th*.09,len(rows)),np.repeat(np.arange(len(rows))*.003,k)][U_]; bp,bn,bw=bp[U_],bn[U_],bw[U_]
    return dict(name='inner',V=np.vstack([V1,bp]),N=np.vstack([Nn,bn]),F=np.vstack([ix,bf+len(V1)]),UV0=np.vstack([q(P),uvb]),W=np.vstack([W_,bw]))
