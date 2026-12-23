"""Shared bits for the hats: head frame, skull clearance, sheet building, stitch maps."""
from common import *; import cv2
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter, distance_transform_edt
from PIL import Image
TAU=2*np.pi
class Head:
    """local axes: x = wearer's left (+x), n = up (tilted back), f = forward. a/b = how far below the top of the skull the band sits at the front/back"""
    def __init__(s,fig,a,b):
        from trimesh.ray.ray_pyembree import RayMeshIntersector
        s.fig=fig; s.rig=makaglb.load_rig(fig); V=s.rig['V']; F=s.rig['F'].astype(int); top=V[:,1].max(); s.top=top
        k=(V[:,1]>top-.24); f=F[k[F].all(1)]; mid=k&(abs(V[:,0])<.012); at=lambda y,sgn:(lambda q:q[np.argmax(q[:,2]*sgn)])(V[mid&(abs(V[:,1]-y)<.006)])[2]
        pf=np.array([0,top-a,at(top-a,1)]); pb=np.array([0,top-b,at(top-b,-1)]); s.O=(pf+pb)/2; d=pf-pb; s.fv=d/np.linalg.norm(d); s.xv=np.array([1.,0,0]); s.nv=np.cross(s.fv,s.xv); s.tilt=np.degrees(np.arcsin(s.fv[1]))
        s.R=RayMeshIntersector(trimesh.Trimesh(V,f,process=False)); s.HV,s.HF=V,f
        th=np.linspace(-np.pi,np.pi,145); el=np.linspace(-.6,np.pi/2,60); T,E=np.meshgrid(th,el,indexing='ij'); D=s.dirs(T,E).reshape(-1,3); r=np.full(len(D),np.nan); l,i,_=s.R.intersects_location(np.tile(s.O,(len(D),1)),D,multiple_hits=False); r[i]=np.linalg.norm(l-s.O,axis=1); r=r.reshape(T.shape); r=np.where(np.isnan(r),np.nanmean(r),r); r=np.maximum(r,r[::-1]); r=gaussian_filter(r,(1.5,1),mode=('wrap','nearest')); s.rh=RegularGridInterpolator((th,el),r,bounds_error=False,fill_value=None)
        s.hs=float(s.rh((0,np.pi/2)))
    def dirs(s,t,e): return (np.cos(e)*np.sin(t))[...,None]*s.xv+np.sin(e)[...,None]*s.nv+(np.cos(e)*np.cos(t))[...,None]*s.fv
    def base(s,t): t=(np.asarray(t)+np.pi)%TAU-np.pi; return s.rh(np.stack([t,0*t],-1))
    def skull(s,L): r=np.linalg.norm(L,axis=-1); t=np.arctan2(L[...,0],L[...,2]); e=np.arcsin(np.clip(L[...,1]/np.maximum(r,1e-9),-1,1)); return s.rh(np.stack([t,np.clip(e,-.6,np.pi/2)],-1))
    def push(s,L,clr,k=.004): r=np.linalg.norm(L,axis=-1); g=s.skull(L)+clr; m=np.where(L[...,1]>-.02,g+k*np.logaddexp(0,(r-g)/k),r); m=np.where(r>g+6*k,r,m); return L*(m/np.maximum(r,1e-9))[...,None]
    def world(s,L): return s.O+L[...,:1]*s.xv+L[...,1:2]*s.nv+L[...,2:3]*s.fv
def noise3(P,wl,seed,n=48):
    """smooth 3d noise, unit variance-ish, wavelength wl metres"""
    g=np.random.default_rng(seed); K=g.normal(size=(n,3)); K/=np.linalg.norm(K,axis=1,keepdims=True); K*=TAU/wl*g.uniform(.6,1.3,(n,1)); return np.cos(P@K.T+g.uniform(0,TAU,n)).sum(-1)*np.sqrt(2/n)
def grid(nr,nc,o=0,flip=False):
    i=(np.arange((nr-1))[:,None]*nc+np.arange(nc-1)[None]).ravel()+o; F=np.r_[np.c_[i,i+1,i+nc],np.c_[i+1,i+nc+1,i+nc]]; return F[:,::-1] if flip else F
