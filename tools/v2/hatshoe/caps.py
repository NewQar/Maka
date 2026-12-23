"""Six-panel caps: cap (soft dad cap, curved brim, strap and buckle) and fitted (structured high crown, flat brim)."""
from hatlib import *
K=4290   # px per metre in the maps
SPEC=dict(
 cap   =dict(a=.086,b=.121,rise=.012,nf=2.55,nb=2.45,clr=.0062,puff=.0009,soft=.0008,open=.040,oh=.050,BL=.074,A=.0140,Rb=.19,slope=.43,w0=.42,rows=7,seed=3),
 fitted=dict(a=.085,b=.119,rise=.028,nf=3.5,nb=3.0,clr=.0066,puff=.0008,soft=.0005,open=0,oh=0,BL=.073,A=.0150,Rb=.52,slope=.40,w0=.6,rows=8,seed=9))
NC,NR=17,40; TB=np.radians(64)
def crown_fn(h,S):
    """fine meridian table: L(theta, s) local points by arc length"""
    H=h.hs+S['rise']*(1 if h.fig=='tall' else .68); th=np.linspace(-np.pi,np.pi,361); psi=np.linspace(0,np.pi/2,260); R=S['Rb']
    front=ss(np.radians(95),np.radians(20),abs(th)); n=S['nb']+(S['nf']-S['nb'])*front; b=h.base(th)+S['clr']; b=gaussian_filter(b,3,mode='wrap')
    p=np.maximum(np.cos(psi)[None],0)**(2/n[:,None]); q=np.sin(psi)[None]**(2/n[:,None]); L=np.stack([b[:,None]*np.sin(th)[:,None]*p,H*q*(1-.055*p),b[:,None]*np.cos(th)[:,None]*p],-1)
    x=b*np.sin(th); w=S['w0']*(1-ss(TB*.95,TB+.75,abs(th))); xc=np.clip(abs(x),0,R*1.2); drop=w*R*(1-np.cos(np.minimum(xc/R,1.2)))
    L[...,1]-=drop[:,None]*(1-ss(0,.045,L[...,1])); L=h.push(L,S['clr'])
    d=np.concatenate([np.zeros((len(th),1)),np.cumsum(np.linalg.norm(np.diff(L,axis=1),axis=2),1)],1); s=np.linspace(0,1,201); T=np.stack([np.stack([np.interp(s*d[i,-1],d[i],L[i,:,c]) for c in range(3)],-1) for i in range(len(th))])
    T[:,-1]=T[:,-1].mean(0); T=gaussian_filter(T,(1.2,1.0,0),mode=('wrap','nearest','nearest')); T[0]=T[-1]; return RegularGridInterpolator((th,s),T),RegularGridInterpolator((th,),d[:,-1]),drop,th
