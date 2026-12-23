from common import *; from shoeplace import *; from sneaker_maps import split_upper
import cv2
from PIL import Image
SOCKTOP=dict(tall=.168,petite=.152)
def placed_normals(c,cfg,flipF):
    V,N=c['V'],c['N']; a=np.where(abs(N[:,:1])<.8,[[1.,0,0]],[[0,1.,0]]); T=np.cross(N,a);T/=np.linalg.norm(T,axis=1,keepdims=True);B=np.cross(N,T); f=lambda q:to_fig(bend(q,cfg,c['role']),cfg); e=1e-3; P=f(V)
    n=np.cross(f(V+e*T)-P,f(V+e*B)-P); n/=np.linalg.norm(n,axis=1,keepdims=True); return P,-n     # raw -> +x foot is a reflection
def sock(fig,rig,shoe):
    """ribbed crew sock: a clean tube round the ankle, squeezed to pass inside the collar"""
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    B,F=rig['V'],rig['F'].astype(int); k=B[:,0]>0; f=F[k[F].all(1)]; f2=F[(B[:,0]<0)[F].all(1)][:,::-1]; bodies=[RayMeshIntersector(trimesh.Trimesh(b,g,process=False)) for b,g in((B,f),(B*[-1,1,1],f2))]; inn=RayMeshIntersector(trimesh.Trimesh(shoe['V'],shoe['F'],process=False))
    top=SOCKTOP[fig]; ys=np.r_[np.linspace(.004,top,30)]; na=72; th=np.arange(na)/na*2*np.pi; D=np.c_[np.sin(th),0*th,np.cos(th)]; q=B[k]; C=[];R=[];S=[]
    for y in ys:
        yb=max(y,.095 if fig=='tall' else .085); s=q[abs(q[:,1]-yb)<.006]; c=(s.min(0)+s.max(0))/2; c[1]=yb; C.append([c[0],y,c[2]])
        rr=[]
        for bd in bodies: l,ir,_=bd.intersects_location(np.tile(c,(na,1)),D,multiple_hits=False); r=np.full(na,np.nan); r[ir]=np.linalg.norm(l-c,axis=1); rr.append(np.where(np.isnan(r),np.nanmean(r),r))
        R.append(np.maximum(*rr)+.0022)
        c2=np.array([c[0],y,c[2]]); l,ir,_=inn.intersects_location(np.tile(c2,(na,1)),D,multiple_hits=False); r=np.full(na,np.inf); r[ir]=np.linalg.norm(l-c2,axis=1); S.append(r-.0022)
    R=np.array(R);S=np.array(S);C=np.array(C)
    from scipy.ndimage import gaussian_filter,minimum_filter
    R=gaussian_filter(R,(1.2,1.5),mode=('nearest','wrap')); lim=minimum_filter(np.minimum(S,9),(5,5),mode=('nearest','wrap')); R2=np.minimum(R,lim); R=np.minimum(gaussian_filter(R2,(2.0,2.0),mode=('nearest','wrap')),np.minimum(R,np.maximum(S,.012)))
    # a little slouch just over the collar, then a turned-over top edge
    yy=ys[:,None]; w=ss(.075,.095,yy)*(1-ss(.115,.14,yy)); R=R+w*.0011*np.sin(yy*2*np.pi/.0135+1.4*np.sin(th[None]*2+.7)+.8*np.sin(th[None]*3))
    cuff=ss(top-.0275,top-.025,yy)*.0007; R=R+cuff
    P=[C[i]+D*R[i][:,None] for i in range(len(ys))]; per=.23
    vv=list(ys); e=P[-1]; ce=C[-1]
    for dr,dy in((-.0006,.0011),(-.0017,.0013),(-.0027,.0006),(-.0032,-.0016),(-.0034,-.006)): P.append(ce+[0,dy,0]+D*(R[-1]+dr)[:,None]); vv.append(vv[-1]+.0012)
    P=np.array(P); P=np.concatenate([P,P[:,:1]],1); nr=len(P); nc=na+1; u=np.linspace(0,1,nc); v=(np.array(vv)-vv[0])/(vv[-1]-vv[0]); UV1=np.stack(np.meshgrid(u,1-v),-1); UV0=np.stack(np.meshgrid(u*per,vv),-1)
    i=np.arange((nr-1)*nc).reshape(nr-1,nc)[:,:-1].ravel(); F=np.r_[np.c_[i,i+1,i+nc],np.c_[i+1,i+nc+1,i+nc]]; V=P.reshape(-1,3); N=vnormals(V,F)
    if ((V-np.repeat(C.mean(0)[None],len(V),0))[:,[0,2]]*N[:,[0,2]]).sum()<0: F=F[:,::-1];N=-N
    return dict(name='sock',V=V,F=F,N=N,UV0=UV0.reshape(-1,2),UV1=UV1.reshape(-1,2))
