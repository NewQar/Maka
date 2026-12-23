"""python3 maps.py <style> [art design]   sewing maps on the UV1 atlas (stitches, seams, puckers, wear) and, for jeans, the art panels.
tinted styles -> <style>-detail.webp, <style>-nrm.webp ; jeans -> <name>-color/nrm/rough.webp. One set serves both figures (same UV1)."""
import sys,os,json,math,numpy as np,cv2,cairocffi as cairo
from geom import *; import pattern as pat
ART='/home/claude/work/art/'
class Cv:
    def __init__(s,W): s.W=W; s.H=int(round(W*AH/AW)); s.k=W/AW
    def mask(s,items):
        """items: (path Nx2 metres, width m, dash (on,off) m or None, alpha, cap)"""
        su=cairo.ImageSurface(cairo.FORMAT_A8,s.W,s.H); c=cairo.Context(su); c.scale(s.k,s.k); c.set_line_join(cairo.LINE_JOIN_ROUND)
        for P,w,dash,al,cap in items:
            c.set_line_cap({'r':cairo.LINE_CAP_ROUND,'b':cairo.LINE_CAP_BUTT}[cap]); c.set_dash(dash or []); c.set_line_width(w); c.set_source_rgba(1,1,1,al); c.move_to(*P[0]); [c.line_to(*q) for q in P[1:]]; c.stroke()
        a=np.frombuffer(su.get_data(),np.uint8).reshape(s.H,-1)[:,:s.W].astype(np.float32)/255; return a
    def poly(s,polys,al=1.):
        su=cairo.ImageSurface(cairo.FORMAT_A8,s.W,s.H); c=cairo.Context(su); c.scale(s.k,s.k); c.set_source_rgba(1,1,1,al)
        for P in polys: c.move_to(*P[0]); [c.line_to(*q) for q in P[1:]]; c.close_path(); c.fill()
        return np.frombuffer(su.get_data(),np.uint8).reshape(s.H,-1)[:,:s.W].astype(np.float32)/255
    def blur(s,a,mm): r=mm*.001*s.k; return cv2.GaussianBlur(a,(0,0),max(r,.3))
def offs(P,d): t=nz(np.gradient(P,axis=0)); return P+np.c_[-t[:,1],t[:,0]]*d
def even(P,step=.002): L=np.linalg.norm(np.diff(P,axis=0),axis=1).sum(); return resample(np.asarray(P),max(int(L/step),2))
def noise(h,w,cell,rng): 
    a=rng.normal(size=(max(int(h/cell[1]),2)+3,max(int(w/cell[0]),2)+3)).astype(np.float32); return cv2.resize(a,(w,h),interpolation=cv2.INTER_CUBIC)
