"""Draft + mesh + drape. draft(spec) -> dict; drape(g, fig, ...) runs the solver. All metres."""
import numpy as np,ctypes; from scipy.interpolate import LinearNDInterpolator; from scipy.sparse import coo_matrix,csr_matrix,identity; from scipy.sparse.linalg import spsolve
from pattern import *
W_='/home/claude/work/tees/'; S_=ctypes.CDLL('/tmp/sim.so')
def src(b): d=np.load(W_+f'loop-over-{b}.npz'); return d['P'],d['X'],d['cor']
def between(P,i,j): n=len(P); k=(j-i)%n; return P[(i+np.arange(k+1))%n]
F_,_,_=src(3); B_,_,_=src(0); S9,_,_=src(9)
armF=between(F_,412,470); armF=(armF-armF[0])/(armF[-1]-armF[0])   # underarm->shoulder tip, 0..1 both ways
q=between(B_,35,97)[::-1]; armB=(q-q[0])/(q[-1]-q[0])
cap=between(S9,133,253); cap=np.c_[1-cap[:,0]/cap[0,0],(cap[:,1]-cap[0,1])/(cap[:,1].max()-cap[0,1])]  # from right underarm over the top to left underarm; x 0..1
def nk(xn,d,p=2.15,n=60): t=np.linspace(0,np.pi/2,n); return np.c_[xn*np.cos(t)**(2/p),-d*np.sin(t)**(2/p)]  # neck point -> centre
def draft(s,h=.0102):
    s=dict(dict(back=.022,hemr=(3,.0095),neckr=(2,.008),ease=1.0,capk=1.0),**s); P={}; seg={}
    W,Wh,L,Xs,sd,ad,Xn=[s[k] for k in('W','Wh','L','Xs','sd','ad','Xn')]; yU=L-sd-ad
    def body(top,df,A,shift):
        tip=np.array([Xs,L-sd+shift]); un=np.array([W,yU]); hem=np.array([Wh,0]); n=np.array([Xn,L+shift]); r=[('hem',[-hem,hem]),('sideR',[hem,un]),('armR',un+A*(tip-un)),('shR',[tip,n]),('neck',None),('shL',None),('armL',None),('sideL',None)]
        if s.get('v') and shift==0:   # shirt front: neckline to the collar ends, then the open V. wearer's left (+x) laps over, so the V closes left of centre
            v=s['v']; e=v['xe']; q=nk(Xn-e,v['dc'],2.0)+[e,L]; a_=np.array([v['xv'],L-v['dv']]); m=lambda q:(np.asarray(q)*[-1,1])[::-1]; ed=lambda sg:np.array([[sg*e,L-v['dc']],a_])
            return [('hem',np.array([[-Wh,0],[Wh,0]])),('sideR',np.array([hem,un])),('armR',un+A*(tip-un)),('shR',np.array([tip,n])),('neckR',q),('vR',ed(1)),('vL',ed(-1)[::-1]),('neckL',m(q)),('shL',m([tip,n])),('armL',m(un+A*(tip-un))),('sideL',m([hem,un]))]
        a=nk(Xn,df); a=a+[0,n[1]]; nc=np.vstack([a,(a*[-1,1])[::-1][1:]]); m=lambda q:(np.asarray(q)*[-1,1])[::-1]; r[0]=('hem',np.array([[-Wh,0],[Wh,0]])); 
        return [r[0],('sideR',np.array([hem,un])),r[2],('shR',np.array([tip,n])),('neck',nc),('shL',m([tip,n])),('armL',m(un+A*(tip-un))),('sideL',m([hem,un]))]
    fr=body(L,s['df'],armF,0); bk=body(L,s['db'],armB,s['back']); d=lambda q:dict(q)
    la=ln(d(fr)['armR'])+ln(d(bk)['armR']); ch=s['caph']; 
    f=lambda w: ln(np.c_[cap[:,0]*w,cap[:,1]*ch]); lo,hi=.2,.9
    for _ in range(50): w=(lo+hi)/2; lo,hi=(w,hi) if f(w)<la*s['ease'] else (lo,w)
    ls=s['ls']; wo=s['wo'] if s['wo'] else w-.036; C=np.c_[(.5-cap[:,0])*w,cap[:,1]*ch+ls]; i=np.argmax(C[:,1]); 
    # the cap splits where the shoulder seam lands: match front armhole length
    def sleeve(front_left):
        lf=ln(d(fr)['armR'])/la; tot=ln(C); a=arc(C); k=(1-lf if front_left else lf)*tot; mid=at(C,[k]); c1=np.vstack([C[a<k-1e-6],mid]); c2=np.vstack([mid,C[a>k+1e-6]])
        segs=[('hem',np.array([[-wo/2,0],[wo/2,0]]))]; 
        if s.get('elbow'): pass
        return segs+[('unR',np.array([[wo/2,0],[w/2,ls]])),('capR',c1),('capL',c2),('unL',np.array([[-w/2,ls],[-wo/2,0]]))]
    n=lambda L:max(2,int(round(L/h))); hr,hd=s['hemr']; nr,nd=s['neckr']; dF,dB=d(fr),d(bk)
    sv=bool(s.get('v')); cn=dict(hem=2*n(Wh),side=n(yU-hr*hd),arF=n(ln(dF['armR'])),arB=n(ln(dB['armR'])),sh=n(ln(dF['shR'])-(0 if sv else nr*nd)),nF=0 if sv else 2*n(ln(dF['neck'])/2/.85),nB=2*n(ln(dB['neck'])/2/.85),sh_=0,shem=2*n(wo/2),un=n(np.hypot(ls,(w-wo)/2)-hr*hd*(0 if s.get('cuff') else 1)))
    bb={'hem':(hr,hd)} if sv else {'hem':(hr,hd),'neck':(nr,nd)}
    if sv: cn.update({k:n(ln(dF[k])) for k in('neckR','vR','vL','neckL')})
    for nm,sg,kn in(('front',fr,'nF'),('back',bk,'nB')): P[nm]=panel(nm,sg,dict(hem=cn['hem'],sideR=cn['side'],sideL=cn['side'],armR=cn['arF' if nm=='front' else 'arB'],armL=cn['arF' if nm=='front' else 'arB'],shR=cn['sh'],shL=cn['sh'],neck=cn[kn],**({k:cn[k] for k in('neckR','vR','vL','neckL')} if sv else {})),h,bb)
    for nm,fl in(('slR',True),('slL',False)): P[nm]=panel(nm,sleeve(fl),dict(hem=cn['shem'],unR=cn['un'],unL=cn['un'],capR=cn['arB' if fl else 'arF'],capL=cn['arF' if fl else 'arB']),h,{} if s.get('cuff') else {'hem':(hr,hd)})
    # welds. slR = the +x sleeve: seen from outside its front edge is on the left (capL)
    w_=[('front','sideR','back','sideL',1),('front','sideL','back','sideR',1),('front','shR','back','shL',1),('front','shL','back','shR',1),
        ('slR','capL','front','armR',1),('slR','capR','back','armL',1),('slL','capR','front','armL',1),('slL','capL','back','armR',1),('slR','unR','slR','unL',1),('slL','unR','slL','unL',1)]
    return finish(s,P,w_,cn,dict(w=w,wo=wo))