def gridP(P,flip=False):
    """two triangles per cell, cut along the shorter diagonal"""
    nr,nc=P.shape[:2]; X=P.reshape(-1,3); i=(np.arange((nr-1))[:,None]*nc+np.arange(nc-1)[None]).ravel(); a,b,c,d=i,i+1,i+nc,i+nc+1; k=np.linalg.norm(X[b]-X[c],axis=1)<=np.linalg.norm(X[a]-X[d],axis=1)*1.02
    F=np.r_[np.c_[a,b,c][k],np.c_[b,d,c][k],np.c_[a,b,d][~k],np.c_[a,d,c][~k]]; return F[:,::-1] if flip else F
def sheet_normals(P,wrapu=False):
    """P (nr,nc,3) -> unit normals"""
    a=np.gradient(P,axis=0); b=np.gradient(P,axis=1)
    if wrapu: b[:,0]=b[:,-1]=(P[:,1]-P[:,-2])/2
    n=np.cross(b,a); return n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-12)
class Mesh:
    def __init__(s): s.p={}
    def add(s,name,P,UV0,UV1,flip=False,d=None,c=None):
        """d: direction the sheet must face; c: point it must face away from"""
        nr,nc=P.shape[:2]; L=s.p.setdefault(name,[])
        if d is not None or c is not None:
            X=P.reshape(-1,3); f=gridP(P); n=np.cross(X[f[:,1]]-X[f[:,0]],X[f[:,2]]-X[f[:,0]]); r=np.asarray(d) if d is not None else X[f].mean(1)-c; flip=bool((n*r).sum()<0)
        L.append((P.reshape(-1,3),gridP(P,flip),UV0.reshape(-1,2),UV1.reshape(-1,2)))
    def addtri(s,name,V,F,UV0,UV1): s.p.setdefault(name,[]).append((V,F,UV0,UV1))
    def parts(s,weld=2e-5):
        out=[]
        for nm,L in s.p.items():
            o=np.cumsum([0]+[len(l[0]) for l in L]); V=np.vstack([l[0] for l in L]); F=np.vstack([l[1]+o[i] for i,l in enumerate(L)]); A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1); F=F[A>1e-11]
            out.append(dict(name=nm,V=V,F=F,N=vnormals(V,F,weld),UV0=np.vstack([l[2] for l in L]),UV1=np.vstack([l[3] for l in L])))
        return out
def outward(p,c):   # flip so normals point away from c on average
    if ((p['V']-c)*p['N']).sum()<0: p['F']=p['F'][:,::-1]; p['N']=-p['N']
# ---------- stitch maps. Every island is drawn in its own metric space (metres) as height + tone, then pasted
class Isl:
    def __init__(s,x0,x1,y0,y1,k,pad=.004): s.x0,s.y1,s.k=x0-pad,y1+pad,k; s.w=int(np.ceil((x1-x0+2*pad)*k)); s.h=int(np.ceil((y1-y0+2*pad)*k)); s.X=(np.arange(s.w)+.5)/k+s.x0; s.Y=s.y1-(np.arange(s.h)+.5)/k; s.gx,s.gy=np.meshgrid(s.X,s.Y); s.H=np.zeros((s.h,s.w)); s.T=np.ones((s.h,s.w))
    def px(s,p): return np.c_[(p[:,0]-s.x0)*s.k,(s.y1-p[:,1])*s.k]
    def dist(s,line,closed=False):
        """distance (m) to a polyline and the arc length of its nearest point"""
        line=np.asarray(line); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]; n=max(int(d[-1]*s.k*1.5),2); q=np.linspace(0,d[-1],n); P=np.c_[np.interp(q,d,line[:,0]),np.interp(q,d,line[:,1])]; D,i=cKDTree(P).query(np.c_[s.gx.ravel(),s.gy.ravel()],workers=2); return D.reshape(s.h,s.w),q[i].reshape(s.h,s.w)
