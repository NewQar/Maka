"""python3 sim.py <style> <fig>: sew the flat pattern on the figure and let it hang. -> /home/claude/work/pants/sim-<style>-<fig>.npz"""
import sys,os,time,ctypes,numpy as np; sys.path.insert(0,'/home/claude/work/shared'); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from pattern import *; from makaglb import load_rig
from scipy.spatial import ConvexHull
import trimesh
WD='/home/claude/work/pants/'; LIB=ctypes.CDLL(WD+'cloth.so')
def periodic(x,y,xi): i=np.argsort(x); return np.interp(xi,x[i],y[i],period=2*np.pi)
def waist_ring(fig,off,ys,n=720):
    """hull of the body slice at height ys(theta) pushed out by off. theta: 0 = front, + towards x>0."""
    r=load_rig(fig); V=r['V']; m=trimesh.Trimesh(V,r['F'],process=False); th=np.linspace(-np.pi,np.pi,n,endpoint=False); B=BODY[fig]; zc=.0
    Y=np.linspace(min(ys(0.),ys(np.pi))-.01,max(ys(0.),ys(np.pi))+.01,9); T=[]
    for y in Y:
        P=np.vstack([c for c in m.section([0,1,0],[0,y,0]).discrete if abs(np.asarray(c)[:,0].mean())<.08])[:,[0,2]]; P=P[ConvexHull(P).vertices]
        from matplotlib.path import Path
        # polar radius of hull by ray casting
        d=np.c_[np.sin(th),np.cos(th)]; A=P-[0,zc]; Bq=np.roll(A,-1,0); e=Bq-A; den=d[:,None,0]*e[None,:,1]-d[:,None,1]*e[None,:,0]; t=(A[None,:,0]*e[None,:,1]-A[None,:,1]*e[None,:,0])/np.where(abs(den)<1e-9,1e-9,den); s=(A[None,:,0]*d[:,None,1]-A[None,:,1]*d[:,None,0])/np.where(abs(den)<1e-9,1e-9,den); t=np.where((s>=-1e-6)&(s<=1+1e-6)&(t>0),t,0); T.append(t.max(1))
    T=np.array(T); y=np.array([ys(a) for a in th]); j=np.clip((y-Y[0])/(Y[1]-Y[0]),0,len(Y)-1.001); i=j.astype(int); f=j-i; k=np.arange(n); rad=T[i,k]*(1-f)+T[i+1,k]*f
    from scipy.ndimage import gaussian_filter1d; rad=gaussian_filter1d(rad,14,mode='wrap')+off
    return th,np.c_[rad*np.sin(th),y,rad*np.cos(th)+zc]
def seam_y(fig,h=0.):
    B=BODY[fig]; a,b=B['wf']+h,B['wb']+h; return lambda t:(a+b)/2+(a-b)/2*np.cos(t)
def half(P,th,share=.478):
    """split the ring into front-left.. : returns function(side sign, which, t 0..1 from centre to side seam) -> points"""
    n=len(th); ang=np.linspace(0,np.pi,361); out={}
    for s in(1,-1):
        Q=np.c_[[periodic(th,P[:,k],s*ang) for k in range(3)]].T; d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; L=d[-1]
        out[s]=(Q,d,L)
    def g(s,w,t):
        Q,d,L=out[s]; a=np.asarray(t)*share*L if w=='f' else L-np.asarray(t)*(1-share)*L; return np.c_[[np.interp(a,d,Q[:,k]) for k in range(3)]].T
    return g,out[1][2]*share,out[1][2]*(1-share)
def grids(style,fig):
    cr=BODY[fig]['crotch']-STY[style]['drop']; th,P=waist_ring(fig,.0075,seam_y(fig)); g,wf,wb=half(P,th); ps={}
    sidey=np.interp(g(1,'f',[1.])[0,1],[0,9],[0,9])
    for w,ww,c in(('f',wf,BODY[fig]['wf']),('b',wb,BODY[fig]['wb'])): ps[w]=panel(style,fig,w,ww,(c-cr,sidey-cr))
    return ps,g,cr
