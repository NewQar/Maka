"""MAKA embroidery motifs -> thread lists (cm). See stitch.c for the 18 floats of a thread."""
import numpy as np, ctypes, os
lib=ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)),'stitch.so')); fp=ctypes.POINTER(ctypes.c_float); ci,cf=ctypes.c_int,ctypes.c_float
lib.threads.argtypes=[fp,ci,cf,cf,ci,ci,cf,fp,fp,fp]; lib.denim.argtypes=[cf,cf,ci,ci,cf,fp,ci,ci,cf,fp,fp,fp,fp]
P=lambda a:a.ctypes.data_as(fp)
def hexc(s): return np.array([int(s[i:i+2],16)/255 for i in(1,3,5)])
def pal(stops): # [(t,'#hex')...] -> f(t)
    t=np.array([a for a,_ in stops],float); c=np.array([hexc(b) for _,b in stops]); return lambda x:np.stack([np.interp(x,t,c[:,i]) for i in range(3)],-1)
def lerp(a,b,t): return a+(b-a)*t
def resample(p,ds=None,n=None):
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; m=n or max(2,int(round(s[-1]/ds))+1); q=np.linspace(0,s[-1],m); return np.c_[np.interp(q,s,p[:,0]),np.interp(q,s,p[:,1])]
def catmull(p,ds=.03):
    p=np.asarray(p,float); q=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]); o=[]
    for i in range(1,len(q)-2):
        t=np.linspace(0,1,40,endpoint=False)[:,None]; a,b,c,d=q[i-1:i+3]; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3))
    return resample(np.vstack(o+[p[-1:]]),ds)
def normals(p,closed=False):
    d=np.gradient(p,axis=0) if not closed else np.roll(p,-1,0)-np.roll(p,1,0); d/=np.hypot(*d.T)[:,None]+1e-9; return np.c_[-d[:,1],d[:,0]]
def at(curve,u):
    i=np.clip(u,0,1)*(len(curve)-1); k=np.clip(i.astype(int),0,len(curve)-2); f=(i-k)[...,None]; return curve[k]*(1-f)+curve[k+1]*f

