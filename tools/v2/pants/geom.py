"""python3 geom.py <style> <fig>: simulated shell + waistband, loops, fly, pockets, hem fold, button, rivets -> public/models/v2/<style>-<fig>.glb
UV0 = metres on the cloth. UV1 = atlas (see ATLAS) laid out from the TALL pattern for both figures, every panel upright as seen from outside."""
import sys,os; sys.path.insert(0,'/home/claude/work/shared'); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from sim import *; import pattern as pat; from makaglb import write
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
OUT='/home/claude/maka/public/models/v2/'
AW,AH=1.66,1.38                       # atlas size in metres
JEANS=lambda st:st.startswith('jeans')
def layout(style):
    """flat patterns of the tall figure + atlas offsets. Returns X[w], put(s,w,uv)->atlas metres (x right, y down)."""
    ps,g,cr=grids(style,'tall'); X={w:ps[w][0] for w in 'fb'}; gap=.008; x=gap; off={}
    for k in((-1,'f'),(1,'f'),(-1,'b'),(1,'b')):
        U=X[k[1]]; fl=1 if (k[0]==1)==(k[1]=='f') else -1; lo=(fl*U[...,0]).min(); hi=(fl*U[...,0]).max(); off[k]=(x-lo,fl); x+=hi-lo+gap
    assert x<=AW,x
    top=max(X[w][...,1].max() for w in 'fb')+.012
    def put(s,w,uv): o,fl=off[s,w]; uv=np.asarray(uv); return np.stack([o+fl*uv[...,0],top-uv[...,1]],-1)
    return X,put,off,top
CARGO=(.168,.182)
STRIP=1.19                            # y of the first strip row (bands) in atlas metres
ISL=dict(bandout=(.02,STRIP),bandin=(.02,STRIP+.060),loop=(1.52,STRIP),patch=(1.40,STRIP+.105),pkR=(1.04,STRIP),pkL=(1.215,STRIP))
class B_:
    """mesh builder"""
    def __init__(s): s.V=[];s.N=[];s.F=[];s.U0=[];s.U1=[];s.n=0;s.tag=[]
    def add(s,V,F,U0,U1,ref=None,N=None,tag=''):
        V=np.asarray(V,float).reshape(-1,3); F=np.asarray(F).reshape(-1,3); n=np.zeros_like(V); fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
        if ref is not None and (fn*np.asarray(ref).reshape(-1,3)[F].mean(1)).sum()<0: F=F[:,::-1]; fn=-fn
        if N is None:
            for k in range(3): np.add.at(n,F[:,k],fn)
            n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-15
        else: n=np.asarray(N).reshape(-1,3)
        s.V.append(V);s.N.append(n);s.F.append(F+s.n);s.U0.append(np.asarray(U0,float).reshape(-1,2));s.U1.append(np.asarray(U1,float).reshape(-1,2)); s.n+=len(V); s.tag+=[(tag,len(V))]
    def get(s): return [np.vstack(x) for x in(s.V,s.N,s.F,s.U0,s.U1)]
def gridF(a,b,wrap=False):
    I=np.arange(a*b).reshape(a,b); 
    if wrap: I=np.c_[I,I[:,:1]]
    p,q,r,t=I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]; return np.vstack([np.stack([p,q,r],-1).reshape(-1,3),np.stack([p,r,t],-1).reshape(-1,3)])
def nz(a): return a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-12)
def folds(style,X,s):
    """soft wear and tailoring folds in panel metres: w -> [(polyline, sigma, height)]; used as small geometry and in the normal map"""
    f,b=X['f'],X['b']; r=np.random.default_rng(40+s); vh=b[0,0,1]; vk=-.352; o={'f':[],'b':[]}; J=lambda k=.006:r.normal(0,k,2)
    def ln(w,p,q,sag,sig,amp,n=26): p=np.array(p)+J();q=np.array(q)+J(); t=np.linspace(0,1,n)[:,None]; o[w].append((p*(1-t)+q*t+np.array([0,sag])*(4*t*(1-t)),sig*r.uniform(.85,1.2),amp*r.uniform(.75,1.2)))
    for i in range(4): ln('f',(.012+.004*i,.004+.021*i),(.205-.006*i,.020+.036*i),-.013,.0062,.0021*(1,.95,.75,.5)[i])
    for i in range(3): ln('f',(.014,.015+.021*i),(.17,.036+.035*i),-.013,.006,-.0013)
    ln('f',(-.040,-.022),(.075,-.075),.004,.008,.0017); ln('f',(-.036,-.060),(.05,-.125),.004,.008,.0012)
    for i,a in enumerate((.0024,.0021,.0015,.0010)): ln('b',(-.085+.006*i,-.012-.034*i),(.085+.03*(i%2),-.040-.047*i),-.006,.0085,a)
    ln('b',(.262,-.02),(.14,-.075),-.006,.009,.0015); ln('b',(-.02,.05),(.10,.028),-.008,.009,.0014)
    if vh<-.6:
        for i,(du,dv,a) in enumerate(((0,.055,.0017),(0,.012,.0021),(0,-.034,.0018),(0,-.078,.0011))): ln('b',(-.014,vk+dv+.020),(.135,vk+dv-.012),-.006,.0072,a); ln('b',(.268,vk+dv+.010),(.128,vk+dv-.024),-.006,.0072,a*.9)
        for i in range(2): ln('f',(-.006,vk-.05-.05*i),(.07,vk-.075-.05*i),-.004,.009,.0010)
    if STY[style]['crease']:
        for w,a,r1 in(('f',.0017,RC-12),('b',.0011,RC-26)): G=X[w]; c=G.shape[1]//2; o[w].append((G[1:r1,c][::3],.0024,a))
    return o