def build(style,fig):
    ps,g,cr=grids(style,fig); C={'f':CF,'b':CB}; ID={}; n=0
    for s in(1,-1):
        for w in 'fb': ID[s,w]=np.arange((R+1)*(C[w]+1)).reshape(R+1,C[w]+1)+n; n+=ID[s,w].size
    P=np.arange(n)
    def weld(a,b):
        for x,y in zip(a.ravel(),b.ravel()):
            while P[x]!=x:x=P[x]
            while P[y]!=y:y=P[y]
            P[max(x,y)]=min(x,y)
    for s in(1,-1): weld(ID[s,'f'][:,-1],ID[s,'b'][:,-1]); weld(ID[s,'f'][:RC+1,0],ID[s,'b'][:RC+1,0])
    for w in 'fb': weld(ID[1,w][RC:,0],ID[-1,w][RC:,0])
    for i in range(n):
        while P[P[i]]!=P[i]: P[i]=P[P[i]]
    u,inv=np.unique(P,return_inverse=True); ID={k:inv[v] for k,v in ID.items()}; N=len(u)
    # triangles + flat shape per corner
    F=[];U=[]
    for (s,w),I in ID.items():
        Y=ps[w][1]; a,b,c,d=I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]; ya,yb,yc,yd=Y[:-1,:-1],Y[:-1,1:],Y[1:,1:],Y[1:,:-1]; ch=(np.add.outer(np.arange(R),np.arange(C[w]))%2==0)
        for m,t in((ch,((a,b,c),(ya,yb,yc))),(ch,((a,c,d),(ya,yc,yd))),(~ch,((a,b,d),(ya,yb,yd))),(~ch,((b,c,d),(yb,yc,yd)))):
            f=np.stack([x[m] for x in t[0]],-1); y=np.stack([x[m] for x in t[1]],1); 
            if (s==1)!=(w=='f'): f=f[:,::-1]; y=y[:,::-1]
            F.append(f);U.append(y)
    F=np.vstack(F);U=np.vstack(U); return ps,g,cr,ID,F,U,N
def legaxis(fig,y):
    V=load_rig(fig)['V']; V=V[(V[:,0]>.004)&(V[:,0]<.21)]; Y=np.linspace(.12,.86,30); c=[]
    for t in Y: q=V[abs(V[:,1]-t)<.015]; c.append([(q[:,0].min()+q[:,0].max())/2,(q[:,2].min()+q[:,2].max())/2])
    c=np.array(c); return np.interp(y,Y,c[:,0]),np.interp(y,Y,c[:,1])
def start(style,fig,ps,g,cr,ID,N):
    X=np.zeros((N,3)); B=BODY[fig]; sc=B['sc']; ring={}
    for (s,w),I in ID.items():
        Y=ps[w][0]; n=I.shape[1]-1; t=np.linspace(0,1,n+1); oth=ps['b' if w=='f' else 'f'][0]; top=g(1,w,t); 
        wid=lambda G:np.linalg.norm(np.diff(G,axis=1),axis=-1).sum(1); per=wid(Y)+wid(oth); fr=wid(Y)/per
        Q=np.zeros((R+1,n+1,3)); y=cr+Y[...,1]; vside=cr+np.r_[Y[:,-1,1]]
        xc,zc=legaxis(fig,np.minimum(y[:,0],.84*sc)); rad=per/2/np.pi
        rsv=[.60,.62]; xo_ring=top[-1,0]; zo_ring=top[-1,2]
        sg=1 if w=='f' else -1
        # crotch/centre path in the x=0 plane
        zt=top[0,2]; yt=top[0,1]
        path=bez((0,cr),(zt*.55,cr+.01),(zt*1.02,cr+.05),(zt,yt)) if w=='f' else np.vstack([bez((0,cr),(-.09,cr-.01),(-.142*sc,cr+.05),(-.14*sc,B['hy']))[:-1],bez((-.14*sc,B['hy']),(-.14*sc,B['hy']+.04),(zt,yt-.02),(zt,yt))])
        J=resample(path,RT+1)
        for r in range(R+1):
            if r<=RC:
                kk=np.clip((r-(RC-14))/14,0,1)**2; k=kk; a=rad[r]; ph=np.pi*fr[r]; A=np.pi/2-sg*0; an=np.linspace(-ph,ph,n+1) # angle from +/-z, inner(-)->outer(+)
                x=xc[r]+a*np.sin(an); z=zc[r]+sg*a*np.cos(an); xi=x[0]; x=x-(xi*(k)+(1-k)*min(0,xi-.006))*(1-t); z=z+(-z[0]*k)*(1-t); Q[r]=np.c_[x,y[r],z]
            else:
                h=(r-RC)/RT; L=J[r-RC]; a=rad[RC]; xb=xc[RC]+a*.97; xo=xb*(1-h)+xo_ring*h if h>.0 else xb; xo=max(xo,xo_ring); zo=zo_ring*h+zc[RC]*(1-h)*0; ph=t*np.pi/2; bul=a*np.clip(1-h*2.2,0,1)**1.5
                Q[r]=np.c_[xo*np.sin(ph),L[1]*(1-t)+vside[r]*t,zo+(L[0]-zo)*np.cos(ph)+sg*bul*np.sin(np.pi*t)]
        Q[R]=top; Q[...,0]*=s
        if s<0: q=g(-1,w,t); Q[R]=q
        yh=Q[:,:,1].min(); yy=Q[...,1]; Q[...,1]=np.where(yy<.45,.45-(.45-yy)*(.45-.135)/max(.45-yh,.05),yy) if yh<.3 else yy
        X[I]=Q
    return X