class Emb:
    def __init__(s,seed=1): s.L=[]; s.rng=np.random.default_rng(seed); s.order=1.
    def add(s,p0,p1,rgb,r=.02,r1=None,z=.5,z1=None,arch=0,bow=0,kind=0,sheen=1,cj=.035,mid=None,order=None):
        p0=np.atleast_2d(p0);p1=np.atleast_2d(p1); n=len(p0); 
        if n==0: return
        R=s.rng; T=np.zeros((n,18),np.float32); T[:,0:2]=p0;T[:,4:6]=p1; m=(p0+p1)/2 if mid is None else mid; d=p1-p0
        m=m+np.c_[-d[:,1],d[:,0]]*(np.asarray(bow).reshape(-1,1) if np.ndim(bow) else bow); T[:,2:4]=m
        T[:,6]=r; T[:,7]=r if r1 is None else r1; c=np.broadcast_to(rgb,(n,3))*(1+R.normal(0,cj,(n,1)))+R.normal(0,cj*.25,(n,3)); T[:,8:11]=np.clip(c,0,1)
        T[:,11]=z; T[:,12]=z if z1 is None else z1; T[:,13]=arch; T[:,14]=s.order if order is None else order; T[:,15]=R.random(n); T[:,16]=kind; T[:,17]=sheen; s.L.append(T)
    def up(s,k=1): s.order+=k
    def arr(s): return np.ascontiguousarray(np.vstack(s.L)) if s.L else np.zeros((0,18),np.float32)
    # -------- satin border along a polyline (perpendicular little threads, padded like a cord)
    def satin(s,line,width,rgb,z=.5,arch=.55,sp=.030,r=.021,off=0.,slant=.25,rgb2=None,closed=False,wjit=.06,sheen=1.2,scal=None):
        if len(line)<3: return
        q=resample(line,sp); n=normals(q,closed); t=np.c_[n[:,1],-n[:,0]]; m=len(q); w=np.broadcast_to(np.interp(np.linspace(0,1,m),np.linspace(0,1,len(np.atleast_1d(width))),np.atleast_1d(width)),(m,)); R=s.rng
        sc=0.; az=1.
        if scal: k_=max(1,round(m*sp/scal[0])); b_=np.abs(np.sin(np.pi*np.arange(m)/m*k_)); sc=scal[1]*(b_**.7-.45); az=.55+.55*b_**.6
        a=q+n*((off+w/2)*(1+R.normal(0,wjit,m))+(sc if scal and scal[2]>0 else 0))[:,None]+t*(slant*w/2)[:,None]; b=q+n*((off-w/2)*(1+R.normal(0,wjit,m))-(sc if scal and scal[2]<0 else 0))[:,None]-t*(slant*w/2)[:,None]
        c=np.broadcast_to(rgb,(m,3)).copy()
        if rgb2 is not None: k=.5+.5*np.sin(np.arange(m)*sp*2.1+R.random()*6); k=k*.6+R.random(m)*.4; c=lerp(c,rgb2,k[:,None])
        s.add(a,b,c,r=r,z=z+R.normal(0,.012,m),arch=arch*az*np.clip(w/.22,.5,1.5),sheen=sheen,cj=.03)
    # -------- rope / stem stitch line
    def rope(s,line,width,rgb,rgb2=None,z=.4,arch=.35,stitch=.36,row=.042,r=.027,tilt=.10):
        ds=.03; q=resample(line,ds); m=len(q); n=normals(q); L=m*ds; R=s.rng; w=np.interp(np.linspace(0,1,m),np.linspace(0,1,len(width)),width); W=w.max(); rows=max(2,int(round(W/row)))
        if rgb2 is None: rgb2=rgb*.6
        for k in range(rows):
            f=(k+.5)/rows*2-1; st=np.arange(-R.random()*stitch,L,stitch*.62); st=st+R.normal(0,stitch*.12,len(st)); e=st+stitch*R.uniform(.85,1.2,len(st)); st=np.clip(st,0,L-.02);e=np.clip(e,0,L-.01); ok=e-st>.05; st,e=st[ok],e[ok]
            ia=np.clip((st/ds).astype(int),0,m-1); ib=np.clip((e/ds).astype(int),0,m-1); im=(ia+ib)//2; wa,wb,wm=w[ia],w[ib],w[im]; keep=wm>W*.02
            pa=q[ia]+n[ia]*((f-tilt)*wa/2)[:,None]; pb=q[ib]+n[ib]*((f+tilt)*wb/2)[:,None]; pm=q[im]+n[im]*(f*wm/2)[:,None]; mid=2*pm-(pa+pb)/2
            lit=(.5+.5*np.sum(n[im]*f*np.array([-.5,-.85]),1)); c=lerp(rgb2,rgb,np.clip(lit+R.normal(0,.14,len(lit)),0,1)[:,None]); dome=np.sqrt(max(0,1-f*f*.9)); rr=np.clip(r*np.maximum(wm/W,.35)**.5,.013,r)
            s.add(pa,pb,c,r=rr,z=z+(arch*2.2*dome*np.clip(wm/.5,.35,1.3))+R.normal(0,.03,len(pa)),arch=.10,mid=mid,cj=.06,sheen=.75)
    def knot(s,c,rad,rgb,z=1.):
        R=s.rng; m=7; a=R.random()*6.28+np.arange(m)*2*np.pi/m; c=np.asarray(c)
        for rr,zz in((rad*.72,0),(rad*.30,.18)):
            p=c+np.c_[np.cos(a),np.sin(a)]*rr; b=a+1.25; q=c+np.c_[np.cos(b),np.sin(b)]*rr; mm=c+np.c_[np.cos((a+b)/2),np.sin((a+b)/2)]*rr*1.25; s.add(p,q,rgb,r=rad*.42,z=z+zz,arch=.12,mid=mm,cj=.05)
    # -------- long-and-short filled lobe between a base curve and an outer curve
    def lobe(s,base,out,grad,z=.5,rows=((0,.36),(.24,.6),(.46,.84),(.68,.985)),sp=.033,r=.0205,dome=.35,bow=.03,lim=None,tone=0.,sheen=1.):
        R=s.rng; g=np.linspace(0,1,60)
        for (a,b) in ((0,.42),(.36,.75),(.68,.97)):  # underlay: wide flat threads so no cloth shows through
            rm=b; mid=at(base,g)*(1-rm)+at(out,g)*rm; cl=np.r_[0,np.cumsum(np.hypot(*np.diff(mid,axis=0).T))]; n=max(3,int(cl[-1]/.044)); u=np.interp((np.arange(n)+.5)/n*cl[-1],cl,g)
            c=np.clip(grad(np.full(n,(a+b)/2))*(.80+tone),0,1); s.add(at(base,u)*(1-a)+at(out,u)*a,at(base,u)*(1-b)+at(out,u)*b,c,r=.031,z=z-.10+dome*np.sin(np.pi*a*.9),z1=z-.10+dome*np.sin(np.pi*b*.9),cj=.04,sheen=.6)
        fk=[(R.uniform(.12,.88),R.uniform(.02,.05),R.uniform(-.16,-.08)) for _ in range(3)]+[(R.uniform(.2,.8),R.uniform(.04,.08),R.uniform(.05,.09)) for _ in range(2)]
        for k,(a,b) in enumerate(rows):
            rm=(a+b)/2+.06; mid=at(base,g)*(1-rm)+at(out,g)*rm; cl=np.r_[0,np.cumsum(np.hypot(*np.diff(mid,axis=0).T))]; n=max(3,int(cl[-1]/sp)); u=np.interp((np.arange(n)+R.random(n)*.7)/n*cl[-1],cl,g); u=np.clip(u,.004,.996)
            j=.075 if 0<k else .03; ra=np.clip(a+R.normal(0,j,n),0,.95); rb=np.clip(b+R.normal(0,.055 if k<len(rows)-1 else .008,n),ra+.06,.995); u2=np.clip(u+R.normal(0,.008,n),0,1)
            pa=at(base,u)*(1-ra)[:,None]+at(out,u)*ra[:,None]; pb=at(base,u2)*(1-rb)[:,None]+at(out,u2)*rb[:,None]
            # fold shading: broad light/dark lanes running throat->edge
            lane=tone+.055*np.sin(u*R.uniform(9,13)+R.random()*6)+.03*np.sin(u*31+R.random()*6)+sum(h*np.exp(-((u-p)/q)**2) for p,q,h in fk)-.10*np.exp(-(u/.07)**2)-.10*np.exp(-((1-u)/.07)**2)
            c=np.clip(grad(np.clip((ra+rb)/2+R.normal(0,.05,n),0,1))*(1+lane)[:,None],0,1); zz=z+R.normal(0,.03,n)+.025*k
            s.add(pa,pb,c,r=r*R.uniform(.9,1.1,n),z=zz+dome*np.sin(np.pi*np.clip(ra,0,1)*.9),z1=zz+dome*np.sin(np.pi*np.clip(rb,0,1)*.9),arch=.05,bow=R.normal(0,bow,n),sheen=sheen)

