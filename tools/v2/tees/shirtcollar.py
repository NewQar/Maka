"""A pressed shirt collar built on the fitted neckline: stand, rolled fold, leaf with real points. Same grid for both figures, so one UV sheet serves both."""
from core import *
from scipy.ndimage import gaussian_filter1d
NU,TH=91,.0032
LEAN=[.30,.2]   # everywhere, extra at the sides; how far the stand tips in towards the neck
ROW=None
def rows():
    """profile parameter: list of (kind, value) from the neck seam up the stand, over the fold and down the leaf"""
    return [('s',q) for q in(-.10,.2,.5,.8,1.)]+[('f',q) for q in(.2,.4,.6,.8,1.)]+[('l',q) for q in np.linspace(.08,1,12)]
def lengths(u):
    """stand height and leaf depth along the neckline, u in -1..1 (0 = centre back)"""
    a=abs(u); return .037-.013*a**2, .050+.020*smooth(.45,1,a)
def build(nk,V,N,bodyG=None,gap=.0036,slant=.030):
    """nk: neckline points ordered one front end -> other front end. V,N garment surface to rest on. returns mid surface grid (rows,NU,3)"""
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(nk,axis=0),axis=1))]; q=np.linspace(0,d[-1],NU); P=np.stack([np.interp(q,d,nk[:,k]) for k in range(3)],1); P0=P.copy(); P=np.stack([gaussian_filter1d(P[:,k],4,mode='nearest') for k in range(3)],1); w=smooth(0,.08,np.minimum(q,d[-1]-q)/d[-1])[:,None]; P=P0*(1-w)+P*w; T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); T=np.stack([gaussian_filter1d(T[:,k],5,mode='nearest') for k in range(3)],1); T/=np.linalg.norm(T,axis=1,keepdims=True)
    up=np.array([0,1.,0]); o=np.cross(T,up); o/=np.linalg.norm(o,axis=1,keepdims=True); c=P.mean(0); 
    if ((P-c)*o).sum()<0: o=-o
    u=np.linspace(-1,1,NU); hs,ll=lengths(u); st=np.cross(o,T); st/=np.linalg.norm(st,axis=1,keepdims=True); st*=np.sign(st[:,1])[:,None]; a_=abs(u); st=st-o*((LEAN[0]+LEAN[1]*np.exp(-((a_-.45)/.22)**2))*(1-.6*a_**4))[:,None]; st/=np.linalg.norm(st,axis=1,keepdims=True)
    S=lambda k:P+st*(hs*k)[:,None]; R=.0046; top=S(1.); G=[]; 
    t=cKDTree(V); ang=np.radians(np.arange(5,120,2.5)); s=np.linspace(.15,1,9); best=np.full(NU,ang[0]); done=np.zeros(NU,bool); e=np.sign(u)*smooth(.80,1,abs(u))*slant; dirT=T
    fold0=top+o*(2*R)   # where the leaf starts
    for a in ang[::-1]:   # from lying flat inwards to standing out: take the lowest leaf that clears the cloth
        dr=o*np.cos(a)-st*np.sin(a); ok=np.ones(NU,bool)
        for z in s:
            X=fold0+dr*(ll*z)[:,None]+dirT*(e*z)[:,None]; dd,j=t.query(X,k=3); h=(((X[:,None]-V[j])*N[j]).sum(2)).min(1); ok&=(h>gap)|(dd[:,0]>.045)
        new=ok&~done; best[new]=a; done|=ok
    best=np.where(done,best,ang[0]); m=np.minimum(gaussian_filter1d(np.minimum.reduce([np.roll(best,k) if 0 else np.interp(np.arange(NU)+k,np.arange(NU),best) for k in(-3,-1,0,1,3)]),5,mode='nearest'),best+.05); best=gaussian_filter1d(m,2.5,mode='nearest'); print('  collar leaf angle deg: back %.0f side %.0f front %.0f'%tuple(np.degrees(best[[NU//2,NU//4,4]])),'cleared',done.mean().round(2))
    dr=o*np.cos(best)[:,None]-st*np.sin(best)[:,None]
    for k,z in rows():
        if k=='s': G.append(S(z))
        elif k=='f': a=np.pi*(1-z); G.append(top+o*R+o*(R*np.cos(a))+st*(R*np.sin(a)))
        else: bow=.0025*np.sin(np.pi*z); G.append(fold0+dr*(ll*z)[:,None]+dirT*(e*z)[:,None]+st*bow)
    G=np.array(G); lr=[i for i,(k,z) in enumerate(rows()) if k=='l']
    for _ in range(3):   # let the leaf settle down on to the cloth, evenly along its length
        z=np.array([rows()[i][1] for i in lr]); X=G[lr].reshape(-1,3); dd,j=t.query(X,k=4); wt=1/np.maximum(dd,1e-4)**2; wt/=wt.sum(1,keepdims=True); nn=(N[j]*wt[...,None]).sum(1); h=(((X[:,None]-V[j])*N[j]).sum(2)*wt).sum(1).reshape(len(lr),NU); nn=nn.reshape(len(lr),NU,3); e_=gaussian_filter1d(np.clip(h[-1]-gap,-.004,.012),4,mode='nearest'); low=gaussian_filter1d(np.maximum(gap*.8-h,0),2,axis=1,mode='nearest'); mv=-(z**1.5)[:,None]*np.maximum(e_,0)[None]*.7+low; mv=gaussian_filter1d(gaussian_filter1d(mv,4,axis=1,mode='nearest'),1.2,axis=0,mode='nearest'); nn=np.stack([gaussian_filter1d(nn[...,c_],6,axis=1,mode='nearest') for c_ in range(3)],-1); G[lr]+=mv[...,None]*nn
    for i in lr: G[i]=np.stack([gaussian_filter1d(G[i][:,c_],1.5,mode='nearest') for c_ in range(3)],1)*.8+G[i]*.2
    return G
def flat():
    """UV of the grid in metres (u round the neck, v from the seam), and grid triangles"""
    u=np.linspace(-1,1,NU); hs,ll=lengths(u); v=[]; L=.42
    for k,z in rows(): v.append({'s':.027*z,'f':.027+.011*z,'l':.038+.072*z}[k])
    U=np.stack([np.repeat((u*L/2)[None],len(v),0),np.repeat(np.array(v)[:,None],NU,1)],-1); I=np.arange(len(v)*NU).reshape(len(v),NU); a,b,c,d=I[:-1,:-1].ravel(),I[:-1,1:].ravel(),I[1:,:-1].ravel(),I[1:,1:].ravel(); return U.reshape(-1,2),np.vstack([np.c_[a,b,d],np.c_[a,d,c]])
def solid(G,th=TH):
    """grid -> closed shell with softly rounded rims. returns V,N,F,grid index of each vertex (for UVs)"""
    m,n=G.shape[:2]; du=np.gradient(G,axis=1); dv=np.gradient(G,axis=0); N=np.cross(du,dv); N/=np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-9); I=np.arange(m*n).reshape(m,n); c=G[-1].mean(0)-G[0].mean(0)
    out=N if ((G[-1]-G.reshape(-1,3).mean(0))*N[-1]).sum()>0 else -N; P=[(G+out*th/2).reshape(-1,3),(G-out*th/2).reshape(-1,3)]; Nn=[out.reshape(-1,3),-out.reshape(-1,3)]; idx=[I.ravel(),I.ravel()]
    _,F=flat(); a=P[0]; s=np.einsum('ij,ij->i',np.cross(a[F[:,1]]-a[F[:,0]],a[F[:,2]]-a[F[:,0]]),Nn[0][F[:,0]]).sum()>0; F1=F if s else F[:,::-1]; Fs=[F1,F1[:,::-1]+m*n]; o=2*m*n
    rim=np.r_[I[:,0],I[-1,1:],I[::-1,-1][1:]]; g=G.reshape(-1,3)[rim]; on=out.reshape(-1,3)[rim]; inn=np.r_[(G[:,0]-G[:,1]),(G[-1]-G[-2])[1:-1] if 0 else (G[-1]-G[-2])[1:],(G[:,-1]-G[:,-2])[::-1][1:]]; inn/=np.maximum(np.linalg.norm(inn,axis=1,keepdims=True),1e-9)
    k=len(rim); R=[]; 
    for t in(0,45,90,135,180): t=np.radians(t); R.append((g+on*np.cos(t)*th/2+inn*np.sin(t)*th/2*.9,on*np.cos(t)+inn*np.sin(t)))
    for r in range(4): i=np.arange(k-1); a_,b_,c_,d_=o+r*k+i,o+r*k+i+1,o+(r+1)*k+i,o+(r+1)*k+i+1; Fs+=[np.c_[a_,b_,d_],np.c_[a_,d_,c_]]
    P+= [r[0] for r in R]; Nn+=[r[1] for r in R]; idx+=[rim]*5; P=np.vstack(P); Nn=np.vstack(Nn); Nn/=np.maximum(np.linalg.norm(Nn,axis=1,keepdims=True),1e-9); rf=np.vstack(Fs[2:]); s=np.einsum('ij,ij->i',np.cross(P[rf[:,1]]-P[rf[:,0]],P[rf[:,2]]-P[rf[:,0]]),Nn[rf].sum(1)).sum()>0; F=np.vstack(Fs[:2]+[rf if s else rf[:,::-1]]); return P,Nn,F,np.concatenate(idx)