def finish(s,P,welds,cn,info):
    off={};n=0
    for k,p in P.items(): off[k]=n;n+=len(p.P)
    par=np.arange(n)
    def fd(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    def join(I,J):
        for a,b in zip(I,J): a,b=fd(a),fd(b); par[max(a,b)]=min(a,b)
    for a,sa,b,sb,r in welds:
        I,J=off[a]+P[a].seg[sa],off[b]+P[b].seg[sb]; assert len(I)==len(J),(a,sa,b,sb,len(I),len(J)); join(I,J[::-1] if r else J)
    root=np.array([fd(i) for i in range(n)]); u,sim=np.unique(root,return_inverse=True)   # sim[i]= solver vertex of render vertex i
    g=dict(spec=s,P=P,off=off,sim=sim,ns=len(u),info=info); F=np.vstack([p.F+off[k] for k,p in P.items()]); g['F']=F; g['uv']=np.vstack([p.P for p in P.values()]); g['pan']=np.concatenate([[k]*len(p.F) for k,p in P.items()]); g['tag']=np.concatenate([p.tag for p in P.values()]); g['Fs']=sim[F]; g['T2']=g['uv'][F]
    return g
def ribbon(g,ring,ring_len,width,rows,ratio,name,X0top=None):
    """sew a rib band on a closed ring of solver vertices. ratio = free edge length / seam length. New solver vertices are appended."""
    m=len(ring); r=np.linspace(1,ratio,rows+1); dh=width/rows; ids=[np.array(ring)]; n=g['ns']
    for j in range(rows): ids.append(n+np.arange(m)); n+=m
    F=[];T=[]
    for j in range(rows):
        for c in range(m):
            d=(c+1)%m; a,b=ring_len[c]*r[j],ring_len[c]*r[j+1]; A,B,C,D=ids[j][c],ids[j][d],ids[j+1][c],ids[j+1][d]; pa,pb,pc,pd=(-a/2,0),(a/2,0),(-b/2,dh),(b/2,dh)
            if (c+j)%2: F+=[(A,D,B),(A,C,D)];T+=[(pa,pd,pb),(pa,pc,pd)]   # ring runs with the panel edge, so the band winds the other way
            else: F+=[(A,C,B),(B,C,D)];T+=[(pa,pc,pb),(pb,pc,pd)]
    g.setdefault('ribs',{})[name]=dict(ids=np.array(ids),len=np.array(ring_len),width=width,ratio=ratio,F=np.array(F)); g['ns']=n; g['Fs']=np.vstack([g['Fs'],F]); g['T2']=np.vstack([g['T2'],np.array(T,float)]); g['tag']=np.r_[g['tag'],[name]*len(F)]; g['pan']=np.r_[g['pan'],[name]*len(F)]; return g
def neckring(g):
    """solver ids round the neck seam, and pattern lengths: front neck right->left then back neck"""
    a=g['off']['front']+g['P']['front'].seg['neck']; b=g['off']['back']+g['P']['back'].seg['neck']; l=np.r_[np.linalg.norm(np.diff(g['uv'][a],axis=0),axis=1),np.linalg.norm(np.diff(g['uv'][b],axis=0),axis=1)]
    r=np.r_[g['sim'][a][:-1],g['sim'][b][:-1]]; assert g['sim'][a][-1]==g['sim'][b][0]; return r,l
def constraints(g,kb=1.2e-4,kbs={},rho=.26,ce=2e-6,ces={}):
    F,T=g['Fs'],g['T2'].astype(float); n=g['ns']; e1=T[:,1]-T[:,0];e2=T[:,2]-T[:,0]; A=np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0])/2; m=np.zeros(n)
    dens=np.array([g['spec'].get('dens',{}).get(t,1) for t in g['tag']])
    for i in range(3): np.add.at(m,F[:,i],A*dens*rho/3)
    E=[];L=[];T_=[]
    for i,j in((0,1),(1,2),(2,0)): E.append(F[:,[i,j]]);L.append(np.linalg.norm(T[:,i]-T[:,j],axis=1));T_.append(np.arange(len(F)))
    E=np.sort(np.vstack(E),1);L=np.concatenate(L);T_=np.concatenate(T_); u,iv,c=np.unique(E,axis=0,return_inverse=True,return_counts=True); iv=iv.ravel(); Lm=np.bincount(iv,L)/c; o=np.argsort(iv,kind='stable'); st=np.r_[0,np.cumsum(c)[:-1]]
    tg=g['tag']; cee=np.full(len(u),ce); 
    for t,v in ces.items(): cee[np.unique(iv[tg[T_]==t])]=v
    two=np.where(c==2)[0]; f0,f1=T_[o[st[two]]],T_[o[st[two]+1]]; a,b=u[two,0],u[two,1]
    def cotpart(f,a,b):
        X=F[f]; ia=(X==a[:,None]).argmax(1);ib=(X==b[:,None]).argmax(1);ic=3-ia-ib; r=np.arange(len(f)); pa,pb,pc=T[f,ia],T[f,ib],T[f,ic]; cr=lambda u,v:np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])
        ca=((pb-pa)*(pc-pa)).sum(1)/cr(pb-pa,pc-pa); cb=((pa-pb)*(pc-pb)).sum(1)/cr(pa-pb,pc-pb); return ca,cb,X[r,ic]
    ca0,cb0,o0=cotpart(f0,a,b); ca1,cb1,o1=cotpart(f1,a,b); K=np.c_[cb0+cb1,ca0+ca1,-(ca0+cb0),-(ca1+cb1)]; k=np.maximum(np.array([kbs.get(t,kb) for t in tg[f0]]),np.array([kbs.get(t,kb) for t in tg[f1]])); 
    s=np.where(g['pan'][f0]!=g['pan'][f1],1.6,1.0); cb=(A[f0]+A[f1])/(3*k*s)
    # colour-free random order removes directional bias of Gauss-Seidel
    rg=np.random.default_rng(1); pe=rg.permutation(len(u)); pb=rg.permutation(len(two))
    A1=coo_matrix((np.ones(2*len(u)),(np.r_[u[:,0],u[:,1]],np.r_[u[:,1],u[:,0]])),shape=(n,n)).tocsr(); A3=((A1@A1+A1)@A1+A1).tocsr()
    g.update(m=m,E=u[pe],L=Lm[pe],ce=cee[pe],Bq=np.c_[a,b,o0,o1][pb],Kq=K[pb],cb=cb[pb],exi=A3.indptr,ex=A3.indices,adj=A1); return g
