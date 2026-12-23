"""Compose one leg sheet (84 x 112 cm, outseam in the middle) : denim wash + rips + embroidery -> front/back panels."""
import numpy as np, cv2, os, sys, time
from embro import *
W,H,PPC=84.,112.,40; SS=3; MP=10
OUT='/home/claude/work/art/'
def nz(shape,cell,seed,oct=1):
    r=np.random.default_rng(seed); o=np.zeros(shape,np.float32); a=1.;T=0
    cx,cy=(cell,cell) if np.isscalar(cell) else cell
    for k in range(oct):
        g=r.random((int(shape[0]/cy*2**k)+4,int(shape[1]/cx*2**k)+4)).astype(np.float32); o+=a*cv2.resize(g,(shape[1],shape[0]),interpolation=cv2.INTER_CUBIC); T+=a; a*=.5
    return (o/T-.5)*2
def blur(a,s): return cv2.GaussianBlur(a,(0,0),s)
def fade_map(leg,ds,rips,seed):
    """0 = untouched indigo, 1 = white. f>0 front, f<0 back"""
    h,w=int(H*MP),int(W*MP); y,x=np.mgrid[0:h,0:w].astype(np.float32); y=(y+.5)/MP; X=(x+.5)/MP-42; f=X if leg=='R' else -X; w_=ds['wash']; r=seed
    wob=nz((h,w),40,r+1,2)*1.1; fw=f+wob; yw=y+nz((h,w),50,r+2,2)*2.2
    g=lambda c,s,v:np.exp(-np.abs((v-c)/s)**2.2); sg=lambda a,b,v:1/(1+np.exp(-(v-a)/b))
    F=np.full((h,w),w_['base'],np.float32)
    # ONE clear gradient: worn front plane (thigh -> knee, easing out down the shin), mid blue left at outseam, inseam and hem
    col=np.exp(-np.abs((fw-15.5)/10.2)**2.1); F+=col*(w_['thigh']*sg(18,4.2,yw)*(1-.52*sg(56,5.5,yw))*(1-.80*sg(80,6,yw))+w_['knee']*g(60,9,yw)*g(15,8.5,fw))
    colb=np.exp(-np.abs((fw+18)/11)**2.1); F+=colb*(w_['seat']*g(21,12,yw)+w_['thigh']*.42*sg(28,4,yw)*(1-.85*sg(78,8,yw)))
    # whiskers: hand set creases fanning from the crotch towards the outer hip, each a light ridge with a darker valley below
    wh=np.zeros((h,w),np.float32); R=np.random.default_rng(r+3)
    for k,(x0,y0,x1,y1,b,a) in enumerate(((31,24.5,9,16.5,1.4,1.),(32,27.5,7,21.5,1.6,.9),(32,30.5,8,27.5,1.5,.75),(30,34,10,33.5,1.2,.55),(27,38.5,12,40.5,1.,.4),(24,21,12,12.,.9,.5))):
        t=np.linspace(0,1,60); p=np.c_[x0+(x1-x0)*t+R.normal(0,.3),y0+(y1-y0)*t+b*np.sin(np.pi*t)+.35*np.sin(t*9+R.random()*6)]; L=np.zeros((h,w),np.float32); X_=(p[:,0] if leg=='R' else -p[:,0])+42
        for i in range(59): cv2.line(L,(int(X_[i]*MP),int(p[i,1]*MP)),(int(X_[i+1]*MP),int(p[i+1,1]*MP)),float(np.sin(np.pi*min(1,.15+t[i]*.9))**.8),int(3+7*np.sin(np.pi*t[i])))
        wh+=a*(blur(L,5)*1.25-.75*np.roll(blur(L,9),13,0))
    F+=w_['whisk']*wh
    # honeycomb behind the knee: crossing creases, back only
    hc=np.zeros((h,w),np.float32); 
    for k in range(9):
        for sg in(-1,1):
            p=np.array([[-3-27*t,53+k*2.6+sg*(1.7*np.sin(t*np.pi*2.4+k*.9))-3.0*np.sin(np.pi*t)] for t in np.linspace(0,1,40)])+R.normal(0,.12,(40,2)); X_=(p[:,0] if leg=='R' else -p[:,0])+42; 
            for i in range(39): cv2.line(hc,(int(X_[i]*MP),int(p[i,1]*MP)),(int(X_[i+1]*MP),int(p[i+1,1]*MP)),float(np.sin(np.pi*i/38)),4)
    F+=w_['honey']*(blur(hc,3.4)*1.3-blur(hc,9)*.8)*g(-16,11,f)*g(63,12,y)
    # stone wash clouds + vertical slub streaks
    F+=w_['cloud']*(nz((h,w),34,r+5,3)*.45+nz((h,w),3.2,r+16,2)*.5+nz((h,w),1.6,r+17,1)*.4)
    # seam edges: rope-like slanted abrasion at outseam, inseams, hem and waist seam
    def ropey(u,v,cell,sd): # u along the seam, v across; slanted noise 0..1
        n1=nz((8,4000),(cell*MP,40),sd,1)[4]; n2=nz((8,4000),(cell*4.3*MP,40),sd+1,1)[4]; k=np.clip(((u+v*.9)*MP).astype(int)%4000,0,3999); return np.clip(.55+.42*n1[k]+.45*n2[k],0,1.3)
    a1=ropey(y,np.abs(f),.75,r+8); wid=.55+.30*ropey(y,0*y,2.3,r+21)
    F+=w_['seam']*(np.exp(-((np.abs(f)-.50)/(.42*wid))**2)*a1*np.clip(ropey(y,0*y,5.5,r+33)*1.2,.15,1)+.38*np.exp(-(np.abs(f)/1.7)**2)*ropey(y,np.abs(f),2.1,r+22))-w_['seam']*.35*np.exp(-(f/.14)**2)
    hm=ropey(X+60,(y-104),.85,r+11); F+=w_['hem']*(np.exp(-(np.clip(np.abs(y-105.7)-.10,0,9)/.26)**2)*(.12+.62*hm)*ropey(X+60,(y-104),3.1,r+31)+.62*np.exp(-((y-104.6)/.75)**2)*hm+.35*np.exp(-((y-103.3)/.45)**2)*ropey(X+60,(y-104),1.4,r+12)+.22*g(106,6,yw))
    F+=w_['hem']*.18*np.exp(-((y-2.6)/.9)**2)*ropey(X+60,y,1.2,r+13)
    for (rf,ry,rw,rh) in rips:
        d=np.sqrt((np.abs(f-rf)/(rw/2))**4+(np.abs(y-ry)/(rh/2))**4)**.5; e=np.exp(-np.clip(d-1,0,9)*rh*.5/.8); F+=w_['rip']*e*(1+.5*nz((h,w),6,r+13,2))
    return np.clip(F,0,.97).astype(np.float32),wh,hc