# ================= petal outlines (local: u along petal, v across), drawn by hand-ish parameters
def petal_outline(rng,L,W,r0,base=.32,peak=.60,ruff=.05,nr=6,notch=.06,bend=0.,sq=.85,n=220,half=.55):
    t=np.r_[np.linspace(0,peak,60,endpoint=False),peak+(1-peak)*np.sin(np.linspace(0,np.pi/2,60))]; x=np.clip(t/peak,0,1); x=x*x*(3-2*x)
    w=W*np.where(t<peak,base+(1-base)*x,np.clip(1-((t-peak)/(1-peak))**2,0,1)**(.5*sq)); p=np.r_[np.c_[t,-w],np.c_[t[::-1][1:],w[::-1][1:]]]; p[:,0]=r0+p[:,0]*(L-r0)
    p=resample(p,n=n); s=np.linspace(0,1,n); amp=np.sin(np.pi*s)**.6; nr2=nr*1.9
    f=np.sin(2*np.pi*nr*s+rng.random()*6.28)*.6+np.sin(2*np.pi*nr2*s+rng.random()*6.28)*.35+np.sin(2*np.pi*(nr*.5)*s+rng.random()*6.28)*.55; N=normals(p); p=p+N*(-1)*(f*amp*ruff*L)[:,None]*np.sign(-1)
    p[:,0]-=notch*L*np.exp(-((s-.5-rng.normal(0,.03))/.045)**2)
    p[:,1]+=bend*((p[:,0]-r0)/L)**2*L; return p
def rot(a): c,s=np.cos(a),np.sin(a); return np.array([[c,s],[-s,c]])  # row vectors, angle clockwise-from-x in image coords (y down)

PINKS={}
PINKS.update({ # throat -> edge
 'mid':dict(fill=pal([(0,'#b81560'),(.16,'#d63f80'),(.38,'#ea74a4'),(.68,'#f4a3c1'),(1,'#f9c4d7')]),edge='#fbd3e1',edge2='#ee93b7',vein='#9c0a45',line='#cf4886'),
 'pale':dict(fill=pal([(0,'#c73a78'),(.14,'#e26a9a'),(.36,'#f19dbd'),(.68,'#f8c2d4'),(1,'#fcdbe6')]),edge='#fde4ec',edge2='#f4afc8',vein='#a81253',line='#dd6c98'),
 'hot':dict(fill=pal([(0,'#8f0c48'),(.18,'#bb2168'),(.42,'#d94a85'),(.72,'#ea7ba7'),(1,'#f3a3c1')]),edge='#f7b9cf',edge2='#e2699a',vein='#760632',line='#b32a69'),
 # Bunga Raya
 'red':dict(fill=pal([(0,'#3d0210'),(.13,'#7a0719'),(.34,'#a60d1c'),(.7,'#c01a2a'),(1,'#d2333d')]),edge='#df4c52',edge2='#a81222',vein='#5c0414',line='#8c0a1c'),
 'crim':dict(fill=pal([(0,'#2f0210'),(.15,'#650618'),(.38,'#820a18'),(.72,'#9c1322'),(1,'#b02230')]),edge='#c23a42',edge2='#840c1a',vein='#430211',line='#74061a'),
 'rose':dict(fill=pal([(0,'#6d0626'),(.14,'#a81040'),(.34,'#d53a68'),(.7,'#e96d90'),(1,'#f293ab')]),edge='#f7b0c0',edge2='#dd5a80',vein='#8a0a34',line='#b8234f'),
 # Melur
 'cream':dict(fill=pal([(0,'#b9b377'),(.16,'#ded6a6'),(.42,'#f3ecd2'),(.75,'#fbf7ea'),(1,'#fffdf6')]),edge='#fffef9',edge2='#ece3c6',vein='#bdb684',line='#d3c799'),
 'ivory':dict(fill=pal([(0,'#a9a566'),(.18,'#d2c78e'),(.45,'#eadfb9'),(.75,'#f4ecd3'),(1,'#faf5e4')]),edge='#fdf9ec',edge2='#e0d3ab',vein='#aca56e',line='#c4b580')})