def field(fig,relief=.007):
    d=np.load(W_+f'sdf-{fig}.npz'); lo,h=d['lo'],float(d['h']); z=lo[2]+np.arange(d['T'].shape[2])*h; zc=d['jR'][2]; r=relief*d['rel']*np.clip((.05-np.abs(z-zc))/.02,0,1)[None,None]   # only deep in the armpit, never on the chest
    y=lo[1]+np.arange(d['T'].shape[1])*h; hy=.98 if fig=='tall' else .938; w=(.011 if fig=='tall' else .006)*np.clip((hy+.175-y)/.05,0,1)[None,:,None]   # stands clear of a jeans waistband
    return d['T']+r-w,lo,h,d['full'],d['A']+r,np.r_[d['jR'],d['jL']]
def run(g,x,v,fld,off,secs,sub=40,damp=2.,grav=1.,mu=.2,rs=.0072,vmax=2.5,pin=None,pinc=0,wmul=None,arm=(0,0),shr=(0,0)):
    D,lo,h,_,DA,jt=fld; f=lambda a:np.ascontiguousarray(a,np.float32); i=lambda a:np.ascontiguousarray(a,np.int32); p=lambda a:a.ctypes.data_as(ctypes.c_void_p); x=f(x).copy();v=f(v).copy(); w=f(1/g['m']) if wmul is None else f(wmul/g['m']); A=[w,i(g['E']),f(g['L']),f(g['ce']),i(g['Bq']),f(g['Kq']),f(g['cb']),f(D),i(D.shape),f(lo),f(np.broadcast_to(off,len(x))),f([0,-9.81*grav,0]),i(g['exi']),i(g['ex'])]; pn=f(pin) if pin is not None else None; c=ctypes.c_float; DA=f(DA); jt=f(jt)
    S_.run(len(x),p(x),p(v),p(A[0]),len(A[1]),p(A[1]),p(A[2]),p(A[3]),len(A[4]),p(A[4]),p(A[5]),p(A[6]),p(A[7]),p(DA),p(jt),c(np.radians(arm[0])),c(np.radians(arm[1])),c(shr[0]),c(shr[1]),p(A[8]),p(A[9]),c(h),p(A[10]),c(mu),p(A[11]),c(damp),c(rs),p(A[12]),p(A[13]),int(secs*60*sub),c(1/60/sub),c(vmax),p(pn) if pn is not None else None,c(pinc)); return x,v