def sewing(style):
    """every seam and stitch line, in atlas metres"""
    X,put,off,top=layout(style); D=details(style,X); jeans=JEANS(style); f,b=X['f'],X['b']; S=[];seam=[];edge=[];tack=[];ridge=[]   # stitch paths, seam (dark) lines, worn edges, bartacks, ridges
    def L(k,P): return even(put(*k,np.asarray(P)))
    def inn(P,d,into): t=nz(np.gradient(P,axis=0)); return P+np.c_[-t[:,1],t[:,0]]*into*d
    dbl=(.0022,.0082) if jeans else (.0018,.0068); one=(.0018,)
    for s in(1,-1):
        F_,B=(s,'f'),(s,'b')
        for d in dbl: S.append(L(F_,inn(D['pocket'],d,-1)))
        seam.append(L(F_,D['pocket'])); edge.append(L(F_,inn(D['pocket'],.0008,-1)))
        # inseam (felled in jeans, pressed open + edge stitch in trousers), side seam
        ins=f[3:RC-1,0]; ibk=b[3:RC-1,0]; sd=f[:,-1]; sb=b[:,-1]
        for d in(dbl if jeans else one): S.append(L(F_,inn(ins,d,-1)))
        seam+= [L(F_,ins),L(B,ibk),L(F_,sd[2:]),L(B,sb[2:])]; ridge+=[(L(F_,inn(ins,.005,-1)),.0085)]
        ridge+=[(L(F_,inn(sd[2:],.0040,1)),.0055),(L(B,inn(sb[2:],.0040,1)),.0055)]; edge+=[L(F_,inn(sd,.0012,1)),L(B,inn(sb,.0012,1)),L(F_,inn(f[:RC,0],.0012,-1))]
        i=np.argmin(abs(sd[:,1]-(D['pocket'][-1,1]-.012))); S.append(L(B,inn(sb[i:],.002,1)))
        if not jeans: S.append(L(B,inn(sb[i:],.007,1)))
        # hem
        hh=(.013 if jeans else .024 if style!='shorts' else .030)
        for k,G in((F_,f),(B,b)):
            up=np.array([0,1.]); e=G[0]; S.append(L(k,e+up*hh)); edge.append(L(k,e+up*.0007)); ridge.append((L(k,e+up*hh*.55),hh*.7)); seam.append(L(k,e+up*(hh+.0012)))
        # centre back, yoke, pockets
        cb=b[RC+2:,0]
        seam.append(L(B,cb)); 
        if jeans:
            yc,ys=D['yoke']; y=np.linspace(yc,ys,40)
            for d in(.0020,.0080): S.append(L(B,inn(y,d,-1)))
            seam.append(L(B,y)); ridge.append((L(B,inn(y,.005,-1)),.008)); edge.append(L(B,inn(y,.0009,-1)))
        else:
            a,c=D['welt']; w=np.linspace(a,c,20); n=nz(np.array([[-(c-a)[1],(c-a)[0]]]))[0]; box=np.array([a+n*.0015,c+n*.0015,c-n*.0125,a-n*.0125,a+n*.0015]); S.append(L(B,box)); seam+=[L(B,w)]; tack+=[(L(B,np.array([a+n*.003,a-n*.014])),.0022),(L(B,np.array([c+n*.003,c-n*.014])),.0022)]
            # dart-like yoke shaping seam
            m=b[R,20]; seam.append(L(B,np.array([m,m+[.002,-.055]])))
        tack+=[(L(F_,inn(D['pocket'],.005,-1)[-1:]+[[-.004,.000],[.004,.002]]),.0024)] if not jeans else []
    for d in dbl: S.append(L((1,'b'),inn(b[RC+2:,0],d,-1)))
    ridge.append((L((1,'b'),inn(b[RC+2:,0],.005,-1)),.008))
    # fly
    k=(1,'f'); cf=f[RC:,0]; vt=f[R,0,1]; fv=D['flyv']; w=.036 if jeans else .034; xe=lambda v:np.interp(v,cf[:,1],cf[:,0]); q=np.linspace(vt,fv+.030,30); J=np.vstack([np.c_[xe(q)+w,q],bez((xe(fv+.03)+w,fv+.030),(xe(fv+.02)+w,fv+.008),(xe(fv)+.018,fv-.004),(xe(fv)+.0015,fv-.004),24)[1:]])
    S+= [L(k,J),L(k,inn(J,.0062,-1)[:-1] if inn(J,.0062,-1)[0,0]<J[0,0] else inn(J,.0062,1)[:-1])]; ridge.append((L(k,J),.010))
    lo=f[RC+1:RC+10,0]; seam+=[L(k,f[RC+1:,0]),L((-1,'f'),f[RC+1:,0])]; edge.append(L(k,cf[8:]+[.0010,0]))
    for d in dbl: S.append(L(k,inn(lo,d,-1)))
    tack+=[(L(k,np.array([[xe(fv)+.0005,fv-.004],[xe(fv)+.0095,fv-.0035]])),.0030),(L(k,np.array([[xe(fv+.032)+w-.0062,fv+.032],[xe(fv+.032)+w-.0060,fv+.042]])),.0026)]
    # band, loops, pockets
    bx,by=ISL['bandout']; Lr=float(np.load(WD+'ringlen.npy')); y0=by+.0505; y1=by+.0060; x=np.linspace(bx+.0165,bx+Lr+.05,900)
    S+= [np.c_[x,x*0+y0-.0100],np.c_[x,x*0+y1+.0032]]; 
    if True: S.append(np.array([[bx+.0185,y0-.0100],[bx+.0185,y1+.0032]]))
    edge+=[np.c_[x,x*0+y1-.0006],np.c_[x,x*0+y0-.0062]]; 
    ibx,iby=ISL['bandin']; S.append(np.c_[x,x*0+iby+.006]); 
    hole=(bx+.0115+.0205-.012,(y0+y1)/2)
    lx,ly=ISL['loop']; lx+=.012
    for d in(-1,1): S.append(np.array([[lx+d*.0036,ly+.058],[lx+d*.0036,ly+.004]])); edge.append(np.array([[lx+d*.0056,ly+.058],[lx+d*.0056,ly+.004]]))
    for yy in(.0560,.0085): tack.append((np.array([[lx-.0045,ly+yy],[lx+.0045,ly+yy]]),.0030))
    if jeans:
        ca,cb_=D['coin']; k=(-1,'f'); cl=np.linspace(ca,cb_,20)
        for d in(.0018,.0065): S.append(L(k,inn(cl,d,-1)))
        # stop the coin pocket sides at the scoop
        from numpy import interp
        P=D['pocket']; 
        for u in(ca[0]+.0015,ca[0]+.0062):
            vs_=P[np.argmin(abs(P[:,0]-u)),1]; S.append(L(k,np.array([[u,ca[1]],[u,vs_+.001]])))
        tw,bw,hh,pt=D['pkshape']
        for nm,m in(('pkR',1),('pkL',-1)):
            q=np.array(ISL[nm])+[.084,.004]; out=np.array([(-tw/2,0),(-bw/2,hh),(0,hh+pt),(bw/2,hh),(tw/2,0)])
            def insd(d): 
                a=np.array([(-tw/2+d,.0005),(-bw/2+d,hh-d*.75),(0,hh+pt-d*1.05),(bw/2-d,hh-d*.75),(tw/2-d,.0005)]); return np.vstack([np.linspace(a[i],a[i+1],60)[:-1] for i in range(4)]+[a[-1:]])
            S+=[q+insd(.0024),q+insd(.0084)]; e=lambda y:np.linspace(q+[-tw/2+.002,y],q+[tw/2-.002,y],60); S+=[e(.0030),e(.0135)]; ridge.append((e(.0085),.010)); edge+=[q+insd(.0007),e(.0008)]; tack+=[(q+np.array([[-tw/2+.0035,.002],[-tw/2+.0035,.012]]),.0032),(q+np.array([[tw/2-.0035,.002],[tw/2-.0035,.012]]),.0032)]
            # decorative stitch: two low hills, an M
            c1=np.vstack([bez((-.066,.074),(-.050,.052),(-.028,.050),(0,.088)),bez((0,.088),(.028,.050),(.050,.052),(.066,.074))[1:]]); 
            for d in(0,.006): S.append(q+c1+[0,d])
    if style=='cargo':
        cw,ch=CARGO; q=np.array(ISL['pkR'])+[.086,.002]; bx_=lambda d:np.array([(-cw/2+d,0),(-cw/2+d,ch-d),(cw/2-d,ch-d),(cw/2-d,0)]); S+=[even(q+bx_(d)) for d in(.0022,.0076)]; edge.append(even(q+bx_(.0008))); S+=[even(q+np.array([(x_,.002),(x_,ch-.001)])) for x_ in(-.0125,.0125)]; seam+=[even(q+np.array([(x_,.0),(x_,ch)])) for x_ in(-.0108,.0108)]
        q=np.array(ISL['pkL'])+[.086,.020]; fx=lambda d:np.array([(-cw/2-.004+d,-.012),(-cw/2-.004+d,.050-d),(cw/2+.004-d,.050-d),(cw/2+.004-d,-.012)]); S+=[even(q+fx(d)) for d in(.0022,.0076)]; S+=[even(q+np.array([(-cw/2,-.0115+d),(cw/2,-.0115+d)])) for d in(0,.0055)]; edge.append(even(q+fx(.0008)))
    return X,put,D,S,seam,edge,tack,ridge,hole