def one_petal(E,M,ang,L,W,r0,C,o,lift,rng,nvein=6,border=.20,vlen=.62,**kw):
    out=petal_outline(rng,L,W,r0,**kw); n=len(out); b=np.linspace(-1,1,40); base=np.c_[np.full(40,r0*.55),b*r0*.62]; A=rot(ang)@M; tr=lambda p:p@A+o
    O,B=tr(out),tr(base); tone=rng.normal(0,.035)
    E.lobe(B,O,lambda t:C['fill'](t),z=lift,tone=tone)
    # inset accent line (split stitch) just inside the satin edge
    N=normals(O); cen=O.mean(0); sg=np.sign(np.sum(N*(cen-O),1).sum()); inn=O+N*sg*(border*1.12); i0,i1=int(n*.10),int(n*.90)
    ln=resample(inn[i0:i1],.17); E.add(ln[:-1]+(ln[1:]-ln[:-1])*-.05,ln[1:],hexc(C['line']),r=.021,z=lift+.36,arch=.10,cj=.07)
    k0,k1=int(n*.04),int(n*.96); sc=np.sqrt(abs(np.linalg.det(M))); E.satin(O[k0:k1]+N[k0:k1]*sg*border*.42,np.array([.5,.85,1,1,1,1,.85,.5])*border*sc**.5,hexc(C['edge']),z=lift+.10,arch=.66,rgb2=hexc(C['edge2']),scal=(border*1.75*sc**.5,border*.42*sc**.5,-sg))
    # veins: tapering, sometimes forked, following the fan
    q=np.linspace(.17,.83,nvein)+rng.normal(0,.018,nvein)
    for i,u in enumerate(q):
        u=np.array([u]); f=1-abs(u[0]-.5)*1.1; ln_=vlen*rng.uniform(.72,1.08)*(.65+.5*f); pa,pt=at(B,u),at(O,u); a=pa+(pt-pa)*.02; e=pa+(pt-pa)*ln_; d=(pt-pa)/np.hypot(*(pt-pa).T); nn=np.c_[-d[:,1],d[:,0]]; v=hexc(C['vein'])
        for j,(w,fr) in enumerate(((-.022,.86),(.022,.93),(0,1.))):
            E.add(a+nn*w*1.6,a+(e-a)*fr+nn*w*.4,v*rng.uniform(.9,1.12),r=.030,r1=.014,z=lift+.44,arch=.22,bow=rng.normal(0,.035),cj=.05)
        if rng.random()<.45: f0=a+(e-a)*.55; E.add(f0,f0+(e-a)*.42+nn*rng.choice([-1,1])*.16*L/3,v,r=.022,r1=.011,z=lift+.46,arch=.15)
    E.up()