# ---- start pose: the CLO drape itself, looked up edge-for-edge
_c={}
def clo(b):
    if b not in _c:
        o=np.load(W_+'over.npz'); s=o['B']==b; T=np.unique(np.c_[o['T'][s].ravel(),o['F'][s].ravel()],axis=0); uv=o['VT'][T[:,0]]*1.93; m=uv.min(0); lp=(src(b)[0]); r=np.unique(np.r_[np.random.default_rng(0).permutation(len(uv))[:9000],cKDTree(uv-m).query(lp)[1]]); _c[b]=(LinearNDInterpolator((uv-m)[r],o['V'][T[r,1]]*2.536),m)
    return _c[b][0]
SEG={'front':(3,dict(hem=(205,335),sideR=(335,412),armR=(412,470),shR=(470,505),neck=(505,35),shL=(35,70),armL=(70,128),sideL=(128,205))),
 'back':(0,dict(hem=(174,304),sideR=(304,381),armR=(381,443),shR=(443,478),neck=(478,0),shL=(0,35),armL=(35,97),sideL=(97,174))),
 'slR':(9,dict(hem=(6,102),unR=(102,133),cap=(133,253),unL=(253,6))),'slL':(6,dict(hem=(177,273),unR=(273,26),cap=(26,146),unL=(146,177)))}