def rip(E,X,Y,w,h,ds,seed):
    """worn-through slit: ragged outline, sagging white weft with see-through gaps, soft white fringe. returns hole polygon (cm)"""
    R=np.random.default_rng(seed); E.rng=np.random.default_rng(seed+1); n=140; t=np.linspace(-1,1,n); O=np.array([X,Y]); sk=R.uniform(-.25,.25)
    def nn(k,a): 
        v=np.interp(np.linspace(0,1,n),np.linspace(0,1,k),R.normal(0,1,k)); return a*np.convolve(np.pad(v,4,'edge'),np.ones(9)/9,'valid')
    env=np.clip(1-np.abs(t)**R.uniform(2.6,3.6),0,1)**.62; top=-h/2*env*(1+sk*t)+(nn(5,.075*h)+nn(12,.045*h)+nn(40,.05))*env**.5; bot=h/2*env*(1-sk*t*.8)+(nn(5,.075*h)+nn(12,.045*h)+nn(40,.05))*env**.5; bot=np.maximum(bot,top+.02); tilt=R.uniform(-.05,.05)*t*w/2; top+=tilt; bot+=tilt
    xs=t*w/2; poly=np.r_[np.c_[xs,top],np.c_[xs[::-1],bot[::-1]]]+O
    cream,shade=[hexc(c) for c in ds['weft']]; y0,y1=top.min()+.05,bot.max()-.05
    ys=[]; y=y0
    while y<y1:  # weft survives in bundles with open gaps between them
        k=int(R.integers(5,15)); st=R.uniform(.019,.030); ys+= [(y+i*st,len(ys)) for i in range(k)]; y+=k*st+R.choice([.02,.06,.13,.24],p=[.42,.30,.20,.08])
    knots=R.normal(0,1,24); sagk=lambda y:np.interp((y-y0)/(y1-y0),np.linspace(0,1,24),knots)
    for (yv0,gid) in ys:
        ins=np.where((top<yv0)&(bot>yv0))[0]
        if len(ins)<4: continue
        xa,xb=xs[ins[0]]-R.uniform(.05,.22),xs[ins[-1]]+R.uniform(.05,.22); L=xb-xa; ns=6; q=np.linspace(0,1,2*ns+1); g=np.random.default_rng(seed*97+gid).normal(0,1,3); bow=(.035*L+.10*h*(yv0-y0)/(y1-y0)+.05*sagk(yv0)+.09*g[0])*4*q*(1-q)
        yy=yv0+bow+(.05*g[1]*np.sin(q*6+g[2]*3)+.02*np.sin(q*15+R.random()*6)+R.normal(0,.012))*np.sin(np.pi*q); yy=np.minimum(yy,np.interp(xa+L*q,xs,bot)+.12); xx=xa+L*q
        a,b,mid=np.c_[xx[0:-2:2],yy[0:-2:2]],np.c_[xx[2::2],yy[2::2]],np.c_[xx[1::2],yy[1::2]]; ctrl=2*mid-(a+b)/2; c=lerp(shade,cream,np.clip(R.beta(2.4,1.1),0,1)); lay=R.random()
        E.add(a+O,b+O,c,r=R.uniform(.016,.025),z=-.60+.42*lay,mid=ctrl+O,kind=1,cj=.012,sheen=.12,order=1)
    for _ in range(int(w*1.5)):  # loose strands, some broken and hanging
        a=np.array([R.uniform(-.42,.3)*w,R.uniform(-.34,.36)*h]); br=R.random()<.45; b=a+([R.normal(0,.35),R.uniform(.4,1.3)] if br else [R.uniform(.8,3.),R.normal(.1,.35)]); E.add([a+O],[b+O],cream,r=.013,r1=.008 if br else .013,z=.05,bow=R.normal(0,.30),kind=1,sheen=.1,order=2)
    ind,mid_=[hexc(c) for c in ds['fringe']]; wht=lerp(cream,np.ones(3),.3)
    for edge,sg in((top,1),(bot,-1)):
        k=int(w/.022); u=R.uniform(-.985,.985,k); ex=u*w/2; ey=np.interp(u,t,edge); dens=np.interp(u,np.linspace(-1,1,9),R.uniform(.35,1.35,9)); L=np.where(R.random(k)<.30,R.uniform(.30,.85,k),R.uniform(.10,.36,k))*dens*min(1,h/2.6)
        d=np.c_[R.normal(0,.40,k)+.25*np.sin(ex*2.3+seed),sg*np.ones(k)]*L[:,None]; out=np.c_[0*u,-sg*R.uniform(.10,.45,k)]; p=np.c_[ex,ey]+O; q=R.random(k); c=np.where((q<.70)[:,None],wht,np.where((q<.90)[:,None],mid_,ind)); E.add(p+out,p+d,c,r=R.uniform(.008,.015,k),r1=.006,z=.10,z1=.40,arch=.25,bow=R.normal(0,.36,k),kind=2,sheen=.10,cj=.03,order=4+R.random())
        k=int(w/.022); u=R.uniform(-1,1,k); p=np.c_[u*w/2,np.interp(u,t,edge)+sg*R.normal(0,.10,k)]+O; a=R.uniform(0,6.28,k); d=np.c_[np.cos(a),np.sin(a)*.8]*R.uniform(.10,.40,(k,1)); E.add(p,p+d,lerp(wht,mid_,R.random((k,1))**3),r=.0068,z=.3,arch=.3,bow=R.normal(0,.60,k),kind=2,sheen=.08,cj=.02,order=6)
    return poly