def slopes(H,k): g=np.stack([cv2.Sobel(H,cv2.CV_32F,1,0,ksize=3)/8,cv2.Sobel(H,cv2.CV_32F,0,1,ksize=3)/8],-1)*k/1000.; return g   # mm per mm
def pack_nrm(g): n=np.dstack([-g[...,0],g[...,1],np.ones(g.shape[:2],np.float32)]); n/=np.linalg.norm(n,axis=2,keepdims=True); return ((n*.5+.5)*255+.5).astype(np.uint8)[:,:,::-1]
def layers(style,W):
    C=Cv(W); rng=np.random.default_rng(11); X,put,D,S,seam,edge,tack,ridge,hole=sewing(style); jeans=JEANS(style); on,of_,tw=(.0030,.0011,.00085) if jeans else (.0024,.0009,.00055)
    st=C.mask([(P,tw,(on,of_),1,'b') for P in S]); body=C.mask([(P,tw*1.6,None,1,'b') for P in S]); 
    # bartacks: dense satin bars
    tk=[]
    for P,w in tack:
        P=even(P,.0006); t=nz(np.gradient(P,axis=0)); n=np.c_[-t[:,1],t[:,0]]; Z=np.stack([P-n*w/2,P+n*w/2],1).reshape(-1,2); tk.append((Z,.00055,None,1,'r'))
    tm=C.mask(tk) if tk else st*0
    # puckers: short ribs across each stitched seam
    rp=[];rn=[]
    for P,w in ridge:
        P=even(P,.001); t=nz(np.gradient(P,axis=0)); n=np.c_[-t[:,1],t[:,0]]; i=0
        while i<len(P):
            a=rng.uniform(.35,1); l=w*rng.uniform(.8,1.25); sl=rng.normal(.35,.2); q=P[i]+np.outer([-l/2,l/2],n[i]+t[i]*sl); (rp if len(rp)<=len(rn) else rn).append((q,rng.uniform(.0018,.0034),None,a,'r')); i+=int(rng.uniform(3.0,6.5))
    up=C.blur(C.mask(rp),1.0); dn=C.blur(C.mask(rn),1.0); rd=C.blur(C.mask([(P,w,None,1,'b') for P,w in ridge]),.9)
    sm=C.mask([(P,.0011,None,1,'b') for P in seam]); ed=C.mask([(P,.0016,None,1,'b') for P in edge]); h,w=st.shape; brk=np.clip(.55+.55*noise(h,w,(C.k*.006,C.k*.006),rng),0,1.3)
    hx,hy=hole; bh=C.mask([(np.array([[hx-.0105,hy],[hx+.0105,hy]]),.0042,None,1,'r')]); bs=C.mask([(np.array([[hx-.0105,hy],[hx+.0105,hy]]),.0012,None,1,'r')])
    stb=C.blur(st,.18); H=(.34 if jeans else .20)*stb+.45*C.blur(tm,.2)-(.22 if jeans else .16)*C.blur(body,.9)*1.2+rd*(.30 if jeans else .12)+(up-dn)*(.30 if jeans else .045)-.55*C.blur(sm,.55)+.35*C.blur(bh,.4)-.5*bs
    return C,dict(st=st,tm=tm,body=body,up=up,dn=dn,rd=rd,sm=sm,ed=ed*brk,H=H.astype(np.float32),bh=bh,bs=bs,rng=rng,put=put,X=X,D=D)