def lookup(p,name,parmap=None):
    b,S=SEG[name]; P,X,_=src(b); n=len(p.P); uv=np.full((n,2),np.nan)
    for k,I in p.seg.items():
        if k in('capR','capL'):
            c=between(P,*S['cap']); L=ln(c); lr,ll=ln_cap(p); t=p.par[k]*(lr if k=='capR' else ll)+(0 if k=='capR' else lr); q=at(c,t/(lr+ll)*L)
        elif k in('neckR','vR','vL','neckL'):   # laid straight on the CLO front, measured from its neck point
            c=between(P,*S['neck']); cx=(c[0,0]+c[-1,0])/2; hw=abs(c[0,0]-c[-1,0])/2; r=p.P[I]; Xn=p.P[p.seg['neckR'][0],0]; Lt=p.P[p.seg['neckR'][0],1]; q=np.c_[cx+r[:,0]*hw/Xn,c[0,1]+(r[:,1]-Lt)]; o=np.argsort(c[:,0]); q[:,1]=np.minimum(q[:,1],np.interp(q[:,0],c[o,0],c[o,1])-.0005)
        else: c=between(P,*S[k]); q=at(c,p.par[k]*ln(c))
        uv[I]=q
    known=~np.isnan(uv[:,0]); e=np.vstack([p.F[:,[0,1]],p.F[:,[1,2]],p.F[:,[2,0]]]); A=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); A.data[:]=1; Lp=(csr_matrix((np.asarray(A.sum(1)).ravel(),(np.arange(n),np.arange(n))),shape=(n,n))-A); fr=~known
    r=-Lp[fr][:,known]@uv[known]; uv[fr]=np.c_[spsolve(Lp[fr][:,fr].tocsc(),r[:,0]),spsolve(Lp[fr][:,fr].tocsc(),r[:,1])]
    f=clo(b); c0=uv.mean(0)
    x=f(uv)
    for sh in(.002,.005,.01,.02,.04):
        bad=np.isnan(x[:,0]); 
        if not bad.any(): break
        q=uv[bad]+(c0-uv[bad])*sh/np.linalg.norm(c0-uv[bad],axis=1,keepdims=True); x[bad]=f(q)
    return x
def ln_cap(p): return tuple(ln(p.P[p.seg[k]]) for k in('capR','capL'))
def arm_line(fig,a0,side):
    r=np.load(f'/home/claude/work/shared/rig-{fig}.npz',allow_pickle=True); nm=[str(q) for q in r['names']]; H=r['H']; q=lambda n:H[nm.index(n)].astype(float)
    L=np.array([q('upper'+side),q('fore'+side),q('hand'+side)]); L=np.vstack([L,L[2]+(L[2]-L[1])*.6]); a=np.radians(a0)*(1 if L[1,0]>0 else -1); d=L-L[0]; c,s=np.cos(a),np.sin(a); return L[0]+np.c_[c*d[:,0]-s*d[:,1],s*d[:,0]+c*d[:,1],d[:,2]]
def on_line(L,t):
    a=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))]; f=lambda q:np.stack([np.interp(q,a,L[:,i]) for i in range(3)],-1); e=.03; d=f(t+e)-f(t-e); return f(t),d/np.linalg.norm(d,axis=-1,keepdims=True)
def tube_pos(L,t,th,r,sg):
    c,d=on_line(L,t); fr=np.array([0,0,1.])-d*d[:,2:]; fr/=np.linalg.norm(fr,axis=1,keepdims=True); o=np.cross(fr,d)*1.; o*=np.sign(o[:,:1])*sg; return c+r[:,None]*(o*np.cos(th)[:,None]+fr*np.sin(th)[:,None])
