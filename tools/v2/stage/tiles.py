"""Seamless fabric tiles for public/fabrics.js: python3 tiles.py [name ...]. Each one is a grey 2048x1024 webp: left = height, right = tone (0.5 = the cloth's own colour).
Everything is drawn yarn by yarn on a torus, so the edges always meet. TILE in public/fabrics.js holds each tile's real size in metres."""
import numpy as np, cv2, sys, os
N=1024; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../../public/models/v2/fabric'); R=np.random.default_rng(7)
Y,X=np.mgrid[0:N,0:N].astype(np.float32); X=(X+.5)/N; Y=(Y+.5)/N
def blur(a,sx,sy=None):  # wrap-around gaussian by FFT
    sy=sx if sy is None else sy; fx=np.fft.rfftfreq(a.shape[1]); fy=np.fft.fftfreq(a.shape[0])[:,None]
    return np.fft.irfft2(np.fft.rfft2(a)*np.exp(-2*np.pi**2*((sx*fx)**2+(sy*fy)**2)),a.shape).astype(np.float32)
def noise(sx,sy=None): a=blur(R.standard_normal((N,N)).astype(np.float32),sx,sy); return a/a.std()
def fbm(s,o=5): return sum(noise(s/2**i)*.55**i for i in range(o))/1.7
def ring(n,s=1): a=blur(R.standard_normal((1,n)).astype(np.float32),s,0.01)[0]; return a/a.std()
def at(a,x): n=len(a); x=(x*n)%n; i=x.astype(int); f=x-i; return a[i%n]*(1-f)+a[(i+1)%n]*f
def rot(img,ang,s): return img
def fibres(n,L,w,curl=.5,ang=None,amb=.25):
    """many fine hairs, drawn with wrap-around"""
    P=3; S=np.zeros((N,N),np.float32); 
    for _ in range(n):
        a=R.uniform(0,2*np.pi) if ang is None else ang+R.normal(0,amb); p=R.uniform(0,N,2); k=12; st=L*R.uniform(.5,1.4)/k; pts=[p]; c=R.normal(0,curl)
        for i in range(k): a+=c/k*2+R.normal(0,curl*.25); p=p+st*np.array([np.cos(a),np.sin(a)]); pts.append(p)
        q=np.array(pts); v=float(R.uniform(.35,1)); lo=np.floor(q.min(0)/N).astype(int); hi=np.floor(q.max(0)/N).astype(int)
        for ox in range(lo[0],hi[0]+1):
            for oy in range(lo[1],hi[1]+1):
                T=np.round((q-[ox*N,oy*N])*16).astype(np.int32); cv2.polylines(S,[T],False,v,w,cv2.LINE_AA,4)
    return S
def knit(wales,courses,yarn=.235,rib=None,hair=.5,irregular=1):
    """face side of a weft knit: every stitch is a V of two legs that dive under the stitch above"""
    H=np.full((N,N),-1.,np.float32); T=np.zeros((N,N),np.float32); wj=ring(wales,.6)*.035*irregular; cj=ring(courses,.6)*.05*irregular; wt=ring(wales,.8); ct=ring(courses,.8); sj=R.standard_normal((courses,wales,4)).astype(np.float32)
    warpx=noise(60)*.05*irregular; U=X*wales+warpx; V=Y*courses+noise(60)*.05*irregular
    ci=np.floor(U).astype(int); ri=np.floor(V).astype(int); asp=(1/courses)/(1/wales)
    for dr in(-1,0,1,2):
        r=ri+dr
        for dc in(-1,0,1):
            c=ci+dc; J=sj[r%courses,c%wales]
            u=U-c-.5+wj[c%wales]+J[...,0]*.018*irregular; v=(V-r-.5+cj[r%courses])*asp
            for s in(-1,1):  # leg from (s*.30, top) to (s*.10, bottom), length ~1.75 courses
                t=np.clip((v/asp+.78)/1.56,0,1); cx=s*(.315-.235*t**1.25+.03*np.sin(np.pi*t)); cy=(t*1.56-.78)*asp
                w=yarn*(1+.10*J[...,1]*irregular+.06*wt[c%wales]); slope=.235*1.25/(1.56*asp); d=np.hypot((u-cx)/np.sqrt(1+slope*slope),(v-cy))/w
                z=np.sqrt(np.clip(1-d*d,0,1))*.62+.40*np.sin(np.pi*np.clip(t*1.02,0,1))-.62*(1-t)*.55
                ply=np.sin((v/asp*5.2+s*(u-cx)/w*1.7)*2*np.pi/1.6)*.045  # twist of the yarn
                z=np.where(d<1,z+ply,-1); m=z>H; H=np.where(m,z,H); T=np.where(m,J[...,2]*.6+ct[r%courses]*.15+wt[c%wales]*.12,T)
    H=np.maximum(H,-.35)
    if rib is not None:
        a,b=rib; p=(X*wales)%(a+b); x=np.where(p<a,(p/a),0); up=np.where(p<a,np.sin(np.pi*x)**.55,0); purl=np.where(p>=a,.5+.5*np.sin((Y*courses*2)*np.pi),0)*.2; H=np.where(p<a,H*.55+up*1.35,purl*.5-.55); H=blur(H,1.2)
    f=fibres(int(2600*hair),70,1); H=H+f*.10; return H,T