def throat(E,o,M,r0,ang,C,z,rng,look):
    # trumpet mouth: deep pink far wall, golden floor bleeding out in long uneven stitches, cream guide lines, 4 paired stamens
    sh=np.array(look)*r0; floor=D(90)+rng.normal(0,.15)
    for k,(ra,rb,n) in enumerate(((.55,1.25,70),(.35,.95,64),(.10,.62,46))):
        a=np.linspace(0,2*np.pi,n,endpoint=False)+rng.normal(0,.035,n); U=np.c_[np.cos(a),np.sin(a)]; g=np.clip(.5+.62*np.cos(a-floor),0,1)  # 1 on the floor side
        deep=np.array([hexc(C['vein'])*.72,hexc(C['vein'])*.95,hexc(C['line'])][2-k] if k<3 else 0); gold=[hexc('#fbe3a0'),hexc('#f2c13e'),hexc('#c97a1c')][k]
        c=lerp(deep,gold,np.clip(g*1.5-.25+rng.normal(0,.10,n),0,1)[:,None]); L=rb*(1+(.38*g if k==0 else .1*g)+rng.normal(0,.10,n)); d=.16*(2-k)
        E.add((U*(r0*ra)+sh)@M+o,(U*(r0*L)[:,None]+sh*(1-rb*.5))@M+o,c,r=.022,z=z+d-.08,z1=z+d+.08,arch=.10)
    E.up(); w=r0*.40; q=np.linspace(-1,1,26); h=np.sqrt(1-q*q*.96)*r0*.26; up=np.array([0,-1.])@rot(floor-D(90)); si=np.array([-up[1],up[0]]); c=sh+up*r0*.06
    E.add((c+si*(q*w)[:,None]-up*h[:,None])@M+o,(c+si*(q*w)[:,None]+up*h[:,None])@M+o,hexc(C['vein'])*.42,r=.022,z=z+.06,arch=.05,sheen=.4); E.up()
    for i,aa in enumerate((-.62,-.24,.22,.60)):
        aa=floor+aa+rng.normal(0,.08); u=np.array([np.cos(aa),np.sin(aa)]); p1=(u*r0*rng.uniform(.95,1.45)+sh)@M+o; p0=(c-up*0+u*r0*.05)@M+o
        E.add(p0,p1,hexc('#fff0d2'),r=.030,r1=.024,z=z+.32,arch=.30,bow=(-1)**(i<2)*.16+rng.normal(0,.05)); E.knot(p1,.068,hexc('#f0b92e' if i%2 else '#fbdc77'),z=z+.55)
    E.up()

# 8 blossom variants of Tabebuia rosea: 2 upper + 3 lower ruffled lobes; angles, length, width, notch.. drawn individually
D=np.deg2rad
VAR={
 'A':dict(p=[(-128,.86,.40,.05),(-52,.88,.41,.07),(168,.95,.40,.05),(16,.97,.42,.06),(92,1.06,.50,.10)],M=[[1,0],[0,1]],look=(0,-.12)),
 'B':dict(p=[(-118,.80,.43,.03),(-60,.78,.40,.06),(158,1.0,.43,.08),(24,.93,.40,.04),(88,1.02,.46,.05)],M=[[1,0],[0,.80]],look=(0,-.28)),
 'C':dict(p=[(-140,.92,.38,.07),(-66,.82,.44,.04),(150,.88,.42,.04),(8,1.0,.40,.09),(78,1.04,.45,.06)],M=[[.84,.10],[-.05,1]],look=(.22,-.1)),
 'D':dict(p=[(-110,.74,.42,.05),(-44,.90,.43,.04),(176,.86,.41,.08),(28,1.02,.44,.05),(104,1.04,.48,.11)],M=[[.95,-.12],[.10,.88]],look=(-.2,-.2)),
 'E':dict(p=[(-132,.78,.38,.04),(-70,.84,.38,.08),(-8,.92,.42,.05),(60,.98,.42,.07),(136,1.0,.46,.05)],M=[[1,0],[0,1]],look=(0,0)),
 'F':dict(p=[(-122,.72,.44,.06),(-58,.70,.44,.05),(162,1.02,.42,.05),(18,1.04,.42,.06),(90,1.10,.52,.08)],M=[[1,0],[0,.64]],look=(0,-.42)),
}
def bloom(E,x,y,size,var='A',ang=0.,col='mid',seed=0,z0=0.):
    """size = overall width in cm"""
    rng=np.random.default_rng(seed*7919+ord(var[0])); E.rng=np.random.default_rng(seed+99); V=VAR[var]; C=PINKS[col]; R=size/2.02; o=np.array([x,y],float); M=np.array(V['M'],float)@rot(D(ang)); r0=.13*R+.10; z=.45+z0
    idx=[0,1,2,3,4] if rng.random()<.5 else [1,0,3,2,4]
    for k,i in enumerate(idx):
        a,l,w,nt=V['p'][i]; one_petal(E,M,D(a+rng.normal(0,4)),R*l*rng.uniform(.96,1.05),R*w*rng.uniform(1.12,1.28),r0,C,o,z+.16*k,rng,nvein=int(rng.integers(5,8)),border=.205+.014*size,ruff=rng.uniform(.024,.040),nr=rng.uniform(4.2,6.8),notch=nt*.9,bend=rng.normal(0,.06),peak=rng.uniform(.60,.68),base=.36)
    throat(E,o,M,r0,D(90),C,z+.75,rng,V['look']); E.up()