def topo(F,U,N,ID,B,style):
    # edges
    e=np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); L=np.r_[np.linalg.norm(U[:,1]-U[:,0],axis=1),np.linalg.norm(U[:,2]-U[:,1],axis=1),np.linalg.norm(U[:,0]-U[:,2],axis=1)]
    d=np.vstack([U[:,1]-U[:,0],U[:,2]-U[:,1],U[:,0]-U[:,2]]); bias=np.minimum(abs(d[:,0]),abs(d[:,1]))/np.maximum(abs(d[:,0]),abs(d[:,1]))
    es=np.sort(e,1); u,ix,inv,ct=np.unique(es,axis=0,return_index=True,return_inverse=True,return_counts=True); inv=inv.ravel(); l=np.bincount(inv,L)/ct; bias=np.bincount(inv,bias)/ct
    # hinges
    T=np.tile(np.arange(len(F)),3); opp=np.r_[F[:,2],F[:,0],F[:,1]]; 
    a1=U[:,1]-U[:,0]; a2=U[:,2]-U[:,0]; A=abs(a1[:,0]*a2[:,1]-a1[:,1]*a2[:,0])/2
    def cot(p,q): return (p*q).sum(1)/np.maximum(abs(p[:,0]*q[:,1]-p[:,1]*q[:,0]),1e-12)
    ca=np.stack([cot(U[:,1]-U[:,0],U[:,2]-U[:,0]),cot(U[:,2]-U[:,1],U[:,0]-U[:,1]),cot(U[:,0]-U[:,2],U[:,1]-U[:,2])],1); st=np.r_[ca[:,0],ca[:,1],ca[:,2]]; en=np.r_[ca[:,1],ca[:,2],ca[:,0]]
    o=np.argsort(inv,kind='stable'); si=inv[o]; two=np.where((si[1:]==si[:-1]))[0]; i0,i1=o[two],o[two+1]
    sw=lambda i:(e[i,0]!=u[inv[i],0]); c0=lambda i:np.where(sw(i),en[i],st[i]); c1=lambda i:np.where(sw(i),st[i],en[i])
    H=np.c_[u[inv[i0]],opp[i0],opp[i1]]; c01,c03=c0(i0),c1(i0); c02,c04=c0(i1),c1(i1); K=np.c_[c03+c04,c01+c02,-c01-c03,-c02-c04]; Ar=A[T[i0]]+A[T[i1]]; le=l[inv[i0]]
    va=np.bincount(F.ravel(),np.repeat(A/3,3),N); return u,l,bias,H,K,Ar,le,va