def ds_down(a,s):
    h,w=a.shape[:2]; return cv2.resize(a,(w//s,h//s),interpolation=cv2.INTER_AREA)
def paint(T,X0,Y0,Wc,Hc,ppc,ss):
    """threads -> premultiplied rgb, alpha, z(alpha weighted) at ppc"""
    w,h=int(round(Wc*ppc*ss)),int(round(Hc*ppc*ss)); rgb=np.zeros((h,w,3),np.float32); z=np.zeros((h,w),np.float32); o=np.full((h,w),-1e6,np.float32); lib.threads(P(T),len(T),X0,Y0,w,h,ppc*ss,P(rgb),P(z),P(o)); a=(o>-1e5).astype(np.float32)
    return ds_down(rgb,ss),ds_down(a,ss),ds_down(z*a,ss)
def cloth(F,ds,X0,Y0,Wc,Hc,ppc,ss,per=0,seed=11):
    w,h=int(round(Wc*ppc*ss)),int(round(Hc*ppc*ss)); rgb=np.empty((h,w,3),np.float32); z=np.empty((h,w),np.float32); ramp=np.array([hexc(c) for c in ds['ramp']],np.float32); y=ds['yarn']; p=np.array([y['warp'],y['weft'],y['crown'],y['jit'],y['weftd'],y['speck'],seed,per],np.float32)
    lib.denim(X0,Y0,w,h,ppc*ss,P(F),F.shape[1],F.shape[0],MP,P(ramp),P(p),P(rgb),P(z)); return ds_down(rgb,ss),ds_down(z,ss)
def normal(hmm,ppc,k=1.):
    px=10/ppc; dx=cv2.Sobel(hmm,cv2.CV_32F,1,0,ksize=3,scale=1/8.)/px*k; dy=cv2.Sobel(hmm,cv2.CV_32F,0,1,ksize=3,scale=1/8.)/px*k; s=np.sqrt(dx*dx+dy*dy); c=1/np.sqrt(1+(s/1.6)**2); dx*=c;dy*=c
    m=1/np.sqrt(1+dx*dx+dy*dy); return np.stack([-dx*m*.5+.5,dy*m*.5+.5,m*.5+.5],-1)  # OpenGL: +Y up; image y is down so ny=+dh/dy
def u8(a): return (np.clip(a,0,1)*255+.5).astype(np.uint8)
def compose(F,ds,E,Rp,polys,X0,Y0,Wc,Hc,ppc,ss,seed,wh=None,strip=14.):
    """everything for one window at ppc. returns dict"""
    TE=E.arr(); TR=Rp.arr(); A=[[] for _ in range(8)]; y=0.
    while y<Hc-1e-6:
        hh=min(strip,Hc-y); d,dz=cloth(F,ds,X0,Y0+y,Wc,hh,ppc,ss,seed=seed); r,ra,rz=paint(TR,X0,Y0+y,Wc,hh,ppc,ss); e,ea,ez=paint(TE,X0,Y0+y,Wc,hh,ppc,ss)
        for l,v in zip(A,(d,dz,r,ra,rz,e,ea,ez)): l.append(v)
        y+=hh
    d,dz,r,ra,rz,e,ea,ez=[np.concatenate(l) for l in A]; del A; s=ppc/40.
    hole=np.zeros(d.shape[:2],np.uint8)
    for p in polys: cv2.fillPoly(hole,[np.round((p-[X0,Y0])*ppc*16).astype(np.int32)],255,cv2.LINE_AA,4)
    hf=blur(hole.astype(np.float32)/255,.8*s)
    # large scale relief of the cloth: seam roping, pucker round the embroidery
    big=np.zeros(d.shape[:2],np.float32); lw=max(1,int(ppc/10)); eas=ds_down(ea,lw) if lw>1 else ea; m=(eas>.35).astype(np.uint8); dist=cv2.distanceTransform(1-m,cv2.DIST_L2,5)/(ppc/lw)
    gx,gy=cv2.Sobel(blur(dist,2),cv2.CV_32F,1,0),cv2.Sobel(blur(dist,2),cv2.CV_32F,0,1); q=nz(dist.shape,(4*ppc/lw/10*1.1,4*ppc/lw/10*1.1),seed+40,2); q=blur(q,1.2)
    pk=.40*q*np.exp(-dist/.55)*(dist>0)+.10*nz(dist.shape,ppc/lw*2.2,seed+41,2); big=cv2.resize(pk.astype(np.float32),(d.shape[1],d.shape[0]),interpolation=cv2.INTER_CUBIC)
    f=(X0+(np.arange(d.shape[1])+.5)/ppc-42)[None]; yy=(Y0+(np.arange(d.shape[0])+.5)/ppc)[:,None]; rop=np.interp(yy[:,0],np.linspace(0,112,140),np.random.default_rng(seed+8).normal(0,1,140))[:,None]
    big+=(.16*rop*np.exp(-(np.abs(f)-.8)**2/.5)).astype(np.float32); big-=.30*np.exp(-(np.abs(f)/.10)**2).astype(np.float32)
    ld=1+np.clip((-.42*cv2.Sobel(blur(big,2*s),cv2.CV_32F,1,0,scale=1/8.)-.58*cv2.Sobel(blur(big,2*s),cv2.CV_32F,0,1,scale=1/8.))*(-1)*ppc/10*.9,-.20,.20); d=np.clip(d*ld[...,None],0,1); denim=d.copy()
    hd=dz+big
    # rips: denim backing in shadow, then threads
    back=np.array(hexc(ds['backing']),np.float32)*(.75+.5*(dz/.25))[...,None]; ins=blur(1-hf,5*s)+.55*np.clip(np.roll(blur(1-hf,4*s),int(7*s),0),0,1); back=back*(1-.55*np.clip(ins*1.8,0,1))[...,None]; c=d*(1-hf[...,None])+back*hf[...,None]; h_=hd*(1-hf)-.8*hf
    ry=np.divide(rz,ra,out=np.zeros_like(rz),where=ra>.01); rs=np.clip(1-.9*np.clip(blur(np.where(ra>.5,ry,h_),2*s)-np.where(ra>.5,ry,h_)-.08,0,.5),.45,1); sh=blur(ra*np.clip(ry+.2,0,1),2.2*s); c=c*(1-.38*np.clip(np.roll(sh,(int(2*s),int(1*s)),(0,1)),0,1)*(1-ra))[...,None]
    c=c*(1-ra[...,None])+r*rs[...,None]; h_=h_*(1-ra)+rz
    # embroidery: contact shadow, occlusion between petals
    ey=np.divide(ez,ea,out=np.zeros_like(ez),where=ea>.01); hE=h_*(1-ea)+ez
    sd=.60*blur(ea,1.6*s)+.35*blur(np.roll(ea,(int(4*s),int(3*s)),(0,1)),4.5*s)+.22*blur(ea,13*s); c=c*(1-.62*np.clip(sd,0,1)*(1-ea))[...,None]
    occ=1-.62*np.clip(blur(hE,2.6*s)-hE-.02,0,.7)-.42*np.clip(blur(hE,9*s)-hE-.05,0,.8); occ=np.where(ea>.02,occ+.05*np.clip(hE-blur(hE,9*s),0,.8),1); e2=np.clip(e*occ[...,None],0,1); c=c*(1-ea[...,None])+e2
    rough=np.clip(.90+.05*np.clip(dz*3,0,1),0,1)*(1-ra)+.96*ra; sat=.44+.10*np.clip(1-(ey-blur(hE,3*s))*2,0,1); rough=rough*(1-ea)+np.clip(sat,.36,.62)*ea; H_=h_*(1-ea)+(ez*.62+.15*ea)
    return dict(color=np.clip(c,0,1),height=hE,Hn=H_,rough=rough,denim=denim,erg=e2,ea=ea,ez=ez,hole=hole,ra=ra)
def save_panels(D,leg,out,ppc=40):
    k=D['color'].shape[1]//2; sides={'R':(('back',slice(0,k)),('front',slice(k,None))),'L':(('front',slice(0,k)),('back',slice(k,None)))}[leg]; N=normal(D['Hn'],ppc); EN=normal(D['ez']*.62,ppc); W=lambda p,a:cv2.imwrite(p,a[...,::-1] if a.ndim==3 and a.shape[2]==3 else a,[cv2.IMWRITE_PNG_COMPRESSION,3])
    for n,s in sides:
        o=f'{out}/{n}-{leg}'; os.makedirs(o,exist_ok=True); W(o+'/panel-color.png',u8(D['color'][:,s])); W(o+'/panel-normal.png',u8(N[:,s])); W(o+'/panel-rough.png',u8(D['rough'][:,s])); W(o+'/panel-height.png',(np.clip((D['Hn'][:,s]+1)/4,0,1)*65535).astype(np.uint16))
        a=D['ea'][:,s]; rgb=np.divide(D['erg'][:,s],a[...,None],out=np.zeros_like(D['erg'][:,s]),where=a[...,None]>.004); cv2.imwrite(o+'/embro-color.png',np.dstack([u8(rgb)[...,::-1],u8(a)]),[cv2.IMWRITE_PNG_COMPRESSION,3]); W(o+'/embro-height.png',(np.clip(D['ez'][:,s]/4,0,1)*65535).astype(np.uint16)); W(o+'/embro-normal.png',u8(EN[:,s])); W(o+'/denim-color.png',u8(D['denim'][:,s])); W(o+'/rips-mask.png',D['hole'][:,s])