def foldval(L,uv):
    P=uv.reshape(-1,2); out=np.zeros(len(P))
    for pl,sig,amp in L:
        lo,hi=pl.min(0)-3.2*sig,pl.max(0)+3.2*sig; m=np.where(((P>lo)&(P<hi)).all(1))[0]
        if not len(m): continue
        a,b=pl[:-1],pl[1:]; e=b-a; q=P[m][:,None]-a[None]; t=np.clip((q*e).sum(-1)/(e*e).sum(-1),0,1); d=((q-t[...,None]*e)**2).sum(-1); k=d.argmin(1); al=(k+t[np.arange(len(m)),k])/len(e); tp=np.clip(np.minimum(al,1-al)/.28,0,1); tp=tp*tp*(3-2*tp); out[m]+=amp*tp*np.exp(-d[np.arange(len(m)),k]/(2*sig**2))
    return out.reshape(uv.shape[:-1])
def make(style,fig,out=None):
    d=np.load(WD+f'sim-{style}-{fig}.npz'); V=d['V'].astype(float); F=d['F']; ID={(s,w):d[f'ID{s}{w}'] for s in(1,-1) for w in 'fb'}; sc=BODY[fig]['sc']; bh=BODY[fig]['band']; jeans=JEANS(style); short=style=='shorts'
    # clean solver jitter, keep the folds
    from scipy.sparse import coo_matrix,diags
    e=np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); A=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(len(V),)*2).tocsr(); A=((A+A.T)>0).astype(float); Dg=diags(1/np.asarray(A.sum(1)).ravel()); fix=np.zeros(len(V),bool)
    for I in ID.values(): fix[I[R]]=True; fix[I[0]]=True
    for k in range(3): L=Dg@A@V-V; L[fix]=0; V+=.45*L; L=Dg@A@V-V; L[fix]=0; V-=.40*L
    if not jeans:                                            # tailoring and wear folds as small real relief
        Xt=layout(style)[0]; fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N=np.zeros_like(V)
        for k in range(3): np.add.at(N,F[:,k],fn)
        N=nz(N); dv=np.zeros(len(V)); ct=np.zeros(len(V))
        for (s_,w_),I in ID.items(): np.add.at(dv,I.ravel(),foldval(folds(style,Xt,s_)[w_],Xt[w_]).ravel()); np.add.at(ct,I.ravel(),1)
        dv=np.maximum(dv/ct,-.0012); dv[fix]=0; V=V+N*(dv*1.25)[:,None]
    fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N=np.zeros_like(V)
    for k in range(3): np.add.at(N,F[:,k],fn)
    N=nz(N); X,put,off,top=layout(style); Xo={w:d['X'+w] for w in 'fb'}; S={k:V[I] for k,I in ID.items()}; SN={k:N[I] for k,I in ID.items()}
    uvn=lambda a:np.stack([a[...,0]/AW,a[...,1]/AH],-1); fl=lambda k:off[k][1]
    B=B_(); T=B_()
    # ---- shell with folded hem (outer rows, rolled edge, inner turn-up)
    hr=(4 if not short else 5) if not jeans else 3
    for k,I in ID.items():
        s,w=k; P,n=S[k],SN[k]; n1=P.shape[1]; hemoff=np.zeros(R+1); t_=.0011 if jeans else .0007; hemoff[:hr]=t_; hemoff[hr]=t_*.35
        Vo=P+n*hemoff[:,None,None]; ed=P[0]; dn=nz(P[0]-P[1]); th=.0030 if jeans else .0022
        low=[ed+n[0]*(t_*.7)+dn*.0009,ed-n[0]*(th*.35)+dn*.0014,ed-n[0]*(th*.85)+dn*.0006]; inn=[P[r]-n[r]*th*(1. if r<hr else .75) for r in range(0,hr+1)]; end=[P[hr]-n[hr]*.0002]
        # order: inner end, inner rows up->down, edge, outer rows
        rows=np.array(end+inn[::-1]+low[::-1]+list(Vo)); u=X[w]; u0=Xo[w]; up=u[0]-u[1]; up=up/np.linalg.norm(up,axis=-1,keepdims=True)
        refl=lambda G:[G[hr]]+[G[r] for r in range(hr,-1,-1)]+[G[0]]*3
        U=np.array(refl(u)+list(u)); U0=np.array(refl(u0)+list(u0)); 
        m=hr+2; nn=np.concatenate([np.array([-n[hr]]+[-n[r] for r in range(hr,-1,-1)]+[dn*.9-n[0]*.4,dn,dn*.6+n[0]*.8]),n]); nn[0]=-n[hr]
        fw=1 if (s==1)==(w=='f') else -1; B.add(rows,gridF(len(rows),n1)[:,::fw],np.stack([fl(k)*U0[...,0],-U0[...,1]],-1),uvn(put(s,w,U)),N=nz(nn),tag=f'shell{s}{w}')
    # ---- flat -> surface lookup
    rc={}
    for w in 'fb':
        r,c=np.meshgrid(np.arange(R+1),np.arange(X[w].shape[1]),indexing='ij'); rc[w]=LinearNDInterpolator(X[w].reshape(-1,2),np.c_[r.ravel(),c.ravel()]),cKDTree(X[w].reshape(-1,2)),np.c_[r.ravel(),c.ravel()]
    def surf(k,uv,o=0.):
        f,tr,rr=rc[k[1]]; uv=np.asarray(uv,float); q=f(uv.reshape(-1,2)); bad=np.isnan(q[:,0]); q[bad]=rr[tr.query(uv.reshape(-1,2)[bad])[1]]; P=np.stack([map_coordinates(S[k][...,j],q.T,order=1,mode='nearest') for j in range(3)],-1); n=nz(np.stack([map_coordinates(SN[k][...,j],q.T,order=1,mode='nearest') for j in range(3)],-1)); U0=np.stack([map_coordinates(Xo[k[1]][...,j],q.T,order=1,mode='nearest') for j in range(2)],-1)
        o=np.broadcast_to(o,uv.shape[:-1]).ravel(); return (P+n*o[:,None]).reshape(*uv.shape[:-1],3),n.reshape(*uv.shape[:-1],3),U0.reshape(uv.shape)
    def piece(k,uv,o,tag,isl=None,F_=None,uvm=None):
        P,n,u0=surf(k,uv,o); a,b=uv.shape[:2]; U1=uvn(put(*k,uv)) if isl is None else uvn(isl); B.add(P,gridF(a,b),np.stack([fl(k)*u0[...,0],-u0[...,1]],-1),U1,ref=n,tag=tag)
    det=details(style,X); cargo_btn=[]; 
    # ribbons: a raised edge that follows a drawn curve; 'into' = side of the body cloth
    for rb in det['ribbons']:
        c=rb['curve']; tn=nz(np.gradient(c,axis=0)); no=np.c_[-tn[:,1],tn[:,0]]*rb['into']; L=np.linspace(0,1,len(c)); h=rb['h']+rb.get('gape',0)*np.sin(np.pi*L)**1.5; wd=rb['w']
        ds=np.array([0,0,.03,.12,.35,.7,1.])*wd; ho=np.array([.0,.75,1.,1.,.7,.33,.06])[None]*h[:,None]; ho[:,0]=.0001; ho[[0,-1]]*=rb.get('ends',.35)
        piece(rb['k'],c[:,None]+no[:,None]*ds[None,:,None],ho,rb['name'])
    # patches: a grid (a across, b up) laid on the panel
    for pc in det['patches']:
        G=pc['uv']; a,b=G.shape[:2]; h=np.full((a,b),pc['h']); h+=pc.get('puff',0)*np.sin(np.pi*np.linspace(0,1,a))[:,None]*np.sin(np.pi*np.linspace(0,1,b))[None]; 
        if pc.get('top'): h[-1]*=pc['top'];h[-2]*=pc['top']
        G2=np.pad(G,((1,1),(1,1),(0,0)),mode='edge'); h2=np.pad(h,1,constant_values=.0001); I2=np.pad(pc['isl'],((1,1),(1,1),(0,0)),mode='edge'); piece(pc['k'],G2,h2,pc['name'],isl=I2)
    if style=='cargo':
        cw,ch=CARGO; vt=-.150
        def onleg(s,d,v,o):   # d = distance from the side seam, + towards the back
            f_,b_=X['f'][:,-1],X['b'][:,-1]; fu=np.interp(v,f_[:,1],f_[:,0])-abs(d); bu=np.interp(v,b_[:,1],b_[:,0])-abs(d); o=np.broadcast_to(o,d.shape); P1,n1,_=surf((s,'f'),np.stack([fu,v],-1),o); P2,n2,_=surf((s,'b'),np.stack([bu,v],-1),o); w=np.clip(d/.012*.5+.5,0,1)[...,None]
            # near the seam use both (they meet there), blended normals keep the box smooth
            P=np.where(d[...,None]<0,P1,P2); n=nz(n1*(1-w)+n2*w); P0=np.where(d[...,None]<0,P1-n1*o[...,None],P2-n2*o[...,None]); return P0+n*o[...,None],n
        for s in(1,-1):
            for nm,x0_,x1_,ytop,ybot,na,nb in(('cpocket',-cw/2,cw/2,0.,-ch,23,21),('cflap',-cw/2-.004,cw/2+.004,.014,-.050,23,10)):
                a=np.linspace(x0_,x1_,na); bb=np.linspace(ybot,ytop,nb); dd,vv=np.meshgrid(a,bb); fr=(vv-ybot)/(ytop-ybot); ac=(dd-x0_)/(x1_-x0_); dome=np.sin(np.pi*ac)**.6
                if nm=='cpocket': bd=np.minimum(np.minimum(ac,1-ac)*(x1_-x0_),fr*(ytop-ybot)); e_=np.clip(bd/.020,0,1); h=.0022+.0062*np.sqrt(1-(1-e_)**2)+.0030*np.sin(np.pi*ac)*np.sin(np.pi*np.clip(fr*.75+.10,0,1))+.0012*np.sin(dd*95+2.1*s+vv*40)*e_; pl=np.exp(-((abs(dd)-.012)/.0030)**2); h=h-.0022*pl*e_; ins=.0
                else: e_=np.clip(np.minimum(ac,1-ac)*(x1_-x0_)/.018,0,1); h=.0016+(.0040+.0072*np.sqrt(1-(1-e_)**2))*np.clip((1-fr)*2.4,0,1)**.8+.0010*np.sin(dd*70+s)*(1-fr); ins=0.
                ring_=lambda G,k_:np.pad(G,k_,mode='edge'); d2,v2,h2=ring_(dd,2),ring_(vv,2),ring_(h,2); m1=np.zeros(d2.shape,bool); m1[1,:]=m1[-2,:]=m1[:,1]=m1[:,-2]=True; m0=np.zeros(d2.shape,bool); m0[0,:]=m0[-1,:]=m0[:,0]=m0[:,-1]=True; m1&=~m0
                if nm=='cpocket': h2=np.where(m1,h2*.5,h2); d2=np.where(m1,d2*(1-ins/(cw/2)),d2); v2=np.where(m1,(v2+ch/2)*(1-ins/(ch/2))-ch/2,v2); h2=np.where(m0,.0001,h2)
                else: h2=np.where(m1,h2-.0010,h2); h2=np.where(m0,np.maximum(h2-.0022,.0001),h2)
                P,n=onleg(s,d2+.012,v2+vt,h2); q=ISL['pkR' if nm=='cpocket' else 'pkL']; mir=1 if s>0 else -1; isl=np.stack([q[0]+.086+mir*d2*(-1),q[1]+(.002 if nm=='cpocket' else .020)-v2],-1); B.add(P,gridF(*d2.shape),np.stack([-mir*d2,-v2],-1),uvn(isl),ref=n,tag=nm)
                if nm=='cflap':
                    for sx in(-.052,.052): cargo_btn.append(onleg(s,np.array([[sx+.012]]),np.array([[vt-.036]]),np.array([[.0138]])))
    # ---- waistband
    lv=np.linspace(-.014,bh+.004,10); rings=[]; nt=720; th=np.linspace(-1,1,nt,endpoint=False)          # columns = equal shares of arc length from centre front, so loops and patches stand upright
    for h in lv:
        a0,P0=waist_ring(fig,.0075,seam_y(fig,h)); q=np.linspace(0,np.pi,721); RR=np.zeros((nt,3))
        for sd in(1,-1):
            Q=np.c_[[periodic(a0,P0[:,j],sd*q) for j in range(3)]].T; dd=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; m_=(th>=0) if sd>0 else (th<0); RR[m_]=np.c_[[np.interp(abs(th[m_])*dd[-1],dd,Q[:,j]) for j in range(3)]].T
        rings.append(RR)
    rings=np.array(rings)
    # smoother and slightly firmer than the body: average the shape over height
    def ring(h,a,o):
        """point on band surface at height h, ring angle a, offset o"""
        h,a,o=np.broadcast_arrays(np.asarray(h,float),np.asarray(a,float),np.asarray(o,float)); i=np.clip((h-lv[0])/(lv[1]-lv[0]),0,len(lv)-1.001); j=((a-th[0])/(th[1]-th[0]))%len(th)
        co=np.array([i.ravel(),j.ravel()]); P=np.stack([map_coordinates(rings[...,q],co,order=1,mode='grid-wrap') for q in range(3)],-1); e_=.02; P1=np.stack([map_coordinates(rings[...,q],[co[0],co[1]+3],order=1,mode='grid-wrap') for q in range(3)],-1); P2=np.stack([map_coordinates(rings[...,q],[co[0],co[1]-3],order=1,mode='grid-wrap') for q in range(3)],-1)
        t=nz(P1-P2); n=nz(np.cross(t,np.array([0,1.,0]))); return (P+n*o.ravel()[:,None]).reshape(*h.shape,3),n.reshape(*h.shape,3),t.reshape(*h.shape,3)
    per=np.linalg.norm(np.diff(rings[3],axis=0,append=rings[3][:1]),axis=1); Lr=per.sum(); ang=lambda s:((np.asarray(s)/Lr+.5)%1-.5)*2   # arc length from CF (+ towards x>0) -> angle
    LT=np.load(WD+f'ringlen.npy') if fig!='tall' and os.path.exists(WD+'ringlen.npy') else Lr
    if fig=='tall': np.save(WD+'ringlen.npy',Lr)
    x0,x1=-.004,Lr+.030; m=180; ss=np.r_[np.linspace(x0,x0+.012,7)[:-1],np.linspace(x0+.012,x1,m)]     # laps over itself at the centre front
    lap=lambda s:np.where(s<.06,.0032*np.clip(1-(s-.028)/.03,0,1),0); hs=np.array([-.0040,-.0042,-.0032,.004,bh*.5,bh-.004,bh-.0008,bh+.0006,bh-.0008,bh-.005,bh*.5,.004,-.0030]); of=np.array([.0004,.0026,.0036,.0037,.0036,.0036,.0030,.0012,-.0006,-.0016,-.0019,-.0019,-.0017])
    H,Q=np.meshgrid(hs,ss,indexing='ij'); Of=of[:,None]+lap(ss)[None]*np.r_[0.,np.ones(7),np.zeros(5)][:,None]; end=np.minimum((ss-x0)/.0018,1)[None]; end=np.minimum(end,1); mid=Of.mean(0); 
    P,n,_=ring(H,ang(Q),np.where(end<1,.0032+(Of-.0032)*np.sqrt(end),Of)); st=np.r_[0,np.cumsum(np.hypot(np.diff(hs),np.diff(of)))]; k=LT/Lr; bs=.041/bh
    U1=np.zeros((*H.shape,2)); out_=np.arange(len(hs))<8; U1[...,0]=np.where(out_[:,None],ISL['bandout'][0],ISL['bandin'][0])+(Q+.02)*k; U1[...,1]=np.where(out_[:,None],ISL['bandout'][1]+.050-(st[:,None]-0)*bs,ISL['bandin'][1]+(st[:,None]-st[7])*bs)
    U0=np.stack([Q,-st[:,None]*np.ones_like(Q)],-1); GF=gridF(len(hs),len(ss)); cr_=(GF//len(ss)==7).any(1)&(GF//len(ss)==8).any(1)
    # duplicate the ring at the atlas jump so nothing smears
    top_=GF[(GF//len(ss)).max(1)<=7]; bot_=GF[(GF//len(ss)).min(1)>=7]
    Nn=np.zeros((len(hs)*len(ss),3)); PV=P.reshape(-1,3); fn=np.cross(PV[GF[:,1]]-PV[GF[:,0]],PV[GF[:,2]]-PV[GF[:,0]]); 
    for q in range(3): np.add.at(Nn,GF[:,q],fn)
    Nn=nz(Nn); sg=np.sign((Nn.reshape(*H.shape,3)[4]*n[4]).sum()); Nn*=sg; ff=1 if sg>0 else -1
    for part,sel,isl in(('bandout',top_,0),('bandin',bot_,1)):
        ids,iv=np.unique(sel,return_inverse=True); u1=U1.reshape(-1,2)[ids].copy()
        if isl: z=ids//len(ss)==7; u1[z,1]=ISL['bandin'][1]
        B.add(PV[ids],iv.reshape(-1,3)[:,::ff],U0.reshape(-1,2)[ids],uvn(u1),N=Nn[ids],tag=part)
    # ---- belt loops
    cs=np.array([(-1,-.1),(-1,.75),(-.8,1),(0,1.08),(.8,1),(1,.75),(1,-.1)]); lw=.0058 if jeans else .0052
    Fr=lambda f:f*Lr
    for a in((.098,-.098,.292,-.292,.5) if True else ()):
        s0=Fr(a); t=np.linspace(0,1,17); hh=-.0095+(bh+.0105+.002)*t; base=np.where(hh<-.004,.0004+0*t,.0040); base=np.interp(hh,[-.0095,-.0055,-.0035,.0,bh-.002,bh+.001],[.0006,.0010,.0044,.0046,.0046,.0030]); bow=.0022*np.sin(np.pi*np.clip((t-.12)/.76,0,1)); thk=np.r_[.0008,.0024,np.full(13,.0019),.0024,.0010]
        pts=[];uv=[]
        for i in range(17):
            pts.append(ring(np.full(7,hh[i]),ang(s0+cs[:,0]*lw),base[i]+bow[i]+cs[:,1]*thk[i])[0]); uv.append(np.c_[ISL['loop'][0]+.012+cs[:,0]*.0058+np.r_[-.001,0,0,0,0,0,.001],np.full(7,ISL['loop'][1]+.058-t[i]*.054)])
        pts=np.array(pts); ref=ring(np.repeat(hh[:,None],7,1),ang(s0+cs[:,0]*0)[None].repeat(17,0),0)[1]; B.add(pts,gridF(17,7),np.stack(np.meshgrid(cs[:,0]*lw,-hh),-1)+[a,0],uvn(np.array(uv)),ref=ref,tag='loop')
    if jeans: # leather-look patch on the back right of the band
        aa=np.linspace(-.5,.5,16)*.062*1; hb=np.linspace(-.002,bh-.003,7); HH,AA=np.meshgrid(hb,aa,indexing='ij'); o=np.full(HH.shape,.0052); P,n,_=ring(np.pad(HH,1,mode='edge'),ang(Fr(-.415)+np.pad(AA,1,mode='edge')),np.pad(o,1,constant_values=.0036)); 
        ix=np.stack([ISL['patch'][0]+.004+(AA+.031),ISL['patch'][1]+.045-(HH+.002)/(bh-.001)*.041],-1); B.add(P,gridF(9,18),np.pad(np.stack([AA,-HH],-1),((1,1),(1,1),(0,0)),mode='edge'),uvn(np.pad(ix,((1,1),(1,1),(0,0)),mode='edge')),ref=n,tag='patch')
    # ---- metal / buttons
    def lathe(c,n,t,pr,seg=28,hole=None):
        b=np.cross(n,t); an=np.linspace(0,2*np.pi,seg,endpoint=False); pr=np.asarray(pr); P=c+(pr[:,0][:,None,None]*(np.cos(an)[None,:,None]*t+np.sin(an)[None,:,None]*b))+pr[:,1][:,None,None]*n; T.add(P,gridF(len(pr),seg,True),np.stack([pr[:,0][:,None]*np.cos(an),pr[:,0][:,None]*np.sin(an)],-1),np.zeros((len(pr)*seg,2)),ref=np.broadcast_to(n+0*P,P.shape),tag='t')
    def frame(P,n): t=nz(np.cross([0,1.,0],n)); return P,n,t
    c,n,t=ring(np.array(bh*.5),np.array(ang(.013)),np.array(.0036+.0030)); c,n,t=frame(c.ravel(),n.ravel())
    if jeans: lathe(c,n,t,np.array([(0,2.6),(3.4,2.7),(4.0,3.2),(4.6,3.3),(5.2,2.8),(6.6,2.7),(7.4,3.1),(8.2,2.9),(8.6,2.0),(8.3,1.0),(5,.4),(3,-.6)])[::-1]*.001,36)
    else:
        lathe(c,n,t,np.array([(0,1.6),(4.6,1.7),(5.6,2.3),(7.0,2.7),(8.2,2.4),(8.8,1.5),(8.5,.7),(5,.3),(0,.1)])[::-1]*.001,36)
        for q in((1,1),(1,-1),(-1,1),(-1,-1)): lathe(c+(q[0]*t+q[1]*np.cross(n,t))*.0016,n,t,np.array([(0,1.95),(.75,1.95),(1.0,1.6)])[::-1]*.001,8)
    for rv in det['rivets']: P,n,_=surf(rv['k'],np.array(rv['uv'])[None],.0022+rv.get('o',0)); c,n,t=frame(P[0],n[0]); lathe(c,n,t,np.array([(0,1.5),(1.0,1.45),(1.5,.9),(2.2,.8),(3.0,1.0),(3.9,.8),(4.4,.2),(4.5,-.8)])[::-1]*.00086,18)
    for P,n in cargo_btn: c,n,t=frame(P[0,0],n[0,0]); lathe(c,n,t,np.array([(0,1.2),(3.2,1.25),(4.4,1.7),(5.6,1.8),(6.4,1.2),(6.3,.4),(6.0,-1.5)])[::-1]*.001,20)
    parts=[]
    for nm,b in(('cloth',B),('trim',T)):
        v,n,f,u0,u1=b.get(); a=v[f]; ok=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)>1e-12; f=f[ok]; parts.append([nm,v,n,f,u0,u1])
    rig=load_rig(fig); J,Wt=skin(parts,rig,V,F,ID); ao=occl(parts,rig,fig); res=[]
    for (nm,v,n,f,u0,u1),(j,w),a in zip(parts,zip(J,Wt),ao): res.append(dict(name=nm,V=v,F=f,N=n,UV0=u0,UV1=u1,J=j,W=w,AO=a))
    pth=out or OUT+f'{style}-{fig}.glb'; sz=write(pth,res,rig); print(pth,'MB',round(sz/1e6,2),'tris',[len(p[3]) for p in parts],'verts',[len(p[1]) for p in parts],flush=True); return res
def skin(parts,rig,V,F,ID):
    names=[str(n) for n in rig['names']]; nb=len(names); BW=np.zeros((len(rig['V']),nb)); 
    for i in range(4): np.add.at(BW,(np.arange(len(BW)),rig['J'][:,i].astype(int)),rig['W'][:,i])
    ok=~np.array([any(k in names[j] for k in('hand','fore','upper','clav')) for j in range(nb)]); BW=BW*ok; keep=(BW.sum(1)>.5)&(abs(rig['V'][:,0])<.23); tr=cKDTree(rig['V'][keep]); d,i=tr.query(V,k=24); w=(BW[keep][i]*np.exp(-(d-d[:,:1])/.02)[...,None]).sum(1); w/=w.sum(1,keepdims=True)
    from scipy.sparse import coo_matrix,diags
    e=np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); A=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(len(V),)*2).tocsr(); A=((A+A.T)>0).astype(float); M=diags(1/np.asarray(A.sum(1)).ravel())@A
    L=np.array([n.endswith('L') for n in names]);Rr=np.array([n.endswith('R') for n in names]); low=np.zeros(len(V),int)
    for (s,_),I in ID.items(): low[I[:RC]]=s
    for k in range(60): w=.5*w+.5*(M@w); w[low>0]*=~L; w[low<0]*=~Rr
    w/=w.sum(1,keepdims=True); t2=cKDTree(V); JJ=[];WW=[]
    for p in parts:
        d,i=t2.query(p[1],k=4); x=(w[i]*(1/(d+1e-4))[...,None]).sum(1); 
        if p[0]=='trim': # rigid bits: one weight per island centre
            from scipy.sparse.csgraph import connected_components
            f=p[3]; g=coo_matrix((np.ones(len(f)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),(len(p[1]),)*2); n,l=connected_components(g,False); c=np.zeros((n,nb)); np.add.at(c,l,x); x=c[l]
        o=np.argsort(-x,1)[:,:4]; y=np.take_along_axis(x,o,1); JJ.append(o); WW.append(y/y.sum(1,keepdims=True))
    return JJ,WW
def occl(parts,rig,fig,rays=96,dist=.30):
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    s=np.load(f'/home/claude/work/shared/shoe-{fig}.npz'); VV=[rig['V']]+[p[1] for p in parts]; FF=[rig['F'].astype(int)]+[p[3] for p in parts]; o=np.cumsum([0]+[len(v) for v in VV]); m=trimesh.Trimesh(np.vstack(VV),np.vstack([f+k for f,k in zip(FF,o)]),process=False); ri=RayMeshIntersector(m)
    i=np.arange(rays)+.5; ph=np.arccos(np.sqrt(1-i/rays)); th=np.pi*(1+5**.5)*i; D=np.c_[np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)]; out=[]
    for p in parts:
        v,n=p[1],p[2]; up=np.where(abs(n[:,1:2])<.9,[[0,1.,0]],[[1.,0,0]]); t=nz(np.cross(up,n)); b=np.cross(n,t); hit=np.zeros(len(v))
        for q in D: dr=t*q[0]+b*q[1]+n*q[2]; h=ri.intersects_first(v+n*.0012+dr*.0004,dr); loc=np.full(len(v),np.inf); ok=h>=0; c=m.triangles_center[h[ok]]; loc[ok]=np.linalg.norm(c-v[ok],axis=1); hit+=np.clip(1-loc/dist,0,1)**.7
        a=1-hit/rays; out.append(np.clip(.12+.88*a,0,1)**1.0)
    # soften per island over the surface
    from scipy.sparse import coo_matrix,diags
    for k,p in enumerate(parts):
        f=p[3]; e=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); key=np.unique((p[1]*2e4).round().astype(np.int64),axis=0,return_inverse=True)[1].ravel(); nk=key.max()+1; A=coo_matrix((np.ones(len(e)),(key[e[:,0]],key[e[:,1]])),(nk,nk)).tocsr(); A=((A+A.T)>0).astype(float); M=diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A; a=np.bincount(key,out[k],nk)/np.bincount(key,minlength=nk)
        for _ in range(3): a=.5*a+.5*(M@a)
        out[k]=a[key]
    return out