def tube(E,p0,p1,w0,w1,C,z,bow=0.,gr=None,edge=True,sp=.036):
    """funnel filled lengthwise p0 (narrow) -> p1 (wide)"""
    p0,p1=np.array(p0,float),np.array(p1,float); d=p1-p0; L=np.hypot(*d); d/=L; n=np.array([-d[1],d[0]]); t=np.linspace(0,1,40); wid=w0+(w1-w0)*(t**1.6*.75+.25*np.sin(np.pi*np.clip(t*1.25,0,1)/2)); c=p0+d*(t*L)[:,None]+n*(bow*np.sin(np.pi*t))[:,None]
    A=c-n*wid[:,None]/2; B=c+n*wid[:,None]/2; R=E.rng
    for k,(a,b) in enumerate(((0,.38),(.28,.7),(.58,1.0))):
        m=max(4,int(np.interp((a+b)/2,t,wid)/sp)); f=np.clip((np.arange(m)+R.random(m)*.6)/m,0.02,.98); ta=np.clip(a+R.normal(0,.05,m)*(k>0),0,1); tb=np.clip(b+R.normal(0,.05,m)*(k<2),0,1); tm=(ta+tb)/2
        P_=lambda t_:at(A,t_)*(1-f)[:,None]+at(B,t_)*f[:,None]; a_,b_,m_=P_(ta),P_(tb),P_(tm); col=gr(np.clip(tm+R.normal(0,.05,m),0,1))*(1-.30*np.abs(f-.42)[:,None]**1.3*2); E.add(a_,b_,col,r=.0215,z=z+.75*np.sin(np.pi*f)+R.normal(0,.03,m),arch=.05,mid=2*m_-(a_+b_)/2)
    if edge:
        for S in(A,B): E.satin(S,np.array([.07,.10,.12]),hexc(C['edge2']),z=z+.05,arch=.35)
    E.up(); return n,d
def calyx(E,p,d,w,L,z,col='#5d2430',col2='#8a3a3f'):
    p=np.array(p,float); n=np.array([-d[1],d[0]]); t=np.linspace(0,1,30); a=p-d*L*.35; 
    for sgn in(-1,1,0):
        lo=np.array([a+d*(L*1.25*x)+n*(sgn*w*.42*np.sin(np.pi*min(1,x*.8+.12))) for x in t]); E.satin(lo,np.array([.35,.9,1,.8,.25])*w*.62,hexc(col),z=z+.2+.15*(sgn==0),arch=.5,rgb2=hexc(col2),slant=1.1,sheen=.9)
    E.up()
def sidebloom(E,x,y,size,ang=0.,col='mid',seed=0,stem=1.0):
    """trumpet seen from the side; x,y = mouth centre; ang = direction the mouth points (deg, y down)"""
    rng=np.random.default_rng(seed*131+7); E.rng=np.random.default_rng(seed+5); C=PINKS[col]; d=np.array([np.cos(D(ang)),np.sin(D(ang))]); n=np.array([-d[1],d[0]]); o=np.array([x,y],float); R=size/2.0; z=.45
    M=np.array([[.62,0],[0,1.]])@np.array([d,n])  # local x (mouth dir) squashed
    for a,l,w in((-62,.92,.42),(58,.90,.42),(-4,.80,.46)): one_petal(E,M,D(a+rng.normal(0,5)),R*l,R*w,.20*R,C,o+d*.10*R,z,rng,nvein=4,border=.19,ruff=.03,nr=5.,notch=.05,vlen=.5); z+=.14
    q=np.linspace(-1,1,60); h=np.sqrt(1-q*q*.98)*.20*R; b=o+n*(q*.40*R)[:,None]; E.add(b-d*h[:,None],b+d*h[:,None]*1.1,pal([(0,'#6a0a30'),(.45,'#8e1c40'),(.62,'#d9962c'),(1,'#f8df8a')])(np.clip((q+1)/2+E.rng.normal(0,.06,60),0,1)),r=.022,z=z+.1,arch=.1); E.up()
    p0=o-d*size*.62; g=pal([(0,'#a8245f'),(.3,'#d95a8e'),(.7,'#f09cbd'),(1,'#f9cfdd')]) if col!='pale' else pal([(0,'#c24a7c'),(.3,'#e88bb0'),(.7,'#f7c0d3'),(1,'#fde3eb')])
    tube(E,p0,o+d*.02*R,.30+.03*size,.80*R,C,z+.15,bow=rng.normal(0,.10),gr=g)
    for a,l,w in((-128,.66,.40),(128,.70,.42),(178,.52,.44)): one_petal(E,M,D(a+rng.normal(0,5)),R*l,R*w,.16*R,C,o+d*.06*R,z+.5,rng,nvein=4,border=.18,ruff=.03,nr=4.5,notch=.05,vlen=.5); z+=.12
    calyx(E,p0,d,.42+.03*size,.75,z+.1); E.up(); return p0-d*.3
def bud(E,x,y,L=2.2,ang=-90,col='mid',seed=0,w=None,cal=('#5d2430','#8a3a3f'),cl=.30):
    """x,y = base (calyx) ; points along ang"""
    rng=np.random.default_rng(seed+31); E.rng=np.random.default_rng(seed+5); C=PINKS[col]; d=np.array([np.cos(D(ang)),np.sin(D(ang))]); o=np.array([x,y],float); w=w or L*.42; z=.45
    for a,l,ww,of in((-9,.98,.62,-.20),(9,.95,.62,.20),(0,1.,.56,0)):
        n=np.array([-d[1],d[0]]); one_petal(E,rot(0)@np.eye(2),D(ang+a),L*l,w*ww,.12,C,o+n*of*w*.6,z,rng,nvein=2,border=.11,ruff=.004,nr=3.,notch=0,peak=.42,base=.45,vlen=.6,sq=1.15); z+=.16
    calyx(E,o+d*.12,d,w*.62,L*cl,z,*cal); E.up()