def tinted(style,W=2048):
    SS=2; C,l=layers(style,W*SS); d=np.ones_like(l['H']); d*=1-.42*C.blur(l['sm'],.7); d*=1-.20*C.blur(l['sm'],3.5); d*=1-.26*C.blur(l['body'],.55)*(1-l['st']); d*=1-.10*C.blur(l['body'],2.2); d*=1+.03*(l['up']-l['dn'])-.015; d=np.clip(d,0,1); d=d*(1-.0*l['st']); d*=1-.22*C.blur(l['bh'],.3)*(1-l['bs'])-.6*l['bs']; d*=1-.12*l['tm']
    small=lambda a:cv2.resize(a,(W,int(round(W*AH/AW))),interpolation=cv2.INTER_AREA); g=slopes(l['H'],C.k)*1.25; g=np.dstack([small(g[...,0]),small(g[...,1])]); n=pack_nrm(g); dt=(np.clip(small(d.astype(np.float32)),0,1)*255+.5).astype(np.uint8)
    cv2.imwrite(OUT+f'{style}-detail.webp',cv2.cvtColor(dt,cv2.COLOR_GRAY2BGR),[cv2.IMWRITE_WEBP_QUALITY,86]); cv2.imwrite(OUT+f'{style}-nrm.webp',n,[cv2.IMWRITE_WEBP_QUALITY,88]); print([os.path.getsize(OUT+f'{style}-{x}.webp')//1024 for x in('detail','nrm')],'KB')
def lin(a): return ((np.asarray(a,np.float32)/np.float32(255))**np.float32(2.2)).astype(np.float32)
def jeansmaps(name,design,plain,W=4096,WN=3072,thread=(196,146,86),relief=1.7):
    C,l=layers('jeans',W); X,put=l['X'],l['put']; h,w=l['H'].shape; rng=l['rng']; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); ax,ay=(xx+.5)/C.k,(yy+.5)/C.k; img=np.zeros((h,w,3),np.float32); G=np.zeros((h,w,2),np.float32); rough=np.full((h,w),.88,np.float32)
    A=ART+design+'/'; _,_,off,top=layout('jeans'); vh=X['f'][0,0,1]; vw=X['f'][R,-1,1]; k=(vw-vh)/1.04; bounds=[]
    # ---- base: swatch everywhere (band, loops, pockets), then leg panels
    sw=cv2.imread(A+'swatch-color.png')[:,:,:3]; sn=cv2.imread(A+'swatch-normal.png')[:,:,:3]; mpx=np.stack([ax*4000,ay*4000],-1).astype(np.float32)%800; sf=C.k/4000.; pre=lambda im:cv2.GaussianBlur(im,(0,0),.42/sf/1.6) if sf<.9 else im
    img[:]=cv2.remap(pre(sw),mpx,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); t=cv2.remap(pre(sn),mpx,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP).astype(np.float32)[:,:,::-1]/127.5-1; G[...,0]=-t[...,0]/np.maximum(t[...,2],.3); G[...,1]=t[...,1]/np.maximum(t[...,2],.3)
    emb=np.zeros((h,w),np.float32); lum=np.zeros((h,w),np.float32); ks=[(-1,'f'),(1,'f'),(-1,'b'),(1,'b')]; ex=[]
    for q in ks: U=put(*q,X[q[1]]); ex.append((U[...,0].min(),U[...,0].max()))
    cuts=[0]+[int((ex[i][1]+ex[i+1][0])/2*C.k) for i in range(3)]+[w]; ybot=int((STRIP-.006)*C.k)
    for q,c0,c1 in zip(ks,cuts[:-1],cuts[1:]):
        s,wh=q; o,fl=off[q]; nm=('front-' if wh=='f' else 'back-')+('L' if s>0 else 'R'); x=ax[:ybot,c0:c1]; y=ay[:ybot,c0:c1]; u=fl*(x-o); v=top-y; ed=X[wh][:,-1]; uo=np.interp(v[:,0],ed[:,1],ed[:,0])[:,None].astype(np.float32); ur=.262; ss=(ur-u+(uo-ur)*np.exp(-np.clip(uo-u,0,1)/.07))/k*100; cy=106-(v-vh)/k*100; ss=np.clip(abs(ss),0,41.9); cx=ss if nm in('front-R','back-L') else 42-ss
        m1,m2=(cx*40-.5).astype(np.float32),(cy*40-.5).astype(np.float32); im=cv2.imread(A+nm+('/denim-color.png' if plain else '/panel-color.png'))[:,:,:3]; img[:ybot,c0:c1]=cv2.remap(pre(im),m1,m2,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        if not plain:
            al=cv2.imread(A+nm+'/embro-color.png',-1)[:,:,3].astype(np.float32)/255; keep=np.ones_like(u)
            if (s,wh)==(1,'f'): keep=1-np.clip((.062-u)/.004,0,1)*np.clip((v-X['f'][RC,0,1]-.012)/.004,0,1)       # nothing stitched on the fly
            dn=cv2.remap(pre(cv2.imread(A+nm+'/denim-color.png')[:,:,:3]),m1,m2,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); img[:ybot,c0:c1]=img[:ybot,c0:c1]*keep[...,None]+dn*(1-keep[...,None]); emb[:ybot,c0:c1]=cv2.remap(cv2.GaussianBlur(al,(0,0),1.5),m1,m2,cv2.INTER_LINEAR)*keep; lum[:ybot,c0:c1]=dn.mean(2)
            t=cv2.remap(pre(cv2.imread(A+nm+'/panel-normal.png')[:,:,:3]),m1,m2,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)[:,:,::-1]/127.5-1; hgt=cv2.imread(A+nm+'/embro-height.png',-1).astype(np.float32); hgt=hgt if hgt.ndim==2 else hgt[...,0]; em=np.clip(cv2.remap(cv2.GaussianBlur(hgt,(0,0),2.),m1,m2,cv2.INTER_LINEAR)/65535*4/.12,0,1); gain=1+(relief-1)*em; gain*=keep; G[:ybot,c0:c1,0]=-t[...,0]/np.maximum(t[...,2],.3)*gain; G[:ybot,c0:c1,1]=t[...,1]/np.maximum(t[...,2],.3)*gain
            r=cv2.imread(A+nm+'/panel-rough.png',0); rough[:ybot,c0:c1]=cv2.remap(cv2.GaussianBlur(r,(0,0),1.5),m1,m2,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)/255.
        else: lum[:ybot,c0:c1]=img[:ybot,c0:c1].mean(2)
    # worn-light = ridge: whiskers and knee creases of the wash become soft relief
    lum/=255; fold=np.clip(C.blur(lum,2.6)-C.blur(lum,13),-.12,.12)*(1-emb)
    for q in('sm','rd','up','dn','ed'): l[q]=l[q]*(1-.72*C.blur(emb,.5))           # embroidery lies over the side seam
    l['H']=l['H']-.0+fold*6.
    # ---- wash and sewing on top
    I=lin(img); del img,yy,xx,lum,mpx; pale=lin(np.array([214,220,216.])); 
    def mixto(I,col,a):
        for j in range(3): I[...,j]+=(np.float32(col[j])-I[...,j])*a.astype(np.float32)
        return I
    
    if not plain: # keep embroidery clean of wear and seam lines? the clear zones already do; only stitches cross it
        pass
    I*=(1-.60*C.blur(l['sm'],.7))[...,None]; I*=(1-.22*C.blur(l['sm'],4.))[...,None]
    fine=np.clip(.8+.45*noise(h,w,(3,3),rng),0,1.6); I=mixto(I,pale,np.clip(.62*l['up']*fine*np.clip(l['rd']*1.4,0,1),0,.8)); I*=(1-.34*l['dn']*np.clip(l['rd']*1.4,0,1))[...,None]; I=mixto(I,pale,np.clip(.55*l['ed']*fine,0,.75))
    I*=(1-.45*C.blur(l['body'],.7)*(1-l['st']))[...,None]
    th=lin(np.array(thread[::-1],float)); v=(.82+.22*noise(h,w,(C.k*.02,C.k*.02),rng))*(.75+.5*C.blur(l['st'],.12)); a=np.clip(l['st']*1.05,0,1)*.94
    for j in range(3): I[...,j]+=(th[j]*v-I[...,j])*a
    I=mixto(I,th*.92,np.clip(l['tm'],0,1)*.95); I=mixto(I,th*.8,np.clip(l['bh']-l['bs'],0,1)*.9); I*=(1-.85*l['bs'])[...,None]
    # leather patch
    px,py=ISL['patch']; x0,x1,y0,y1=[int(q*C.k) for q in(px-.002,px+.072,py-.002,py+.052)]; hh,ww=y1-y0,x1-x0; su=cairo.ImageSurface(cairo.FORMAT_A8,ww,hh); c=cairo.Context(su); c.scale(C.k,C.k); c.select_font_face('DejaVu Sans',cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD); c.set_font_size(.0155); e=c.text_extents('MAKA'); c.move_to(.037-e[2]/2-e[0],.031); c.show_text('MAKA'); tx=np.frombuffer(su.get_data(),np.uint8).reshape(hh,-1)[:,:ww].astype(np.float32)/255
    br=C.mask([(np.array([(px+.0065,py+.006),(px+.0635,py+.006),(px+.0635,py+.0435),(px+.0065,py+.0435),(px+.0065,py+.006)]),.0008,(.0028,.0011),1,'b')])[y0:y1,x0:x1]; lt=lin(np.array([62,98,146.]))*(.9+.10*noise(hh,ww,(9,9),rng)+.06*noise(hh,ww,(2,2),rng))[...,None]; lt=lt*(1-.62*tx[...,None]); lt=lt*(1-br[...,None])+th*br[...,None]; I[y0:y1,x0:x1]=lt; Hp=-.45*C.blur(tx,.25)+.3*br; H=l['H'].copy(); H[y0:y1,x0:x1]=Hp; rough[y0:y1,x0:x1]=.62
    g=G*1.0+slopes(H,C.k)*1.35; rough=np.clip(rough-.10*l['st'],0.35,1); out=(np.clip(I,0,1)**(1/2.2)*255+.5).astype(np.uint8)
    # blank the unused atlas area (smaller files)
    us=C.poly([np.vstack([put(*q,X[q[1]])[0],put(*q,X[q[1]])[:,-1],put(*q,X[q[1]])[::-1][0],put(*q,X[q[1]])[::-1][:,0]]) for q in ks]+[np.array([(a,b),(c_,b),(c_,d),(a,d)]) for a,b,c_,d in((.01,STRIP,1.03,STRIP+.112),(1.04,STRIP-.002,1.385,STRIP+.185),(1.39,STRIP+.10,1.48,STRIP+.16),(1.515,STRIP-.003,1.55,STRIP+.062))]); us=(cv2.dilate(us,np.ones((41,41),np.uint8))>.5)[...,None]; lo=cv2.resize(cv2.resize(out,(w//64,h//64),interpolation=cv2.INTER_AREA),(w,h)); out=np.where(us,out,lo); g=np.where(us,g,0)
    rs=lambda a,W_:cv2.resize(a,(W_,int(round(W_*AH/AW))),interpolation=cv2.INTER_AREA) if W_!=w else a
    gs=np.dstack([rs(g[...,0].astype(np.float32),WN),rs(g[...,1].astype(np.float32),WN)])
    if WN<w: gs*=1.15
    cv2.imwrite(OUT+f'{name}-color.webp',out,[cv2.IMWRITE_WEBP_QUALITY,68]); cv2.imwrite(OUT+f'{name}-nrm.webp',pack_nrm(gs),[cv2.IMWRITE_WEBP_QUALITY,76]); cv2.imwrite(OUT+f'{name}-rough.webp',cv2.cvtColor((rs(rough,1024)*255).astype(np.uint8),cv2.COLOR_GRAY2BGR),[cv2.IMWRITE_WEBP_QUALITY,75]); cv2.imwrite(f'/home/claude/work/pants/{name}-atlas.jpg',cv2.resize(out,(1700,int(1700*AH/AW)),interpolation=cv2.INTER_AREA)); print(name,out.shape,[os.path.getsize(OUT+f'{name}-{x}.webp')//1024 for x in('color','nrm','rough')],'KB')
def sheet(style,fig,name=None):
    name=name or style; jeans=JEANS(style); cov=[['legs']]; trim=dict(fabric='metal',tint=False,color='#a3663c',rough=.38,metal=1.0,sheen=0) if jeans else dict(fabric='plastic',tint=True,shade=.72,rough=.42,sheen=0)
    cl=dict(fabric='denim',tint=False,color='#8fa3b0',rough=.88,sheen=.15,maps={k:f'{name}-{k}.webp' for k in('color','nrm','rough')}) if jeans else dict(fabric='twill',tint=True,rough=.86,sheen=.25,maps={k:f'{style}-{k}.webp' for k in('detail','nrm')})
    js=dict(parts=dict(cloth=cl,trim=trim),covers=dict(body=covers(style,fig)),notes='UV1 is one atlas shared by both figures; left/right named from the wearer. '+('Denim weave is already painted in color/nrm at true scale: use little or no tiled weave on top.' if jeans else 'Weave comes from the tiled twill on UV0 (metres).'))
    if name!=style: js['glb']=f'{style}-{fig}.glb'
    json.dump(js,open(OUT+f'{name}-{fig}.json','w'),indent=1)
def covers(style,fig): return ['hips','thighs'] if style=='shorts' else ['hips','legs']
if __name__=='__main__':
    st=sys.argv[1]
    if JEANS(st) and len(sys.argv)>2: n='jeans-'+sys.argv[2]; jeansmaps(n,sys.argv[2],False); [sheet('jeans',f,n) for f in('tall','petite')]
    elif JEANS(st): jeansmaps('jeans','tecoma',True); [sheet('jeans',f) for f in('tall','petite')]
    else: tinted(st); [sheet(st,f) for f in('tall','petite')]