MAT={'cargo':dict(rho=.33,B=2.2e-4,k=2500.,shear=80.),'shorts':dict(rho=.31,B=2.6e-4,k=2500.,shear=60.),'pants':dict(rho=.31,B=1.7e-4,k=2500.,shear=60.),'jeans':dict(rho=.46,B=6e-4,k=3000.,shear=160.),'wide':dict(rho=.30,B=1.4e-4,k=2500.,shear=50.)}
def run(style,fig,secs=(.4,1.6,1.0),sub=1500,verbose=True,B=None,preview=False):
    ps,g,cr,ID,F,U,N=build(style,fig); X=start(style,fig,ps,g,cr,ID,N); M=dict(MAT[style]); 
    if B: M['B']=B
    E,l,bias,H,K,Ar,le,va=topo(F,U,N,ID,M['B'],style); rng=np.random.default_rng(3 if fig=='tall' else 5)
    m=va*M['rho']; Bv=np.full(N,1.); 
    seam=np.zeros(N,bool)
    for s in(1,-1): seam[ID[s,'f'][:,-1]]=seam[ID[s,'f'][:RC+1,0]]=seam[ID[s,'f'][RC:,0]]=seam[ID[s,'b'][RC:,0]]=True
    hem=np.zeros(N,bool); 
    for k in ID: hem[ID[k][:4]]=True
    m[seam]*=1.8; m[hem]*=2.6; Bv[seam]=5 if style=='jeans' else 3; Bv[hem]=2.2
    ea=1/(M['k']*(1-bias)+M['shear']*bias)*np.ones(len(l)); ea=ea.astype(np.float32)
    ls=l.copy(); both=seam[E].all(1); sh=.985 if style=='jeans' else .993; ls[both&~hem[E].any(1)]*=sh
    hb=M['B']*np.sqrt(Bv[H[:,2]]*Bv[H[:,3]])*np.maximum(Bv[H[:,0]],Bv[H[:,1]])**.0; ha=Ar/(3*hb); hc=np.zeros(len(H))
    if STY[style]['crease']:
        for s in(1,-1):
            for w in 'fb':
                I=ID[s,w]; c=I.shape[1]//2; col=set(I[2:RC-4 if w=='f' else RC-4,c].tolist()); z=np.array([a in col and b in col for a,b in H[:,:2]]); hc[z]=le[z]*2*np.sin(np.radians(26)/2); ha[z]/=3
    w=1/m; pin=np.zeros(N,bool); 
    for k in ID: pin[ID[k][R]]=True
    w[pin]=0; side=np.zeros(N,np.int8)
    for (s,_),I in ID.items(): side[I[:RC]]=s
    for ww in 'fb': pass
    d=np.load(WD+f'sdf-{fig}.npz'); S=d['D']
    # 2-ring exclusion
    from scipy.sparse import coo_matrix
    A=coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),(N,N)).tocsr(); A=A+A.T; A2=(A@A+A).tocsr(); A2.sort_indices()
    pe=rng.permutation(len(E)); ph=rng.permutation(len(H)); f=lambda a:np.ascontiguousarray(a,np.float32); i32=lambda a:np.ascontiguousarray(a,np.int32); P=ctypes.c_void_p; pt=lambda a:a.ctypes.data_as(P); fl=ctypes.c_float
    p=f(X+rng.normal(0,.0004,X.shape)*(~pin[:,None])); v=np.zeros_like(p); w=f(w); E2,l2,e2=i32(E[pe]),f(ls[pe]),f(ea[pe]); H2,K2,a2,c2=i32(H[ph]),f(K[ph]),f(ha[ph]),f(hc[ph]); nb,ni=i32(A2.indptr),i32(A2.indices); D=np.ascontiguousarray(S); sn=i32(d['n']); so=f(d['o']); 
    if verbose: print(style,fig,'verts',N,'tris',len(F),'mass kg',m.sum().round(2))
    for secs_,grav,damp,sd,mu,vm in((secs[0],3.,9.,0.,.0,1.5),(secs[1],9.8,2.5,.0055,.25,2.5),(secs[2],9.8,7.,.0055,.5,.6),(.35,9.8,25.,.0055,.8,.2)):
        t=time.time(); LIB.run(N,pt(p),pt(v),pt(w),len(E),pt(E2),pt(l2),pt(e2),len(H),pt(H2),pt(K2),pt(a2),pt(c2),pt(D),pt(sn),pt(so),fl(float(d['h'])),fl(.0055),fl(mu),pt(side),fl(.004),fl(.005),int(secs_*sub),fl(1/sub),fl(grav),fl(damp),fl(sd),pt(nb),pt(ni),fl(vm),1)
        q=np.linalg.norm(p[E[:,0]]-p[E[:,1]],axis=1)/l; 
        if verbose: print(f'  {secs_}s took {time.time()-t:.1f}s  strain p1/50/99 {np.percentile(q,[1,50,99]).round(3)} speed {np.linalg.norm(v,axis=1).mean():.3f} hem y {min(p[ID[k][0],1].min() for k in ID):.3f}..{max(p[ID[k][0],1].max() for k in ID):.3f}',flush=True)
    out=dict(V=p,F=F,ps=ps,ID=ID); np.savez(WD+f'sim-{style}-{fig}.npz',V=p,F=F,**{f'ID{s}{w}':I for (s,w),I in ID.items()},Xf=ps['f'][0],Xb=ps['b'][0],Yf=ps['f'][1],Yb=ps['b'][1],cr=cr); return out
if __name__=='__main__': run(sys.argv[1],sys.argv[2])