def tube_sleeve(g,k,p,x,fig,a0):
    """long sleeve: the CLO cap on top, then an even tube round the lifted arm"""
    sg=1 if k=='slR' else -1; L=arm_line(fig,a0,'R' if sg>0 else 'L'); 
    if L[1,0]*sg<0: L=arm_line(fig,a0,'L' if sg>0 else 'R')
    ls=g['spec']['ls']; w=np.interp(p.P[:,1],[0,ls],[g['info']['wo'],g['info']['w']]); un=np.r_[p.seg['unR'][-1],p.seg['capR'][-1]]; c0=x[un].mean(0); d=L[1]-L[0]; d/=np.linalg.norm(d); t0=max((c0-L[0])@d,.04); g.setdefault('arm',{})[k]=(L,t0,sg)
    t=t0+ls-p.P[:,1]; th=-sg*p.P[:,0]/w*2*np.pi; q=tube_pos(L,np.maximum(t,0),th,w/2/np.pi,sg); b=np.clip((ls-p.P[:,1])/min(.09,ls*.6),0,1)[:,None]; b=b*b*(3-2*b); return x*(1-b)+q*b
def start(g,tr=lambda n,x:x,tube=None):
    X=np.zeros((g['ns'],3)); c=np.zeros(g['ns'])
    for k,p in g['P'].items():
        x=lookup(p,k); sp=g['spec']
        if k in('front','back'): yU=sp['L']-sp['sd']-sp['ad']; x[:,1]-=(yU-.395)*np.clip(1-p.P[:,1]/yU,0,1)     # longer body than the CLO file
        elif not tube: sg=1 if k=='slR' else -1; x+=np.array([sg*.36,-.93,.0])*((sp['ls']-.144)*np.clip(1-p.P[:,1]/sp['ls'],0,1))[:,None]
        x=tr(k,x)
        if tube and k[:2]=='sl': x=tube_sleeve(g,k,p,x,*tube)
        s=g['sim'][g['off'][k]:g['off'][k]+len(p.P)]; np.add.at(X,s,x); np.add.at(c,s,1)
    X[c>0]/=c[c>0,None]
    for nm,r in g.get('ribs',{}).items():
        if nm!='collar':
            k='sl'+nm[-1]; L,t0,sg=g['arm'][k]; J,M=r['ids'].shape; hem=g['P'][k].P[g['P'][k].seg['hem']][:-1,0]; th=-sg*hem/g['info']['wo']*2*np.pi; rr=r['len'].sum()/2/np.pi
            for j in range(1,J): X[r['ids'][j]]=tube_pos(L,np.full(M,t0+g['spec']['ls']+r['width']*j/(J-1)),th,np.full(M,rr),sg)
            continue
        R=X[r['ids'][0]]; ctr=R.mean(0); 
        for j in range(1,len(r['ids'])): d=ctr-R; d[:,1]=0; d/=np.linalg.norm(d,axis=1,keepdims=True); X[r['ids'][j]]=R+(d*.75+np.array([0,.65,0]))*r['width']*j/(len(r['ids'])-1)
    return X

def drape(g,fig,X,a0=22,off=.004,settle=1.4,log=True,grav=1.,hold=.0006):
    """1 arms start thin and lifted inside the sleeves, 2 grow and lower while the body panels are lightly held to the CLO shape, 3 let go and settle"""
    fld=field(fig); v=np.zeros_like(X); pin=np.c_[X,np.ones(len(X))]; body=np.zeros(len(X)); n0=len(g['P']['front'].P)+len(g['P']['back'].P); body[g['sim'][:n0]]=1
    x,v=run(g,X,v,fld,off,.35,damp=20,grav=.1,vmax=.5,pin=pin,pinc=.003,arm=(a0,a0),shr=(.05,.02)); pb=np.c_[X,body]
    x,v=run(g,x,v,fld,off,.35,damp=12,grav=.2,vmax=.5,pin=pb,pinc=hold*3,arm=(a0,a0*.8),shr=(.02,0))
    x,v=run(g,x,v,fld,off,.9,damp=5,grav=grav,arm=(a0*.8,0),pin=pb,pinc=hold); x,v=run(g,x,v,fld,off,settle,damp=2.5,grav=grav); x,v=run(g,x,v,fld,off,.5,damp=12,grav=grav)
    if log: e=np.linalg.norm(x[g['E'][:,0]]-x[g['E'][:,1]],axis=1)/g['L']; b=np.argsort(-e)[:3]; print('strain',np.percentile(e,[1,50,99,99.9]).round(3),'vmax',np.linalg.norm(v,axis=1).max().round(3),'worst',[[round(float(q),3) for q in x[i]] for i in g['E'][b,0]],e[b].round(2),'hem y',x[:,1].min().round(3),'top',x[:,1].max().round(3))
    return x
