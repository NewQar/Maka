"""Post-process for biker-*.glb: new ribbed cuffs that hug the wrist, and a waistband that turns in instead of flaring.
Reads the file as the layers worker left it (kept in work/hatshoe/biker-orig) and writes public/models/v2/biker-*.glb. All parts and attributes stay."""
from hatlib import *; from trimesh.ray.ray_pyembree import RayMeshIntersector
from scipy.sparse.csgraph import connected_components; from scipy.sparse import coo_matrix
import glob
det=np.asarray(Image.open(OUT+'biker-detail.webp').convert('L')).astype(float); nrm=np.asarray(Image.open(OUT+'biker-nrm.webp').convert('RGB')).astype(float)
flat=(det>235)&(abs(nrm-[128,128,255]).max(2)<4); dt=distance_transform_edt(flat); iy,ix=np.unravel_index(dt.argmax(),dt.shape); PLAIN=((ix+.5)/det.shape[1],(iy+.5)/det.shape[0]); print('plain texel',np.round(PLAIN,3),'clear px',dt.max().round(1))
def comp(V,F):
    u,inv=np.unique(V.round(4),axis=0,return_inverse=True); inv=inv.ravel(); G=inv[F]; n,l=connected_components(coo_matrix((np.ones(G.size),(G.ravel(),np.roll(G,1,1).ravel())),shape=(len(u),)*2),directed=False); return l[inv]
def cuff(P,rig,s):
    names=[str(n) for n in rig['names']]; H=dict(zip(names,rig['H'])); B,BF=rig['V'].astype(float),rig['F'].astype(int); arm=[names.index(b+s) for b in('fore','hand')]
    dom=lambda J,W:np.isin(J[np.arange(len(J)),W.argmax(1)].astype(int),arm)
    a=H['fore'+s]-H['hand'+s]; a/=np.linalg.norm(a); sg=np.sign(H['hand'+s][0])
    S=np.vstack([p['POSITION'][dom(p['JOINTS_0'],p['WEIGHTS_0'])] for p in P if p['name'] in('cloth','panel')]).astype(float); S=S[S[:,0]*sg>.12]; S=np.vstack([S]+[trimesh.sample.sample_surface(trimesh.Trimesh(p['POSITION'],p['F'][(dom(p['JOINTS_0'],p['WEIGHTS_0'])&(p['POSITION'][:,0]*sg>.12))[p['F']].all(1)],process=False),60000,seed=1)[0] for p in P if p['name'] in('cloth','panel')]); ba=dom(rig['J'],rig['W']); bf=BF[ba[BF].all(1)]; R=RayMeshIntersector(trimesh.Trimesh(B,bf,process=False))
    o=H['hand'+s].copy(); h=(S-o)@a; o=o+a*(h.min()+.012)
    for _ in range(3): h=(S-o)@a; q=S[abs(h)<.008]; d=q-o; d=d-np.outer(d@a,a); o=o+(d.max(0)+d.min(0))/2
    x=np.array([0,0,1.]); x-=a*(x@a); x/=np.linalg.norm(x); y=np.cross(a,x); d=S-o; h=d@a; phi=np.arctan2(d@y,d@x); r=np.hypot(d@x,d@y); NB=60; c=(np.arange(NB)+.5)/NB*TAU-np.pi
    he=np.array([h[abs((phi-t+np.pi)%TAU-np.pi)<.13].min() for t in c]); 
    M=np.c_[np.ones(NB),np.cos(c),np.sin(c)]; w=np.ones(NB)
    for _ in range(12): k=np.linalg.lstsq(M*w[:,None],he*w,rcond=None)[0]; e_=he-M@k; w=1/(1+(e_/.003)**2)
    print('  hem leaves its plane by mm',(abs(e_).max()*1e3).round(1)); he=.65*(M@k)+.35*gaussian_filter(np.minimum(he,M@k+.002),4,mode='wrap')
    near=lambda t,e:(abs((phi-t+np.pi)%TAU-np.pi)<.16)&(h<e+.010)&(h>e-.004); Rs=np.array([np.percentile(r[near(t,e)],60) if near(t,e).any() else np.nan for t,e in zip(c,he)]); Rs=np.where(np.isnan(Rs),np.nanmean(Rs),Rs); Rs=gaussian_filter(Rs,2,mode='wrap')
    RIB=46; n=RIB*4; t=np.linspace(-np.pi,np.pi,n+1); f=lambda A:np.interp(t,np.r_[c[-1]-TAU,c,c[0]+TAU],np.r_[A[-1],A,A[0]]); e,rs=f(he),f(Rs); D=np.cos(t)[:,None]*x+np.sin(t)[:,None]*y; L=.025
    def body(hh):
        O=o+a*hh[:,None]; l,i,_=R.intersects_location(O,D,multiple_hits=False); z=np.full(len(t),np.nan); z[i]=np.linalg.norm(l-O[i],axis=1); z=np.where(np.isnan(z),np.nanmedian(z),z); return gaussian_filter(z,3,mode='wrap')
    ribs=.00045*np.cos(t*RIB); rows=[]; ao_=[]; vv=[]
    for q in np.r_[-.005,-.0025,.0,.0012,.004,.008,.012,.016,.020,L-.0014]:
        b=body(e-q)+.0035; k=ss(.0,.015,q); rr=(rs-.0032-.25*max(-q,0))*(1-k)+b*k; rr=np.maximum(rr,b)+.0008*np.sin(np.pi*np.clip(q/L,0,1)); rows.append((rr+ribs*(1-.6*ss(L-.006,L,q)),e-q)); ao_.append(.35 if q<0 else .55+.45*ss(0,.006,q)); vv.append(q)
    rb,hb=rows[-1]; rb=rb-ribs*.4
    for g in np.linspace(0,np.pi,6)[1:]: rows.append((rb-.0013*(1-np.cos(g)),hb-.0013*np.sin(g))); ao_.append(1-.45*g/np.pi); vv.append(vv[-1]+.0008)
    for q in(.006,.014): rows.append((np.maximum(rb-.0026,body(hb+q)+.0006),hb+q)); ao_.append(.35); vv.append(vv[-1]+.006)
    X=np.array([o+a*hh[:,None]+D*rr[:,None] for rr,hh in rows]); F=gridP(X); Vv=X.reshape(-1,3); fn=np.cross(Vv[F[:,1]]-Vv[F[:,0]],Vv[F[:,2]]-Vv[F[:,0]]); m=len(F)*8//17; cen=Vv[F].mean(1)-o; cen-=np.outer(cen@a,a); outer=F.min(1)<8*(n+1)
    if (fn*cen)[outer].sum()<0: F=F[:,::-1]
    N=vnormals(Vv,F,1e-6); Ub=np.stack([np.repeat((t*.033)[None],len(rows),0),np.repeat(np.array(vv)[:,None],n+1,1)],-1).reshape(-1,2)
    ai=np.where(ba)[0]; dd,ii=cKDTree(B[ai]).query(Vv,k=6); wt=np.zeros((len(Vv),len(names))); 
    for k in range(6): np.add.at(wt,(np.arange(len(Vv))[:,None].repeat(4,1),rig['J'][ai[ii[:,k]]].astype(int)),rig['W'][ai[ii[:,k]]]/(dd[:,k:k+1]+.004))
    J=np.argsort(-wt,1)[:,:4]; Wt=np.take_along_axis(wt,J,1); Wt/=Wt.sum(1,keepdims=True)
    # does skin stay inside?
    O=np.repeat(o+a*np.array([-.018])[:,None],1,0); print('  cuff',s,'sleeve end radius mm',(rs.min()*1e3).round(1),(rs.max()*1e3).round(1),'cuff opening mm',(rb.min()*1e3).round(1),(rb.max()*1e3).round(1))
    return dict(POSITION=Vv,F=F,NORMAL=N,TEXCOORD_0=Ub,TEXCOORD_1=np.tile(PLAIN,(len(Vv),1)),JOINTS_0=J,WEIGHTS_0=Wt,_AO=np.repeat(np.array(ao_)[:,None],n+1,1).reshape(-1,1))