def build(kind,fig,atlas=None):
    S=SPEC[kind]; h=Head(fig,S['a'],S['b']); fn,ln,drop,dth=crown_fn(h,S); dropf=lambda t:np.interp((t+np.pi)%TAU-np.pi,dth,drop); wr=lambda t:(np.asarray(t)+np.pi)%TAU-np.pi
    at=lambda t,s:fn(np.stack(np.broadcast_arrays(wr(t),np.clip(s,0,1)),-1)); b0=float(np.median([np.linalg.norm(q[[0,2]]) for q in at(np.linspace(-3,3,30),np.zeros(30))])); alpha=S['open']/b0 if S['open'] else 0
    M=Mesh(); rng=S['seed']; isl={}; geo={}; rowsL=[]
    # ---- displacement common to the shell: panel puff between seams, valley at seams, soft hand of washed twill
    def disp(t,s,P):
        g=wr(t)%(TAU/6)/(TAU/6); e=np.minimum(g,1-g)*TAU/6*np.linalg.norm(P[...,[0,2]],axis=-1); pu=S['puff']*np.sin(np.pi*g)**.8*np.sin(np.pi*np.clip(s*1.05,0,1))**.6; cf=.35+.65*ss(np.radians(6),np.radians(30),abs(wr(t))); val=-.0009*cf*np.exp(-(e/.0022)**2); pu=pu*(.5+.5*ss(0,np.radians(50),abs(wr(t))))
        front=ss(np.radians(80),np.radians(35),abs(wr(t))); so=S['soft']*(1-.5*front)*ss(.03,.3,s)*(1-.6*ss(.8,1,s)); n=noise3(P,.055,rng)*.75+noise3(P*[1,1.8,1],.030,rng+1)*.18; low=S['soft']*.55*(1-.7*front)*np.exp(-((s-.10)/.07)**2)*noise3(P*[.6,2.2,.6],.034,rng+2); return pu+val+so*n+low
    Nshell=None
    def shell(t,s,off):   # t,s grids -> local points moved `off` along the outward normal
        e=.004; P=at(t,s); a=at(t+e,s)-at(t-e,s); c=at(t,np.minimum(s+e,1))-at(t,np.maximum(s-e,0)); n=np.cross(a,c); m=np.linalg.norm(n,axis=-1,keepdims=True); n=np.where(m>1e-9,n/np.maximum(m,1e-9),[0,1.,0]); n*=np.sign((n*(P-[0,.02,0])).sum(-1,keepdims=True)); n=np.where((s>.985)[...,None],[0,1.,0],n)
        return P+n*(disp(t,s,P)+off)[...,None],n
    front_uv=[]
    for g in range(6):
        t0=g*TAU/6; tt=np.linspace(0,1,NC)
        if alpha and g in(2,3):   # opening ends inside this panel: columns gather there
            c=(np.pi-alpha-t0)/(TAU/6) if g==2 else (np.pi+alpha-t0)/(TAU/6); n1=7
            x=np.linspace(0,1,NC-n1+0); arc=1-np.cos(np.linspace(0,np.pi/2,NC-n1)); tt=np.r_[np.linspace(0,c,n1,endpoint=False),c+(1-c)*arc] if g==2 else np.r_[c*(1-arc[::-1]),np.linspace(c,1,n1+1)[1:]]
        t=t0+tt*TAU/6; tm=t0+TAU/12; dl=wr(t-np.pi); s0=np.zeros(NC); L=ln(np.c_[wr(t)])
        if alpha: s0=np.where(abs(dl)<alpha,S['oh']*np.sqrt(np.clip(1-(dl/alpha)**2,0,1))**.9/L,0)
        rr=np.linspace(0,1,NR)**1.08; s=s0[None]+(1-s0[None])*rr[:,None]; T=np.repeat(t[None],NR,0); P,n=shell(T,s,0)
        # flat pattern of this gore: a across, l up
        mid=float(ln([[wr(tm)]])[0]); rad=np.linalg.norm(at(T,s)[...,[0,2]],axis=-1); a=(T-tm)*rad*.985; l=s*mid; flat=np.stack([a,l],-1)
        down=at(t,s0+.012)-at(t,s0); down/=np.linalg.norm(down,axis=-1,keepdims=True); E=[]
        for o,d in((-.0003,-.0005),(-.0009,-.0008),(-.0015,-.0002),(-.0017,.007)): E.append(P[0]+n[0]*o+down*d)
        PP=np.concatenate([np.array(E)[::-1],P]); ff=np.concatenate([np.stack([a[0],l[0]-k],-1)[None] for k in(.0085,.0022,.0014,.0007)]+[flat]); geo[g]=(PP,ff,a,l,mid)
        ub=np.stack([ff[...,0]+tm*b0*1.0,ff[...,1]],-1); 
        if ub[...,0].mean()>np.pi*b0: ub[...,0]-=TAU*b0
        UV0=ub
        if atlas is None:
            I=Isl(a.min(),a.max(),-.0085,mid,K,.0025); seamL=np.c_[a[:,0],l[:,0]]; seamR=np.c_[a[:,-1],l[:,-1]]; bot=np.c_[a[0],l[0]]
            for k,(ln_,sd) in enumerate(((seamL,g*2),(seamR,g*2+1))):
                D,A=I.dist(ln_); I.H+=-.00055*np.exp(-(D/.0007)**2)+.00022*ss(.0075,.0055,D)*ss(0,.0012,D); I.T*=1-.42*np.exp(-(D/.0006)**2)-.05*np.exp(-(D/.004)**2); pucker(I,D,A,.0085,.00011,seed=sd+20); stitch(I,D,A,.0031)
            D,A=I.dist(bot); I.T*=1-.10*np.exp(-(D/.0016)**2); stitch(I,D,A,.0024 if not(alpha and g in(2,3)) else .0026)
            if alpha and g in(2,3): stitch(I,D,A,.0078); I.H+=.00025*ss(.0095,.0085,D); pucker(I,D,A,.011,.00012,seed=g+60)
            else: pucker(I,D,A,.012,.00006,wl=.009,seed=g+60)
            ey=.66*mid; r=np.hypot(I.gx,I.gy-ey); ph=np.arctan2(I.gy-ey,I.gx); ring=np.clip(1-((r-.0033)/.0015)**2,0,1); I.H+=np.sqrt(ring)*(.00075+.00016*np.cos(ph*34)); I.T=np.where(ring>0,.80+.17*np.sqrt(ring)+.05*np.cos(ph*34),I.T); I.T*=1-.90*ss(.0021,.0016,r); I.T*=1-.28*np.exp(-((r-.0050)/.0007)**2); I.H-=.0006*ss(.0020,.0015,r)
            isl[f'g{g}']=I
        geo[g]+=(UV0,T,s,s0)
    # ---- brim
    tb=np.linspace(-TB,TB,73); nu=len(tb); inner=at(tb,0*tb); iy=inner[:,1].copy(); inner=np.stack([inner[:,0],inner[:,2]],-1); u=np.linspace(-1,1,nu); ph=u*np.pi/2; fc=inner[0,1]; Lf=inner[:,1].max()+S['BL']-fc; Ac=abs(inner[0,0]); S=dict(S,A=Ac+S['A'])
    pw=2/2.1; out=np.stack([np.sign(ph)*(Ac+(S['A']-Ac)*ss(0,.95,np.cos(ph)))*abs(np.sin(ph))**pw,fc-.002+(Lf+.002)*np.cos(ph)**pw],-1); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(out,axis=0),axis=1))]; di=np.r_[0,np.cumsum(np.linalg.norm(np.diff(inner,axis=0),axis=1))]; q=np.linspace(0,1,nu); q=q+.0*np.sin(TAU*q)
    fine=np.linspace(-1,1,1500)*np.pi/2; of=np.stack([np.sign(fine)*(Ac+(S['A']-Ac)*ss(0,.95,np.cos(fine)))*abs(np.sin(fine))**pw,fc-.002+(Lf+.002)*np.cos(fine)**pw],-1); df=np.r_[0,np.cumsum(np.linalg.norm(np.diff(of,axis=0),axis=1))]; oo=np.stack([np.interp(q*df[-1],df,of[:,c]) for c in(0,1)],-1)
    oo[:,0]=(oo[:,0]-oo[::-1,0])/2; oo[:,1]=(oo[:,1]+oo[::-1,1])/2
    iq=np.stack([np.interp(q*di[-1],di,inner[:,c]) for c in(0,1)],-1); zin=lambda x:np.interp(x,inner[:,0],inner[:,1]); R=S['Rb']; w0_=S['w0']+(1-S['w0'])*ss(-.004,.040,0.)
    def bend(p,off):   # flat brim (x,f) -> local 3d, off = above the mid sheet
        def f(p):
            x,z=p[...,0],p[...,1]; dd=np.maximum(z-zin(x),0); w=S['w0']+(1-S['w0'])*ss(-.004,.040,dd); wx=ss(0,.03,dd); X=R*np.sin(x/R)*wx+x*(1-wx); dr=lambda w_:-w_*R*(1-np.cos(np.clip(abs(x)/R,0,1.2))); hh=dr(w)-S['slope']*dd-1.1*dd*dd; hh=hh+(np.interp(x,inner[:,0],iy)-dr(w0_))*(1-ss(0,.014,dd)); return np.stack([X,hh,z],-1)
        e=1e-4; c=f(p); n=np.cross(f(p+[0,e])-c,f(p+[e,0])-c); n/=np.linalg.norm(n,axis=-1,keepdims=True); return c+n*off[...,None]
    TH=.0016; v=np.r_[-.0048/S['BL'],np.linspace(0,.94,15),.975]; top_=[];of_=[];vv=[]
    for x in v: top_.append(iq+(oo-iq)*x if x>=0 else iq*(1-.0048/np.linalg.norm(iq,axis=1,keepdims=True))); of_.append(np.full(nu,TH*(1-.12*ss(.9,.98,x)))); vv.append(x)
    dirn=oo-iq; dirn/=np.linalg.norm(dirn,axis=1,keepdims=True); ang=np.linspace(np.radians(65),0,4)
    for a_ in ang: top_.append(oo-dirn*.0014*(1-np.cos(a_))); of_.append(np.full(nu,TH*.88*np.sin(a_))); vv.append(1)
    top_=np.array(top_);of_=np.array(of_); shift=np.array([0,-TH+.0005,0])
    Bt=bend(top_,of_)+shift; arc=np.r_[[0],np.cumsum(np.linalg.norm(np.diff(Bt[:,nu//2],axis=0),axis=-1))]; Bb=bend(top_[::-1],-of_[::-1])+shift
    cen=np.array([0,inner[nu//2,1]]); fl=top_-cen
    if atlas is None:
        I=Isl(oo[:,0].min(),oo[:,0].max(),fl[...,1].min(),fl[...,1].max(),K,.0025); D,A=I.dist(of-cen); Di,Ai=I.dist(iq-cen); ink=I.gy>np.interp(I.gx,iq[:,0]-cen[0],iq[:,1]-cen[1],left=-9,right=-9)
        for r in range(S['rows']): stitch(I,np.where(Di>.0035,D,9),A,.0042+r*.0072,pitch=.0034,tone=.58)
        I.H+=.00027*np.cos(np.clip((D-.0042)/.0072,0,S['rows']-1)*TAU+np.pi)*ss(.002,.005,D); I.T*=1-.45*np.exp(-(Di/.0017)**2)-.24*np.exp(-(Di/.009)**2); I.T*=1+.03*ss(.0015,0,D); pucker(I,D,A,.05,.000035,wl=.006,seed=91); isl['brim']=I; I.DA=(D,A,df[-1],ink)
        I=Isl(-.0095,.0095,-.0095,.0095,K,.001); r=np.hypot(I.gx,I.gy); I.T*=1-.3*np.exp(-((r-.0072)/.0008)**2); isl['btn']=I
        if alpha: I=Isl(0,.150,0,.020,K,.0015); 
        if alpha:
            for y in(.0,.020): D=abs(I.gy-y); stitch(I,D,I.gx,.0024)
            isl['strap']=I
        gw=[isl[f'g{g}'].w/K for g in range(6)]; gh=isl['g0'].h/K; br=isl['brim'].w/K; colw=max(sum(gw[:3]),sum(gw[3:]))+.0006; W_=colw+isl['brim'].h/K+.0004; H_=max(2*gh,br+(isl['strap'].h/K if alpha else 0))+.026
        AT=Atlas(W_+.0005,H_,K); x=0
        for g in range(6):
            if g==3: x=0
            AT.put(f'g{g}',isl[f'g{g}'],x,(g//3)*(gh+.0004)); x+=gw[g]
        AT.put('brim',isl['brim'],colw,0,rot=True); AT.put('btn',isl['btn'],0,2*gh+.001)
        if alpha: AT.put('strap',isl['strap'],.024,2*gh+.0006)
        nt=AT.save(kind,qn=84); cv2.imwrite(W+f't/{kind}-maps.jpg',np.hstack([cv2.resize((nt[0][...,::-1]+1)*127,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),cv2.cvtColor(cv2.resize((nt[1]*255).astype(np.float32),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),cv2.COLOR_GRAY2BGR)])); atlas=AT
    # ---- meshes. The small size reuses the maps drawn for the big one: its flat pattern is scaled onto the same islands
    def fit(name,p):
        I=atlas.at[name][0]; return atlas.uv(name,p)
    for g in range(6):
        PP,ff,a,l,mid,UV0,T,s,s0=geo[g]; q=ff.copy(); Wg=atlas.ref[f'g{g}'] if hasattr(atlas,'ref') else None
        if Wg is not None: q[...,1]*=Wg[1]/mid; q[...,0]*=Wg[0]/a[0].max() if False else Wg[0]/np.abs(a).max()
        M.add('cloth',h.world(PP),UV0,fit(f'g{g}',q),c=h.O+h.nv*.03)
        j=slice(None,None,2); Pi,_=shell(T[j,::2],np.maximum(s[j,::2],0),0*T[j,::2]-.0016); M.add('lining',h.world(Pi),np.stack([T[j,::2]*b0,s[j,::2]*mid],-1),np.stack([T[j,::2]/TAU%1,s[j,::2]],-1),True)
    # covered button
    r=np.linspace(0,1,8); th=np.linspace(0,TAU,25); ap=at(np.zeros(1),np.ones(1))[0]; rr,tt=np.meshgrid(r,th,indexing='ij'); rad=.0078*np.sin(rr*np.pi/2)**.9; hb=.0066*np.cos(rr*np.pi/2)**.8; B=np.stack([rad*np.sin(tt),hb,rad*np.cos(tt)],-1)+ap-[0,.0012,0]; f2=np.stack([rad*np.sin(tt),rad*np.cos(tt)],-1); M.add('cloth',h.world(B),f2,fit('btn',f2*.94),d=h.nv)
    nz=np.concatenate([top_[...,:]-cen]); q=nz.copy()
    if hasattr(atlas,'ref'): q=q*(np.array(atlas.ref['brim'])/[np.abs(oo[:,0]).max(),(oo-cen)[:,1].max()])
    M.add('cloth',h.world(Bt),nz,fit('brim',q),d=h.nv); M.add('under',h.world(Bb),nz[::-1],fit('brim',q[::-1]),d=-h.nv)
    # sweatband: cotton tape inside the edge
    ta=np.linspace(-np.pi+alpha*1.02,np.pi-alpha*1.02,97) if alpha else np.linspace(-np.pi,np.pi,97); ys=[(.0008,-.0016),(-.0006,-.0024),(.0006,-.0034),(.010,-.0036),(.020,-.0036),(.030,-.0032),(.0306,-.0020)]; Pq=[]
    for y,o in ys: sL=y/ln(np.c_[wr(ta)]); P0,n0=shell(ta,np.maximum(sL,0),0*ta+o); P0[:,1]+=np.minimum(y,0); Pq.append(P0)
    Pq=np.array(Pq); uu=np.stack([np.repeat((ta*b0)[None],len(ys),0),np.repeat(np.array([y for y,_ in ys])[:,None],len(ta),1)],-1); M.add('sweatband',h.world(Pq),uu,np.stack([uu[...,0]*1.0,uu[...,1]],-1)*0+.5,True)
    if alpha:   # strap across the opening + metal buckle
        t1,t2=np.pi-alpha-.20,np.pi+alpha+.13; m=33; ts=np.linspace(t1,t2,m); hw=.0095; yc=.0110; rows=[]
        prof=[(-hw,0),(-hw,.0009),(-hw+.0012,.0014),(-hw/3,.0014),(hw/3,.0014),(hw-.0012,.0014),(hw,.0009),(hw,0)]
        inside=ss(0,.10,ts-(np.pi-alpha-.06))*ss(0,.10,(np.pi+alpha+.06)-ts); tot=0
        for y,o in prof:
            sL=(yc+y)/ln(np.c_[wr(ts)]); P0,n0=shell(ts,sL,0*ts); P1=at(ts,sL); rows.append(P0*(1-inside[:,None])+(P1)*inside[:,None]+n0*(o+.0004+.0002*(1-inside)[:,None])); 
        rows=np.array(rows); al=np.r_[0,np.cumsum(np.linalg.norm(np.diff(rows[3],axis=0),axis=1))]; y0=np.array([0,.0007,.0018,.0072,.0128,.0182,.0193,.020]); f3=np.stack([np.repeat(al[None],8,0),np.repeat(y0[:,None],m,1)],-1); q=f3.copy(); q[...,0]*=.150/al[-1]; M.add('cloth',h.world(rows),f3,fit('strap',q),c=h.O+h.nv*.03)
        back=rows[[-1,0]]*1.0; back=back-np.array(n0)*0; M.add('cloth',h.world(back-.0*back),f3[[-1,0]],fit('strap',q[[-1,0]]),d=h.fv)
        # buckle: rounded rectangle of wire with a centre bar, on the wearer's right of the opening
        tc=np.pi+alpha*.45; sL=yc/ln(np.c_[wr(np.array([tc]))]); c=at(np.array([tc]),sL)[0]; e1=at(np.array([tc+.01]),sL)[0]-c; e1/=np.linalg.norm(e1); up=np.array([0,1.,0])-e1*e1[1]; up/=np.linalg.norm(up); nn=np.cross(e1,up); nn*=np.sign(nn@(c-[0,c[1],0])); c=c+nn*.0026
        def ori(Q,path):   # tube: faces must point away from its own axis
            q=Q[:,:len(path)]; f=gridP(q); X=q.reshape(-1,3); A=np.repeat(path[None],len(q),0).reshape(-1,3); n=np.cross(X[f[:,1]]-X[f[:,0]],X[f[:,2]]-X[f[:,0]]); return bool((n*(X[f]-A[f]).mean(1)).sum()<0)
        def wire(path,rw,closed):
            m_=len(path); tg=np.gradient(path,axis=0) if not closed else np.roll(path,-1,0)-np.roll(path,1,0); tg/=np.linalg.norm(tg,axis=1,keepdims=True); A1=np.tile(nn,(m_,1)); B1=np.cross(tg,A1); k=np.linspace(0,TAU,9); Q=path[None]+rw*(np.cos(k)[:,None,None]*A1[None]*.8+np.sin(k)[:,None,None]*B1[None]); 
            if closed: Q=np.concatenate([Q,Q[:,:1]],1)
            M.add('metal',h.world(Q),np.zeros(Q.shape[:2]+(2,)),np.full(Q.shape[:2]+(2,),.5),flip=ori(Q,path))
        k=np.linspace(0,TAU,48,endpoint=False); sq=lambda c_,p:np.sign(c_)*abs(c_)**p; ring=c+np.outer(sq(np.cos(k),.34)*.0085,e1)+np.outer(sq(np.sin(k),.34)*.0128,up); wire(ring,.0013,True); wire(c+np.outer(np.linspace(-.0125,.0125,5),up)+nn*.0002,.0011,False)
    P=M.parts(3e-5); C=h.O+h.nv*.03
    for p in P:
        if p['name']!='metal': outward(p,C) if p['name'] in('lining','sweatband') else None
    return h,P,atlas,geo,dict(brim=[float(np.abs(oo[:,0]).max()),float((oo-cen)[:,1].max())],**{f'g{g}':[float(np.abs(geo[g][2]).max()),float(geo[g][4])] for g in range(6)})
def finish(kind,h,P,extra={}):
    fig=h.fig; rig=h.rig; C=h.O+h.nv*.03
    for p in P:   # orientation: outside faces out
        c=(p['V']-C); s=(c*p['N']).sum(1)
        if p['name'] in('lining','sweatband') and s.mean()>0: p['F']=p['F'][:,::-1]; p['N']=-p['N']
        if p['name']=='under' and (p['N']@h.nv).mean()>0: p['F']=p['F'][:,::-1]; p['N']=-p['N']
    B,bf=rig['V'],rig['F'].astype(int); kb=B[:,1]>h.top-.45
    if os.environ.get('NOAO'): [p.update(AO=np.ones(len(p['V']))) for p in P]
    else: ao(P,[(B,bf[kb[bf].all(1)])],dist=.07,rays=128)
    for p in P: p['AO']=np.clip(smooth_attr(p['V'],p['F'],p['AO'],2)*1.06,0,1); rigid(p,rig,'head')
    m=dict(detail=kind+'-detail.webp',nrm=kind+'-nrm.webp'); fab='canvas' if kind=='bucket' else 'twill'; J=dict(parts=dict(cloth=dict(fabric=fab,tint=True,rough=.88,sheen=.15,maps=m),under=dict(fabric=fab,tint=True,rough=.9,sheen=.12,maps=m),lining=dict(fabric=fab,tint=True,rough=.95,sheen=.1,shade=.8),sweatband=dict(fabric='canvas',tint=False,color='#1d1d1f',rough=.95,sheen=.1),holes=dict(fabric='plastic',weave=False,tint=False,color='#0c0c0d',rough=.9,sheen=0),metal=dict(fabric='metal',weave=False,tint=False,color='#b9b5aa',rough=.32,sheen=0,metal=1)),covers=dict(body=[]),
        notes='UV0 metres; on the crown u=0 is the front centre line, v=0 the bottom edge, continuous round the band. Part `under` is the underside of the brim (same UV0 as the brim top: u=0 centre, v=0 at the crown) for tumpal and similar. top/under share UV1.')
    J['parts']={k:v for k,v in J['parts'].items() if any(p['name']==k for p in P)}; J.update(extra); save(kind,fig,P,J,rig)
    allv=np.vstack([p['V'] for p in P]); from trimesh.proximity import ProximityQuery
    f=bf[(B[:,1]>h.top-.2)[bf].all(1)]; tm=trimesh.Trimesh(B,f,process=False); q,d,t=ProximityQuery(tm).on_surface(allv); sg=((allv-q)*tm.face_normals[t]).sum(1); print('   clearance to skull mm: min',(sg.min()*1000).round(2),'5%',(np.percentile(sg,5)*1000).round(2),'share <1mm',(sg<.001).mean().round(4),'tilt',round(h.tilt,1))
def tumpal(AT):
    """cap-tumpal: the same cap with a gold embroidered pucuk rebung border under the brim (red = the shopper's colour, see TINT in public/fabrics.js)"""
    I,i,j,rot=AT.at['brim']; D,A,tot,ink=I.DA; n=int(round((tot-.030)/.0170)); p=(tot-.030)/n; s=(A-.015)/p; k=np.floor(s); f=s-k-.5; on=(k>=0)&(k<n); y=(D-.0125)/.0270   # y 0 at the base line by the outer edge, 1 at the tip
    hw=.46*(1-y)*(1+.10*np.sin(np.pi*np.clip(y,0,1))); e=(hw-abs(f))*p          # distance inside the triangle's side, metres
    ln=lambda d,c,w:np.clip(1-((d-c)/w)**2,0,1); band=lambda c,w:ln(D,c,w)*(A>.012)*(A<tot-.012)
    tri=ln(e,.0006,.00085)*(y>-.02)*(y<1.02); hw2=.25*(1-(y-.06)/.56); in2=np.clip(((hw2-abs(f))*p)/.0006,0,1)*(y>.06)*(y<.62); dia=np.clip((1-abs(f)/.085-abs(y-.76)/.075)*3,0,1)
    small=np.clip((1-abs(((s+.5)%1)-.5)/.13-abs(y-.62)/.16)*3,0,1)*(s>.2)*(s<n-.2); up=ln(((s+.5)%1-.5)*p,0,.0006)*(y>.10)*(y<.42)*(s>.2)*(s<n-.2)
    g=np.maximum.reduce([tri*on,in2*on,dia*on,small,up,band(.0106,.0009),band(.0085,.0006)]); cov=ss(.12,.45,g)*ink
    thr=.5+.5*np.sin((A*1.0+D*.55)/.00062*TAU); G2=np.random.default_rng(8); sh=gaussian_filter(G2.normal(size=g.shape),2.2); sh/=sh.std()
    I2=Isl(0,.01,0,.01,K); I2.__dict__.update({x:getattr(I,x) for x in('x0','y1','k','w','h','X','Y','gx','gy')}); I2.H=I.H+cov*(np.sqrt(np.clip(g,0,1))*.00042+thr*.00010); I2.T=I.T*(1-.45*np.clip(gaussian_filter(cov,2.2)-cov,0,1))
    B=Atlas(AT.W/K+1e-6,AT.Hh/K+1e-6,K); B.put('brim',I2,j/K+1e-6,i/K+1e-6,rot=True); nr,_=B.save('cap-tumpal',qn=84); os.remove(OUT+'cap-tumpal-detail.webp') if 0 else None
    red=np.array([.2,0,0]); gold=np.array([.56,.385,.12]); lin=red*(1-cov[...,None])+gold*(.80+.17*thr+.05*sh)[...,None]*cov[...,None]; lin=np.where((cov>.5)[...,None],gold*(.80+.17*thr+.05*sh)[...,None],red); C=np.tile(red,(AT.Hh,AT.W,1)); R_=np.rot90(lin); C[i:i+R_.shape[0],j:j+R_.shape[1]]=R_; C=np.clip(C,0,1); S_=np.where(C<=.0031308,C*12.92,1.055*C**(1/2.4)-.055); Image.fromarray((S_*255+.5).astype(np.uint8)).save(OUT+'cap-tumpal-color.webp',quality=90,method=6); print('tumpal color',os.path.getsize(OUT+'cap-tumpal-color.webp')//1024,'KB')
    cv2.imwrite(W+'t/tumpal.jpg',(np.rot90(R_,-1)[...,::-1]**(1/2.2)*255))
    for f_ in('tall','petite'):
        q=json.load(open(OUT+f'cap-{f_}.json')); q['glb']=f'cap-{f_}.glb'; q['parts']['under']['maps']=dict(color='cap-tumpal-color.webp',nrm='cap-tumpal-nrm.webp',detail='cap-tumpal-detail.webp'); json.dump(q,open(OUT+f'cap-tumpal-{f_}.json','w'),indent=1)
if __name__=='__main__':
    for kind in (sys.argv[1:] or ['cap','fitted']):
        h,P,A,geo,ref=build(kind,'tall'); finish(kind,h,P); A.ref=ref; h,P,_,_,_=build(kind,'petite',A); finish(kind,h,P)
        if kind=='cap': tumpal(A)