G=np.random.default_rng(5)
def stitch(isl,D,A,at,pitch=.0032,th=.00055,sink=.00022,tone=.72):
    """a row of thread at distance `at` from a line (D distance, A arc length)"""
    s=D-at; w=np.exp(-(s/(th*1.5))**2); f=(A/pitch)%1; j=np.floor(A/pitch); L=.80; u=np.clip(f/L,0,1); on=(f<L); lean=(u-.5)*.00025; prof=np.sqrt(np.clip(1-((s-lean)/(th*.62))**2,0,1))*np.clip(np.sin(np.pi*u),0,1)**.35*on
    isl.H+=-sink*w+prof*.00042; isl.T=isl.T*(1-(1-tone)*w*(1-np.clip(prof*1.6,0,1))); isl.T=np.where(prof>.35,np.maximum(isl.T,.97),isl.T); hole=np.exp(-((f-L-(1-L)/2)/.09)**2)*np.exp(-(s/(th*.7))**2); isl.T*=1-.45*hole; isl.H-=hole*.0002
def pucker(isl,D,A,reach,amp,wl=.0052,seed=0):
    g=np.random.default_rng(seed); n=int(A.max()/.0004)+3; x=gaussian_filter(g.normal(size=n),wl/.0004/3.2); x/=x.std(); y=gaussian_filter(g.normal(size=n),30); y=np.clip(.75+.5*y/y.std(),.15,1.6); v=np.interp(A,np.arange(n)*.0004,x*y); e=np.exp(-(D/reach)**1.6); isl.H+=amp*v*e; isl.T*=1+.045*v*e
class Atlas:
    def __init__(s,w,h,k): s.k=k; s.W,s.Hh=int(w*k),int(h*k); s.H=np.full((s.Hh,s.W),np.nan); s.T=np.full((s.Hh,s.W),np.nan); s.at={}
    def put(s,name,isl,x,y,rot=False):
        """x,y (m) = top left corner; rot = quarter turn"""
        H,T=(np.rot90(isl.H),np.rot90(isl.T)) if rot else (isl.H,isl.T); i,j=int(round(y*s.k)),int(round(x*s.k)); h,w=H.shape
        assert i+h<=s.Hh and j+w<=s.W,(name,i+h,s.Hh,j+w,s.W); assert np.isnan(s.H[i:i+h,j:j+w]).all(),('overlap',name); s.H[i:i+h,j:j+w]=H; s.T[i:i+h,j:j+w]=T; s.at[name]=(isl,i,j,rot)
    def uv(s,name,p):
        isl,i,j,rot=s.at[name]; q=isl.px(np.asarray(p).reshape(-1,2)); 
        if rot: q=np.c_[q[:,1],isl.w-q[:,0]]
        return np.c_[(q[:,0]+j)/s.W,(q[:,1]+i)/s.Hh].reshape(np.shape(p))
    def save(s,name,strength=1.,qn=86):
        bad=np.isnan(s.H); ix=distance_transform_edt(bad,return_distances=False,return_indices=True); H=s.H[tuple(ix)]; T=s.T[tuple(ix)]; gx=np.gradient(H,axis=1)*s.k*strength; gy=np.gradient(H,axis=0)*s.k*strength; gx[bad]=0; gy[bad]=0
        for (isl,i,j,rot) in s.at.values():   # no cliffs where islands touch
            h,w=(isl.w,isl.h) if rot else (isl.h,isl.w); gx[i:i+h,[j,j+w-1]]=0; gy[[i,i+h-1],j:j+w]=0
        n=np.dstack([-gx,gy,np.ones_like(gx)]); n/=np.linalg.norm(n,axis=2,keepdims=True); Image.fromarray(((n+1)*127.5+.5).astype(np.uint8)).save(OUT+name+'-nrm.webp',quality=qn,method=6)
        Image.fromarray((np.clip(T,0,1)*255+.5).astype(np.uint8)).save(OUT+name+'-detail.webp',quality=84,method=6); print(name,s.W,s.Hh,[os.path.getsize(OUT+name+e)//1024 for e in('-nrm.webp','-detail.webp')],'KB'); return n,T