BARK=(hexc('#6b3a30'),hexc('#260f0e'))
def branch(E,pts,w0,w1,knobs=2,seed=0,col=BARK,z=.35,wob=.10):
    rng=np.random.default_rng(seed+17); E.rng=np.random.default_rng(seed+5); q=catmull(pts); m=len(q); t=np.linspace(0,1,m); L=m*.03; N=normals(q)
    # hand-drawn wobble + nodes
    k=max(3,int(L/1.6)); wv=np.interp(t,np.linspace(0,1,k),rng.normal(0,1,k)); from_=np.convolve(np.pad(wv,20,'edge'),np.hanning(41)/np.hanning(41).sum(),'valid')[:m]; q=q+N*(from_*wob*np.sin(np.pi*np.clip(t,0,1))**.5)[:,None]
    w=w0+(w1-w0)*t**.85; w=w*(1+.10*np.interp(t,np.linspace(0,1,k+2),rng.normal(0,1,k+2)))
    for _ in range(knobs): c=rng.uniform(.1,.9); w=w+.28*w*np.exp(-((t-c)*L/.35)**2)
    E.rope(q,w,*col,z=z); E.up(); return q

LEAF={'deep':('#1d3d2c','#38664a','#62875c','#12281b'),'olive':('#3a4a24','#66793a','#93a05a','#232d14'),'sage':('#3f5a48','#6d8a6c','#9db08d','#26392c')}
def leaf(E,x,y,L,W,ang,col='deep',seed=0,serr=0.,bend=0.,z=.32,side=0):
    """x,y = leaf base; threads slant from midrib to edge like a real satin leaf"""
    rng=np.random.default_rng(seed+77); E.rng=np.random.default_rng(seed+5); dk,md,lt,vn=[hexc(c) for c in LEAF[col]]; d=np.array([np.cos(D(ang)),np.sin(D(ang))]); n=np.array([-d[1],d[0]]); o=np.array([x,y],float)
    t=np.linspace(0,1,160); mid=np.c_[t*L,bend*L*np.sin(np.pi*t*.9)]; wd=W/2*np.sin(np.pi*t**.80)**.85*(1-.25*t); tr=lambda p:o+p[:,:1]*d+p[:,1:]*n
    for sg in(-1,1):
        ww=wd*(1+serr*(((t*9.)%1)-.5)*np.sin(np.pi*t))*(1-.15*side*sg); ed=mid+np.c_[0*t,sg*ww]; litside=(n*sg)@np.array([-.55,-.8])
        for k,(a,b) in enumerate(((-.12,.97),(0,.55),(.42,.99))):
            m=int(L/(.017 if k else .024)); u=(np.arange(m)+rng.random(m))/m*.98-.10*(k==0); u=np.clip(u,0,1); v=np.clip(u+.16*(b if k<2 else 1),0,1); ua=np.clip(u+.16*max(a,0),0,1)
            A=at(mid,ua)*(1-max(a,0))+at(ed,ua)*max(a,0); jb=np.clip(b+rng.normal(0,.06,m)*(k<2),0,1)[:,None]; B=at(mid,v)*(1-jb)+at(ed,v)*jb; g=np.clip((max(a,0)+b)/2+rng.normal(0,.10,m)+.18*litside,0,1); c=np.where((g<.5)[:,None],lerp(dk,md,g[:,None]*2),lerp(md,lt,(g[:,None]-.5)*2)); E.add(tr(A),tr(B),c*(.8 if k==0 else 1),r=.034 if k==0 else .021,z=z+(0 if k==0 else .10)+.16*max(a,0),z1=z+(0 if k==0 else .10)+.18*b,arch=.10,cj=.05)
        E.satin(tr(ed)[2:-1],np.array([.05,.10,.11,.09,.04]),lerp(md,lt,.75),z=z+.14,arch=.35,rgb2=md,slant=.8)
        for q in np.linspace(.14,.80,6): p0=at(mid,np.array([q]));p1=at(mid,np.array([q+.15]))*.22+at(ed,np.array([min(1,q+.15)]))*.78; E.add(tr(p0),tr(p1),vn,r=.020,r1=.010,z=z+.34,arch=.12,bow=.06*sg)
    E.up(.2); E.rope(tr(mid),np.array([.17,.13,.05]),lerp(md,dk,.5),vn,z=z+.30,arch=.12,r=.022); E.up()
