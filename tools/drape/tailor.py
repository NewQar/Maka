# Collar, button front, buttons and pockets, built on the finished drape so they follow its folds.
# Returns extra points, faces, normals, texture coordinates and a flag (1 = button).
import numpy as np, trimesh
from scipy.spatial import cKDTree
from trimesh.ray.ray_pyembree import RayMeshIntersector
def smooth1(a,n,closed=False):
    a=a.copy()
    for _ in range(n):
        b=a.copy(); b[1:-1]=.25*a[:-2]+.5*a[1:-1]+.25*a[2:]
        a=b
    return a
def tailor(X,FW,out,kind,neck_y,body):
    """out: outward direction at every cloth point"""
    m=trimesh.Trimesh(X,FW,process=False); ray=RayMeshIntersector(m); T=cKDTree(X); P,FF,NN,UU,FL=[],[],[],[],[]; tot=0
    def add(p,f,flag=0,uv=None):
        nonlocal tot
        p=np.asarray(p,float); f=np.asarray(f,int); n=trimesh.Trimesh(p,f,process=False).vertex_normals.copy(); o=out[T.query(p)[1]]
        if (np.einsum('ij,ij->i',n,o)).mean()<0: f=f[:,::-1]; n=-n
        P.append(p); FF.append(f+tot); NN.append(n); FL.append(np.full((len(p),1),flag,np.float32)); UU.append(uv if uv is not None else p[:,:2]); tot+=len(p)
    def grid(a,flag=0,edge=None):
        r,c=a.shape[:2]; i=np.arange(r*c).reshape(r,c); f=np.concatenate([np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:]],-1).reshape(-1,3),np.stack([i[:-1,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,3)]); add(a.reshape(-1,3),f,flag)
        if edge is not None: FL[-1]=np.where(edge,.3,FL[-1].reshape(r,c)).reshape(-1,1).astype(np.float32)
    def front(xs,ys):      # the cloth surface seen from the front
        o=np.c_[np.ravel(xs),np.ravel(ys),np.full(np.size(xs),1.)]; L,ri,_=ray.intersects_location(o,np.tile([0,0,-1.],(len(o),1)),multiple_hits=False); z=np.full(len(o),np.nan); z[ri]=L[:,2]; return z.reshape(np.shape(xs))
    def panel(cx,cy,w,h,lift,ang=0,rows=14,cols=9):      # a flat piece laid on the cloth, with a small step at its edges
        u=np.r_[-w/2,-w/2+.0012,np.linspace(-w/2+.004,w/2-.004,cols),w/2-.0012,w/2]; v=np.r_[-h/2,-h/2+.0012,np.linspace(-h/2+.004,h/2-.004,rows),h/2-.0012,h/2]; U_,V_=np.meshgrid(u,v); c,s=np.cos(ang),np.sin(ang); x=cx+U_*c-V_*s; y=cy+U_*s+V_*c
        z=front(x,y); bad=np.isnan(z); z[bad]=np.nanmean(z); z0=z.copy()
        for _ in range(3): z[1:-1,1:-1]=np.maximum(z0[1:-1,1:-1],.2*(z[:-2,1:-1]+z[2:,1:-1]+z[1:-1,:-2]+z[1:-1,2:]+z[1:-1,1:-1]))
        l=np.full(z.shape,lift); l[[0,-1]]=-.001; l[:,[0,-1]]=-.001; ed_=l<0; grid(np.dstack([x,y,z+l]),0,ed_); return x,y,z+l
    # neck edge, in order, starting at the middle of the front
    e=np.sort(np.vstack([FW[:,[0,1]],FW[:,[1,2]],FW[:,[2,0]]]),1); u,c=np.unique(e,axis=0,return_counts=True); b=u[c==1]; b=b[(X[b][:,:,1].min(1)>neck_y-.1)&(np.abs(X[b][:,:,0]).max(1)<.16)]; pts=X[np.unique(b)]; cen=np.array([0,0,(pts[:,2].min()+pts[:,2].max())/2]); th=np.arctan2(pts[:,0],pts[:,2]-cen[2]); M=121; tt=np.linspace(-np.pi,np.pi,M)   # 0 = front
    def ringat(t):
        d=np.abs((th-t+np.pi)%(2*np.pi)-np.pi); w=np.exp(-(d/.10)**2); return (pts*w[:,None]).sum(0)/w.sum()
    fy=ringat(0.)[1]; hem=X[(np.abs(X[:,0])<.03)&(X[:,2]>cen[2]+.02)][:,1].min()
    # button front
    ys=np.linspace(hem+.001,fy-.001,110); w=.017; xs=np.array([-w,-w+.001,-w/2,0,w/2,w-.001,w]); XS,YS=np.meshgrid(xs,ys); Z=front(XS,YS); col=np.nanmean(Z,1); Z=np.where(np.isnan(Z),np.nanmean(Z,1,keepdims=True),Z); Z=np.where(np.isnan(Z),np.nanmean(Z),Z); S=np.stack([smooth1(Z[:,j],10) for j in range(7)],1); Z=np.maximum(Z,S); lift=np.array([-.0008,.0026,.003,.003,.003,.0026,-.0008]); G=np.dstack([XS,YS,Z+lift]); grid(G,0,np.broadcast_to(lift<0,Z.shape))
    nb=5 if kind=='coach' else 6; r=.0075 if kind=='coach' else .0058
    for y in np.linspace(fy-.03,hem+(.075 if kind=='coach' else .09),nb):
        i=np.abs(ys-y).argmin(); c0=G[i,3]; tn=G[min(i+3,109),3]-G[max(i-3,0),3]; tn/=np.linalg.norm(tn); nrm=np.cross([1.,0,0],tn); nrm=nrm if nrm[2]>0 else -nrm; a=np.linspace(0,2*np.pi,20,endpoint=False); ring=lambda R,h:c0+nrm*h+np.outer(np.cos(a)*R,[1.,0,0])+np.outer(np.sin(a)*R,tn)
        q=np.vstack([ring(r,-.0005),ring(r,.0014),ring(r*.86,.0022),ring(r*.68,.0016),[c0+nrm*.0015]]); f=[]
        for k in range(3):
            for j in range(20): j2=(j+1)%20; f+=[[k*20+j,k*20+j2,k*20+20+j2],[k*20+j,k*20+20+j2,k*20+20+j]]
        f+=[[60+j,60+(j+1)%20,80] for j in range(20)]; add(q,f,1)
    # pockets
    if kind=='coach':
        for s in (1,-1): panel(s*.115,hem+.17,.02,.15,.0028,-s*.28,18,4)
    else: panel(.088,fy-.16,.105,.125,.0022); panel(-.088,fy-.16,.105,.125,.0022); [panel(s*.088,fy-.105,.109,.036,.0045,0,6,9) for s in (1,-1)]
    # collar: a stand up the neck, folded over, then laid down on the shoulders
    gap0=.055; t=np.linspace(gap0,2*np.pi-gap0,97); t=np.where(t>np.pi,t-2*np.pi,t); base=np.array([ringat(a) for a in t]); base=smooth1(base,6); R=base-cen; R[:,1]=0; R/=np.linalg.norm(R,axis=1,keepdims=True); up=np.array([0,1.,0]); f_=np.cos(t)*.5+.5     # 1 at the front, 0 at the back
    sh=.030-.010*f_**3; L=.052+(.030 if kind=='coach' else .024)*f_**4; rows=[base-R*.001-up*.004]
    dn=cKDTree(body).query(base+up*sh[:,None])[0]; lean=np.clip(dn-.013,.004,.04); lean=np.convolve(np.r_[[lean[0]]*6,lean,[lean[-1]]*6],np.ones(13)/13,'valid')      # the stand leans in towards the neck
    for h in (.35,.7,1.): rows.append(base+up*(sh*h)[:,None]-R*(lean*h)[:,None])
    crest=rows[-1]; rows.append(crest+up*.0035+R*.0025); rows.append(crest+up*.003+R*.0065); q=rows[-1]; n=12; side=np.sign(t)[:,None]*np.array([1.,0,0])
    for k in range(n):
        d=-up*.86+R*(.38+.25*f_)[:,None]+side*(.45*f_**6)[:,None]; d/=np.linalg.norm(d,axis=1,keepdims=True); q=q+d*(L/n)[:,None]
        for _ in range(4):
            dd,i=T.query(q,k=6); o=out[i].mean(1); o/=np.linalg.norm(o,axis=1,keepdims=True); sd=np.einsum('nkj,nj->nk',q[:,None]-X[i],o).mean(1); q=q+o*(np.where(sd<.0055,np.clip(.0055-sd,0,.02),-.25*np.clip(sd-.0055,0,.012)*(k>3))*(dd[:,0]<.035))[:,None]
        q=smooth1(q,2); rows.append(q)
    r_=np.stack(rows); ed_=np.zeros(r_.shape[:2],bool); ed_[-1]=True; ed_[4:,0]=ed_[4:,-1]=True; grid(r_,0,ed_)
    return np.vstack(P),np.vstack(FF),np.vstack(NN),np.vstack(UU),np.vstack(FL)