def waist(P,rig,fig):
    rb=[p for p in P if p['name']=='rib'][0]; V=rb['POSITION']; l=comp(V,rb['F']); w=max(np.unique(l),key=lambda i:(l==i).sum() if abs(V[l==i][:,0]).max()<.23 else 0); Q=V[l==w].astype(float); c0=np.array([0,(Q[:,2].max()+Q[:,2].min())/2]); th=lambda X:np.arctan2(X[:,0],X[:,2]-c0[1]); NB=72; c=(np.arange(NB)+.5)/NB*TAU-np.pi; wd=lambda A,t:abs((A-t+np.pi)%TAU-np.pi)
    q=th(Q); fil=lambda z:(lambda k:np.interp(np.arange(NB),np.r_[k-NB,k,k+NB],np.tile(z[k],3)))(np.where(~np.isnan(z))[0]); ed=lambda fn_:gaussian_filter(fil(np.array([fn_(Q[wd(q,t)<.12][:,1]) if (wd(q,t)<.12).any() else np.nan for t in c])),2,mode='wrap'); top,bot=ed(np.max),ed(np.min)
    I=lambda A,t:np.interp(t,np.r_[c[-1]-TAU,c,c[0]+TAU],np.r_[A[-1:],A,A[:1]] if A.ndim==1 else 0); names=[str(n) for n in rig['names']]; armj=[names.index(b+s) for b in('upper','fore','hand') for s in 'LR']
    tors=[(abs(p['POSITION'][:,0])<.235)&(~np.isin(p['JOINTS_0'][np.arange(len(p['JOINTS_0'])),p['WEIGHTS_0'].argmax(1)].astype(int),armj)) for p in P]
    A=np.vstack([p['POSITION'][k] for p,k in zip(P,tors)]).astype(float); at=th(A); ar=np.hypot(A[:,0],A[:,2]-c0[1]); u=(I(top,at)-A[:,1])/(I(top,at)-I(bot,at)); T=np.linspace(-.35,1,10); R=np.full((NB,len(T)),np.nan)
    for i,t in enumerate(c):
        for j,v in enumerate(T):
            k=(wd(at,t)<.09)&(abs(u-v)<.12); R[i,j]=np.percentile(ar[k],88) if k.sum()>1 else np.nan
    for i in range(NB): k=~np.isnan(R[i]); R[i]=np.interp(T,T[k],R[i][k])
    R=gaussian_filter(R,(1.2,.6),mode=('wrap','nearest')); r0=gaussian_filter(R[:,2],3.0,mode='wrap')       # the line just above the band's seam
    # what must stay inside: the figure and its trousers
    lim=np.zeros(NB); B=rig['V']; X=np.vstack([B[(abs(B[:,0])<.2)]]); X=X[(X[:,1]>bot.min()-.005)&(X[:,1]<top.max())&(abs(X[:,0])<.2)]; xt=th(X); xr=np.hypot(X[:,0],X[:,2]-c0[1]); xu=(I(top,xt)-X[:,1])/(I(top,xt)-I(bot,xt)); lim=np.array([[xr[k].max() if (k:=(wd(xt,t)<.09)&(abs(xu-v)<.16)).any() else 0 for v in T] for t in c]); lim=gaussian_filter(lim,(1.5,.7),mode=('wrap','nearest'))+.0045
    tv=np.clip(T,0,1); rbt=gaussian_filter(np.maximum(r0-.0085,lim[:,-1]),2,mode='wrap')[:,None]; up=rbt>r0[:,None]; tgt=r0[:,None]+(rbt-r0[:,None])*np.where(up,ss(-.12,.42,T)[None],ss(.1,1,T)[None])+.0025*np.sin(np.pi*tv)[None]-.0022*ss(.72,1,T)[None]*up; dl=np.where(T[None]<=-.12,0,(tgt-R))*ss(-.15,.12,T)[None]; dl=np.clip(dl,-.04,.012); dl=gaussian_filter(dl,(1.5,.5),mode=('wrap','nearest')); g=RegularGridInterpolator((np.r_[c[0]-TAU/NB,c,c[-1]+TAU/NB],T),np.concatenate([dl[-1:],dl,dl[:1]]),bounds_error=False,fill_value=None); print('  waist bottom moved mm: mean',(dl[:,-1].mean()*1e3).round(1),'most',(dl[:,-1].min()*1e3).round(1),'limit bites',(tgt<=lim).mean().round(2))
    for p,k in zip(P,tors):
        X=p['POSITION'].astype(float); t=th(X); v=(I(top,t)-X[:,1])/(I(top,t)-I(bot,t)); k=k&(v>-.15); 
        if not k.any(): continue
        m=g(np.stack([t[k],np.clip(v[k],T[0],1)],-1)); X[k]+=np.stack([np.sin(t[k]),0*m,np.cos(t[k])],-1)*m[:,None]; old=vnormals(p['POSITION'].astype(float),p['F'],2e-5); new=vnormals(X,p['F'],2e-5); N=p['NORMAL'].astype(float); N[k]=N[k]+(new-old)[k]; p['NORMAL']=N/np.linalg.norm(N,axis=1,keepdims=True); p['POSITION']=X