def weave(warp,weft,pat,wwarp=.92,wweft=.9,slub=1.,twist=.05,bow=.55,slubw=0.):
    """pat(i,j)=1 where the warp (vertical) yarn is on top. Two sheets of yarns, each going over and under."""
    a=X*warp+noise(90)*.05; b=Y*weft+noise(90)*.05; i=np.floor(a).astype(int); j=np.floor(b).astype(int); fx=a-i-.5; fy=b-j-.5
    I=lambda i,j:pat(i%warp,j%weft)*2.-1
    s=lambda f:.5+.5*np.sin(np.pi*np.clip(f,-.5,.5))
    def mix4(axis):  # smooth over/under along the yarn
        if axis==0: f=fy; n0=np.where(f>0,j,j-1); g=np.where(f>0,f,f+1); return I(i,n0)*(1-s2(g))+I(i,n0+1)*s2(g)
        f=fx; n0=np.where(f>0,i,i-1); g=np.where(f>0,f,f+1); return I(n0,j)*(1-s2(g))+I(n0+1,j)*s2(g)
    s2=lambda g:g*g*(3-2*g)
    za=mix4(0)*bow; zb=-mix4(1)*bow
    ta=R.standard_normal(warp).astype(np.float32); tb=R.standard_normal(weft).astype(np.float32)
    # thick and thin places along each yarn
    La=blur(R.standard_normal((N,warp)).astype(np.float32),.01,34); La/=La.std(); Lb=blur(R.standard_normal((weft,N)).astype(np.float32),34,.01); Lb/=Lb.std()
    ya=np.arange(N)[:,None].repeat(N,1); xa=np.arange(N)[None].repeat(N,0); la=La[ya,i%warp]; lb=Lb[j%weft,xa]
    big=np.maximum(la-1.1,0)*slubw; bigb=np.maximum(lb-1.1,0)*slubw
    wa=wwarp/2*(1+.06*slub*la+.05*ta[i%warp]+big*.35); wb=wweft/2*(1+.06*slub*lb+.05*tb[j%weft]+bigb*.35)
    pa=np.clip(1-(fx/wa)**2,0,1); pb=np.clip(1-(fy/wb)**2,0,1)
    ha=np.where(np.abs(fx)<wa,np.sqrt(pa)*.62+za+np.sin((fy*1.0+j+fx*.9)*2*np.pi*2.2)*twist+big*.2,-2); hb=np.where(np.abs(fy)<wb,np.sqrt(pb)*.62+zb+np.sin((fx+i+fy*.9)*2*np.pi*2.2)*twist+bigb*.2,-2)
    top=ha>hb; H=np.maximum(np.where(top,ha,hb),-1.0); T=np.where(top,ta[i%warp]*.6+la*.5+big,tb[j%weft]*.6+lb*.5+bigb); return H,T,top.astype(np.float32)