def sock_maps():
    W_,H=2048,1024; ribs=72; x=np.arange(W_)/W_*ribs; h=np.abs(np.cos(np.pi*x))**.55; H_=np.tile(h[None],(H,1)); y=np.arange(H)[:,None]/H
    g=np.random.default_rng(1).normal(size=(H,W_)); k=cv2.GaussianBlur(g.astype(np.float32),(0,0),1.0,sigmaY=2.2)*2.0; yarn=.05*np.sin(np.arange(H)[:,None]/H*2*np.pi*150+np.pi*np.floor(x)[None]); H_=H_+yarn*H_+k*.08
    gx=(np.roll(H_,-1,1)-np.roll(H_,1,1))/2; gy=(np.roll(H_,-1,0)-np.roll(H_,1,0))/2; n=np.dstack([-gx*4,gy*4,np.ones_like(gx)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    d=np.clip(.80+.2*H_,0,1); line=np.exp(-((y-.165)/.0022)**2); d*=1-.18*line
    Image.fromarray(((n+1)*127.5).astype(np.uint8)).resize((1024,512),Image.LANCZOS).save(OUT+'sock-nrm.webp',quality=80,method=6); Image.fromarray((d*255).astype(np.uint8)).resize((1024,512),Image.LANCZOS).save(OUT+'sock-detail.webp',quality=70,method=6)
def build(fig):
    rig=makaglb.load_rig(fig); cfg=CFG[fig]; G={}
    for c in lite():
        r=c['role']
        P,N=placed_normals(c,cfg,True); F=c['F'][:,::-1]; part={'upper':'cloth','tongue':'cloth','heelpatch':'cloth','sole':'sole','tape':'tape','lace':'laces','eyelet':'eyelets'}[r]
        sets=[(part,np.ones(len(F),bool))]
        if r in('upper','tongue'): o=split_upper(c); sets=[('cloth',o),('lining',~o)]
        for nm,k in sets:
            if not k.any(): continue
            q,ix=np.unique(F[k].ravel(),return_inverse=True); f=ix.reshape(-1,3); t=c['UV'][q]; a3=trimesh.Trimesh(P[q],f,process=False).area; e=t[f]; a2=abs(np.cross(np.c_[e[:,1]-e[:,0],np.zeros(len(f))],np.c_[e[:,2]-e[:,0],np.zeros(len(f))])[:,2]).sum()/2
            G.setdefault(nm,[]).append((P[q],f,N[q],t,np.c_[t[:,0],-t[:,1]]*np.sqrt(a3/a2)))
    parts=[]
    for nm,L in G.items():
        n=np.cumsum([0]+[len(l[0]) for l in L]); parts.append(dict(name=nm,V=np.vstack([l[0] for l in L]),F=np.vstack([l[1]+n[i] for i,l in enumerate(L)]),N=np.vstack([l[2] for l in L]),UV1=np.vstack([l[3] for l in L]),UV0=np.vstack([l[4] for l in L])))
    up=[p for p in parts if p['name'] in('cloth','lining')]; n=len(up[0]['V']); parts.append(sock(fig,rig,dict(V=np.r_[up[0]['V'],up[1]['V']],F=np.r_[up[0]['F'],up[1]['F']+n])))
    f0=-cfg['lift']; B=rig['V'];bf=rig['F'].astype(int); leg=(B[:,0]>0)&(B[:,1]<.6)&(B[:,1]>SOCKTOP[fig]-.01); ao(parts,[(B,bf[leg[bf].all(1)])],dist=.05,floor=f0-.0005,rays=128)
    out=[]
    for p in parts:
        p['AO']=np.clip(smooth_attr(p['V'],p['F'],p['AO'],2)*1.08,0,1); n=len(p['V']); a=rigid(dict(p),rig,'footR'); b=rigid(dict(p,V=p['V']*[-1,1,1],N=p['N']*[-1,1,1],F=p['F'][:,::-1]),rig,'footL')
        out.append({k:(p[k] if k=='name' else np.r_[a[k],b[k]+n] if k=='F' else np.r_[a[k],b[k]]) for k in a})
    M=dict(detail='sneaker-detail.webp',nrm='sneaker-nrm.webp'); J=dict(parts=dict(
        cloth=dict(fabric='knit',weave=False,tint=True,rough=.86,sheen=.15,maps=M), lining=dict(fabric='jersey',weave=False,tint=False,color='#3a3a3b',rough=.95,sheen=.1,maps=M),
        sole=dict(fabric='rubber',weave=False,tint=False,color='#eceae4',rough=.62,sheen=0,maps=M), laces=dict(fabric='knit',weave=False,tint=False,color='#efece4',rough=.9,sheen=.1,maps=M),
        tape=dict(fabric='nylon',weave=False,tint=False,color='#e4e1d8',rough=.85,sheen=.1,maps=M), eyelets=dict(fabric='plastic',weave=False,tint=False,color='#2a2a2a',rough=.5,sheen=0,maps=M),
        sock=dict(fabric='rib',weave=False,tint=False,color='#f1efe9',rough=.95,sheen=.3,maps=dict(detail='sock-detail.webp',nrm='sock-nrm.webp'))),
        lift=cfg['lift'],covers=dict(body=['feet'],bodyBelowY=round(SOCKTOP[fig]-.02,3)),
        notes='Raise the figure by lift while worn. Hide body vertices with y < bodyBelowY (the bare foot is wider than the shoe). Left and right shoe share UV1. weave:false = all texture is already in the maps, do not tile a fabric on it. Shoe: Materials Variants Shoe, (c) Shopify, CC BY 4.0, logos removed, modified.')
    save('sneaker',fig,out,J,rig); return parts
if __name__=='__main__':
    sock_maps()
    for f in CFG: build(f)