for fig in('tall','petite'):
    rig=makaglb.load_rig(fig); P=makaglb.read(W+f'biker-orig/biker-{fig}.glb'); print(fig); waist(P,rig,fig); C=[cuff(P,rig,s) for s in 'RL']; r=[p for p in P if p['name']=='rib'][0]; l=comp(r['POSITION'],r['F']); drop=[i for i in np.unique(l) if abs(r['POSITION'][l==i][:,0]).min()>.2]; kf=~np.isin(l[r['F'][:,0]],drop); q,ix=np.unique(r['F'][kf].ravel(),return_inverse=True); base={k:v[q] for k,v in r.items() if k not in('F','name')}; F=[ix.reshape(-1,3)]; n=len(q)
    for c in C: F.append(c['F']+n); n+=len(c['POSITION'])
    for k in base: r[k]=np.concatenate([base[k]]+[c[k] for c in C])
    r['F']=np.vstack(F); s=makaglb.write(OUT+f'biker-{fig}.glb',[dict(name=p['name'],V=p['POSITION'],F=p['F'],N=p['NORMAL'],UV0=p['TEXCOORD_0'],UV1=p['TEXCOORD_1'],J=p['JOINTS_0'],W=p['WEIGHTS_0'],AO=p['_AO']) for p in P],rig); print('  dropped old cuffs',len(drop),'tris',sum(len(p['F']) for p in P),s//1024,'KB')