def hibiscus(E,x,y,size,ang=90.,col='red',seed=0,sq=1.,z0=0.,open_=1.):
    """Bunga Raya. ang = where the staminal column leans"""
    rng=np.random.default_rng(seed*31+3); E.rng=np.random.default_rng(seed+9); C=PINKS[col]; R=size/2.0; o=np.array([x,y],float); a0=D(ang); al=rot(a0); M=np.diag([1.,1.])  # squash along the lean direction
    S=al.T@np.diag([sq,1.])@al; r0=.11*R; z=.45+z0
    for k in range(5):
        a=a0+np.pi+D(72*k*2+rng.normal(0,5)); L=R*rng.uniform(.94,1.07)*(1 if k!=2 else open_)
        one_petal(E,S,a,L,L*rng.uniform(.56,.64),r0,C,o,z+.17*k,rng,nvein=int(rng.integers(7,10)),border=.18+.013*size,ruff=rng.uniform(.018,.032),nr=rng.uniform(4.5,7),notch=rng.uniform(.0,.05),bend=.16+rng.normal(0,.03),peak=rng.uniform(.60,.70),base=.30,vlen=.80)
    z+=.95; m=60; a=np.linspace(0,2*np.pi,m,endpoint=False); U=np.c_[np.cos(a),np.sin(a)]; E.add(o+(U*r0*.1)@S,o+(U*(r0*rng.uniform(1.1,1.7,m))[:,None])@S,hexc(C['vein'])*.55,r=.024,z=z-.1,arch=.06,sheen=.5); E.up()
    u=np.array([np.cos(a0),np.sin(a0)]); n=np.array([-u[1],u[0]]); Lc=R*.88; b=rng.choice([-1,1])*rng.uniform(.10,.20); cv=catmull([o,o+u*Lc*.35+n*b*Lc*.35,o+u*Lc*.72+n*b*Lc*.55,o+u*Lc+n*b*Lc*.45]); tip=PINKS['rose'] if col!='rose' else PINKS['pale']
    E.rope(cv,np.array([.34,.28,.22,.18]),hexc('#f3a3a8'),hexc('#b3243c'),z=z+.25,arch=.45,r=.024); E.up(); N=normals(cv); nk=int(26+size*1.6)
    for t,sd in zip(np.sort(rng.uniform(.38,.94,nk)),rng.uniform(-1,1,nk)):
        i=int(t*(len(cv)-1)); p=cv[i]; q=p+N[i]*sd*(.16+.030*size)*rng.uniform(.75,1.2)+(cv[-1]-cv[0])/Lc*rng.uniform(0,.14); E.add(p,q,hexc('#f7d7b0'),r=.016,z=z+.5,z1=z+.7,arch=.2); E.knot(q,rng.uniform(.058,.082),lerp(hexc('#f3b51f'),hexc('#ffe27a'),rng.random()),z=z+.75)
    e=cv[-1]
    for j in range(5): aa=a0+(j-2)*.42+rng.normal(0,.06); q=e+np.array([np.cos(aa),np.sin(aa)])*(.24+.022*size); E.add(e,q,hexc('#f0a9a4'),r=.021,z=z+.6,arch=.2); E.up(.1); E.knot(q,.092,hexc('#c3122c'),z=z+.85)
    E.up()
def jasmine(E,x,y,size,ang=0.,col='cream',seed=0,sq=1.,z0=0.):
    """Melur (sambac): two whorls of slim petals round a rolled heart"""
    rng=np.random.default_rng(seed*37+1); E.rng=np.random.default_rng(seed+9); C=PINKS[col]; R=size/2.; o=np.array([x,y],float); S=np.diag([1.,sq])@rot(D(ang)); z=.42+z0
    for ring,(m,l,w) in enumerate(((8,1.,.30),(6,.66,.26))):
        off=rng.random()*6.28; seq=rng.permutation(m) if ring==0 else np.arange(m)
        for i in seq: one_petal(E,S,off+i*2*np.pi/m+rng.normal(0,.07),R*l*rng.uniform(.92,1.08),R*w*rng.uniform(.95,1.15),.09*R,C,o,z,rng,nvein=2,border=.085,ruff=.008,nr=2.5,notch=-.03,bend=rng.normal(0,.12),peak=rng.uniform(.60,.70),base=.34,vlen=.5,sq=.95); z+=.05
        z+=.16
    for k in range(3): aa=ang+k*2.1; u=np.array([np.cos(aa),np.sin(aa)]); one_petal(E,S,aa,R*.34,R*.17,.02,C,o-(u*R*.12)@S,z+.12*k,rng,nvein=0,border=.07,ruff=.0,nr=2,notch=0,peak=.5,base=.6,sq=1.2)
    E.knot(o,.07,hexc('#e6cf72'),z=z+.6); E.up()