def details(style,X):
    """everything drawn on the flat tall pattern, shared by geometry and maps (metres in panel coords)"""
    jeans=JEANS(style); f,b=X['f'],X['b']; D=dict(ribbons=[],patches=[],rivets=[],lines=[]); wf,wb=f[R],b[R]; W=lambda t,G=wf:np.array([np.interp(t,np.linspace(0,1,len(G)),G[:,j]) for j in(0,1)])
    side=lambda v:np.array([np.interp(v,f[RC:,-1,1],f[RC:,-1,0]),v]); 
    if jeans:
        A=W(.50); E=side(wf[-1,1]-.082); cv=bez(A,A+[.006,-.052],E+[-.070,-.004],E,44); D['pocket']=cv
        D['rivets']+= [dict(k=(s,'f'),uv=cv[2]+[-.0075,-.0035],o=.0006) for s in(1,-1)]+[dict(k=(s,'f'),uv=cv[-3]+[-.004,-.0085],o=.0006) for s in(1,-1)]
        for s in(1,-1): D['ribbons'].append(dict(k=(s,'f'),curve=cv,into=-1,h=.0019,gape=.0016,w=.013,name='scoop'))
        # coin pocket on the wearer's right (x<0)
        q=wf[-1]+[-.0135,0]; ca=np.array([W(.60)[0],wf[-1,1]-.030]); cb=np.array([side(wf[-1,1]-.034)[0]-.006,wf[-1,1]-.036]); cl=np.linspace(ca,cb,22); D['coin']=(ca,cb); D['ribbons'].append(dict(k=(-1,'f'),curve=cl,into=-1,h=.0013,w=.010,name='coin')); D['rivets']+=[dict(k=(-1,'f'),uv=ca+[.005,-.005],o=.0002),dict(k=(-1,'f'),uv=cb+[-.005,-.005],o=.0002)]
        # yoke + patch pockets
        yc=np.array([np.interp(wb[0,1]-.082,b[RC:,0,1],b[RC:,0,0]),wb[0,1]-.082]); ys=np.array([np.interp(wb[-1,1]-.046,b[RC:,-1,1],b[RC:,-1,0]),wb[-1,1]-.046]); D['yoke']=(yc,ys)
        ym=lambda u:np.interp(u,[yc[0],ys[0]],[yc[1],ys[1]]); D['ribbons']+=[dict(k=(s,'b'),curve=np.linspace(yc,ys,40),into=-1 ,h=.0010,w=.012,name='yoke',ends=1) for s in(1,-1)]
        c0=(yc[0]+ys[0])/2+.006; ang=np.arctan2(ys[1]-yc[1],ys[0]-yc[0])*.6; tw,bw,hh,pt=.160,.138,.150,.024; a=np.linspace(0,1,15); bb=np.linspace(0,1,15); AA,BB=np.meshgrid(a,bb); hw=(bw+(tw-bw)*BB)/2; lx=(AA*2-1)*hw; bot=-hh-pt*(1-abs(AA*2-1)); ly=bot*(1-BB); o=np.array([c0,ym(c0)-.024]); r=np.array([[np.cos(ang),np.sin(ang)],[-np.sin(ang),np.cos(ang)]]); G=np.stack([lx,ly],-1)@r+o
        for s in(1,-1):
            q=ISL['pkL' if s>0 else 'pkR']; m=1 if s<0 else -1; isl=np.stack([q[0]+.084+m*lx,q[1]+.004-ly],-1); D['patches'].append(dict(k=(s,'b'),uv=G,h=.0016,puff=.0012,top=1.45,isl=isl,name='pocket'))
            D['rivets']+=[]
        D['pkshape']=(tw,bw,hh,pt); D['pkxf']=(o,r)
    else:
        A=W(.62); E=side(wf[-1,1]-.150); cv=np.linspace(A,E,40)+np.outer(np.sin(np.linspace(0,np.pi,40)),[-.0025,-.001]); D['pocket']=cv
        for s in(1,-1): D['ribbons'].append(dict(k=(s,'f'),curve=cv,into=-1,h=.0014,gape=.0010,w=.012,name='slant'))
        yb=wb[-1,1]-.075; c0=(b[R,0,0]+b[R,-1,0])/2+.004; D['welt']=(np.array([c0-.066,yb+.012]),np.array([c0+.066,yb+.004])); a_,b_=D['welt']
        for s in(1,-1): D['ribbons'].append(dict(k=(s,'b'),curve=np.linspace(a_,b_,26),into=-1,h=.0013,w=.011,name='welt',ends=.6))
    # fly edge on the wearer's left (x>0)
    r0=RC+9; c=f[r0:,0][::-1]; D['ribbons'].append(dict(k=(1,'f'),curve=resample(c,40)+[.0004,0],into=1,h=.0021,w=.014,name='fly',ends=.7)); D['flyv']=f[r0,0,1]
    return D
if __name__=='__main__': make(sys.argv[1],sys.argv[2])