def nz(H,lo=.5,hi=99.5): a,b=np.percentile(H,[lo,hi]); return np.clip((H-a)/(b-a),0,1)
def cavity(H,s=5,k=.5): d=H-blur(H,s); d/=d.std(); return np.clip(d,-2.2,1.6)*k
def save(name,H,T,q=86):
    """T: tone with mean 0, about +-1; stored round 0.5"""
    T=T-T.mean(); im=np.hstack([nz(H),np.clip(.5+T,0,1)]); im=(im*255+.5).astype(np.uint8); os.makedirs(OUT,exist_ok=True); f=f'{OUT}/{name}.webp'; cv2.imwrite(f,im,[cv2.IMWRITE_WEBP_QUALITY,q]); print(name,os.path.getsize(f)//1024,'KB','tone sd %.3f'%T.std())
def jersey(): H,T=knit(32,44); save('jersey',H,T*.045+cavity(H,6,.07)+noise(1.1,1.1)*.012)
def rib(): H,T=knit(32,40,rib=(2,2)); save('rib',H,T*.03+cavity(H,10,.11))
def twill(): H,T,w=weave(48,36,lambda i,j:((i-j)%3!=0)*1,slub=1.0,bow=.42); save('twill',H,T*.05+cavity(H,5,.075)+noise(1.1)*.01)
def denim():
    H,T,w=weave(40,28,lambda i,j:((i-j)%4!=0)*1,wwarp=.98,wweft=.86,slub=1.5,slubw=1.,bow=.40,twist=.06); f=fibres(900,46,1); 
    ring_=noise(2.2,7)*.6+noise(1.0,2.0)*.5   # rope-dyed yarn: the dye sits unevenly on the outside, white core peeks through
    t=(1-w)*.62+w*(.10+.055*T+.045*ring_)+f*.10; save('denim',H+f*.08,np.clip(t,0,1)-.5,90); print('  mean',np.clip(t,0,1).mean())
def canvas(): H,T,w=weave(30,24,lambda i,j:(i+j)%2,slub=1.6,slubw=.6,bow=.38,twist=.07); save('canvas',H,T*.055+cavity(H,7,.08)+noise(1.2)*.012)
def linen(): H,T,w=weave(40,36,lambda i,j:(i+j)%2,wwarp=.86,wweft=.86,slub=2.4,slubw=1.3,bow=.36,twist=.06); save('linen',H,T*.075+cavity(H,6,.08))
def nylon(): H,T,w=weave(64,56,lambda i,j:(i+j)%2,wwarp=1.0,wweft=1.0,slub=.4,bow=.22,twist=.0); save('nylon',H,T*.02+cavity(H,4,.03))
def fleece():
    H,T=knit(26,34,yarn=.25); H=blur(nz(H),2.2); f=fibres(9000,60,1,.9); f2=blur(fibres(1800,90,2,.8),1); h=H*.55+nz(f)*.35+nz(f2)*.35+noise(14)*.05; save('fleece',h,T*.03+cavity(h,7,.055)+(nz(f)-.3)*.08+noise(40)*.02)
def felt(): f=fibres(14000,80,1,1.0); g=blur(fibres(5000,110,2,.8),.8); h=nz(f)*.5+nz(g)*.5+noise(9)*.08; save('felt',h,cavity(h,8,.06)+noise(18)*.025)
def cord():
    n=8; p=(X*n+noise(120)*.012)%1; ridge=np.maximum(np.sin(np.pi*np.clip((p-.08)/.84,0,1)),0)**.6; pile=noise(1.6,5)*.5+noise(1.0,1.6)*.5; tuft=np.sin(2*np.pi*(Y*44+np.floor(X*n)*.37+noise(30)*.1))*.5; H=ridge*1.0+pile*.075*(ridge>.02)+tuft*.05*ridge; save('cord',H,(ridge-ridge.mean())*.26+pile*.05+noise(50)*.02)
def bigknit(): H,T=knit(10,13,yarn=.25,hair=1.6,irregular=1.2); save('knit',H,T*.04+cavity(H,16,.09))
def leather():
    pts=R.uniform(0,1,(2600,2)); from scipy.spatial import cKDTree; t=cKDTree(pts,boxsize=1); q=np.c_[((X+noise(24)*.004)%1).ravel(),((Y+noise(24)*.004)%1).ravel()]; d,_=t.query(q,k=2,workers=2); e=(d[:,1]-d[:,0]).reshape(N,N).astype(np.float32); c=np.clip(e/.010,0,1)**.6; H=blur(c,1.4)*.8+noise(18)*.10+noise(1.4)*.02; save('leather',H,cavity(H,8,.04)+noise(60)*.03)
def macro():
    """1 = 0.6 m: slight unevenness every real cloth has (soft waves, uneven dye, thicker threads)"""
    H=fbm(70,5)*.35+noise(9,30)*.06+noise(30,9)*.06+noise(4)*.08+noise(1.6)*.03; T=fbm(55,5)*.018+noise(.8,70)*.016+noise(70,.8)*.010+noise(2.2)*.036+noise(1.1)*.026; save('macro',H,T,90)
A=dict(jersey=jersey,rib=rib,twill=twill,denim=denim,canvas=canvas,linen=linen,nylon=nylon,fleece=fleece,felt=felt,cord=cord,knit=bigknit,leather=leather,macro=macro)
for k in(sys.argv[1:] or A): A[k]()
