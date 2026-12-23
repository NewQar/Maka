"""Soft cotton bucket hat: two-piece side wall, oval top, eight-row stitched sloping brim."""
from hatlib import *; from caps import finish
K=3650; A_,B_=.074,.104; CLR=.0078; BL=.060; ROWS=8; NT=61
def build(fig,atlas=None):
    h=Head(fig,A_,B_); H=h.hs+.010; th=np.linspace(-np.pi,np.pi,241); b=gaussian_filter(h.base(th)+CLR,4,mode='wrap'); b0=b.mean(); g=np.random.default_rng(4)
    wave=lambda t,k,s:sum(np.cos(t*n+p)*a for n,p,a in zip(k,np.random.default_rng(s).uniform(0,TAU,len(k)),1/np.sqrt(np.arange(1,len(k)+1))))/1.5
    # side wall + top as one smooth profile by arc length, seam where they meet
    m=300; q=np.linspace(0,1,m); R=[]
    for i,t in enumerate(th):
        hh=H*(1-.011*wave(t,(2,3,4),7)); r1=b[i]*.905; pts=np.array([[b[i],0],[b[i]*.985,hh*.35],[b[i]*.95,hh*.75],[r1,hh*.955]]); y=np.linspace(0,hh*.955,150); r=np.interp(y,pts[:,1],pts[:,0]); r=gaussian_filter(r,22,mode='nearest'); x=np.linspace(1,0,151)[1:]; rt=r[-1]*x; yt=hh*.955+.0115*(1-x**3.2)*1.0
        R.append(np.c_[np.r_[r,rt],np.r_[y,yt]])
    R=np.array(R); R=gaussian_filter(R,(0,5.5,0),mode='nearest'); R[:,-1,0]=0; R[:,-1,1]=R[:,-1,1].mean(); L=np.stack([R[...,0]*np.sin(th)[:,None],R[...,1],R[...,0]*np.cos(th)[:,None]],-1)
    n3=noise3(L*[1,.75,1],.075,21)*.0015+noise3(L*[1,.5,1],.042,22)*.0005; u=L-[0,H*.45,0]; u/=np.linalg.norm(u,axis=-1,keepdims=True); k=ss(0,.35,np.arange(300)/300)*(1-.5*ss(.8,1,np.arange(300)/300)); L=L+u*(n3*k[None])[...,None]
    # a lazy slump: the crown leans on the skull at one side
    for a0,y0,am,wa,wy in((-.9,.72,-.0019,.6,.18),(1.7,.66,-.0018,.5,.17),(2.9,.60,-.0021,.6,.2),(.55,.80,-.0011,.45,.16)):
        dt=(th-a0+np.pi)%TAU-np.pi; L=L+u*(am*np.exp(-(dt/wa)**2)[:,None]*np.exp(-((L[...,1]/H-y0)/wy)**2))[...,None]
    L=h.push(L,CLR-.0012,.0035); L[-1]=L[0]; L[:,-1]=L[:-1,-1].mean(0)
    W0,T0=L[:,:150],L[:,149:]
    def table(X): d=np.concatenate([np.zeros((len(th),1)),np.cumsum(np.linalg.norm(np.diff(X,axis=1),axis=2),1)],1); s=np.linspace(0,1,120); return RegularGridInterpolator((th,s),np.array([[np.interp(s*d[i,-1],d[i],X[i,:,c]) for c in range(3)] for i in range(len(th))]).transpose(0,2,1)),float(np.median(d[:,-1]))
    wall,hw=table(W0); topf,_=table(T0); wr=lambda t:(t+np.pi)%TAU-np.pi; ev=lambda f,t,s:f(np.stack(np.broadcast_arrays(wr(t),np.clip(s,0,1)),-1))
    b1=float(np.linalg.norm(W0[:,0][:,[0,2]],axis=1).mean()); M=Mesh(); isl={}; rm=b1+BL*.5*np.cos(np.radians(36))
    # flat pieces
    e_t=np.linspace(-np.pi,np.pi,400); ed=ev(topf,e_t,0*e_t); edge=np.stack([ed[:,0],ed[:,2]],-1); cz=float(edge[:,1].mean()); edge[:,1]-=cz; sc=1.035
    if atlas is None:
        for nm in('w0','w1'):
            I=Isl(-np.pi/2*b1,np.pi/2*b1,-.006,hw,K,.002); ln=lambda y:np.array([[-1,y],[1,y]])
            for sd in(-1,1):
                D=abs(I.gx-sd*np.pi/2*b1); I.H-=.0005*np.exp(-(D/.0007)**2); I.T*=1-.42*np.exp(-(D/.0006)**2)-.05*np.exp(-(D/.004)**2); pucker(I,D,I.gy+.01,.009,.00011,seed=31+sd); stitch(I,D,I.gy+.01,.0030)
            D=abs(I.gy); I.T*=1-.34*np.exp(-(np.maximum(I.gy,0)/.0014)**2)-.1*np.exp(-(D/.006)**2); stitch(I,D,I.gx+1,.0032); pucker(I,D,I.gx+1,.012,.00010,wl=.007,seed=35)
            D=abs(I.gy-hw); I.H-=.0004*np.exp(-(D/.0008)**2); I.T*=1-.26*np.exp(-(D/.0007)**2)-.05*np.exp(-(D/.004)**2); stitch(I,D,I.gx+1,.0031); pucker(I,D,I.gx+1,.012,.00014,seed=36 if nm=='w0' else 37); isl[nm]=I
        for sg in(1,-1):   # eyelet holes sit under the metal rings
            pass
        E=edge*sc; I=Isl(E[:,0].min(),E[:,0].max(),E[:,1].min(),E[:,1].max(),K,.002); D,A=I.dist(E); I.H-=.0004*np.exp(-(D/.0008)**2); I.T*=1-.26*np.exp(-(D/.0007)**2)-.05*np.exp(-(D/.004)**2); stitch(I,D,A,.0031); pucker(I,D,A,.012,.00014,seed=41); isl['top']=I
        for nm in('b0','b1'):
            I=Isl(-np.pi/2*rm,np.pi/2*rm,-.002,BL+.002,K,.0015); y=I.gy
            for sd in(-1,1): D=abs(I.gx-sd*np.pi/2*rm); I.H-=.0005*np.exp(-(D/.0007)**2); I.T*=1-.42*np.exp(-(D/.0006)**2); stitch(I,D,I.gy+.01,.0030)
            for r in range(ROWS): stitch(I,abs(y-(BL-.0040-r*.0066)),I.gx+1+r*.001,0.,pitch=.0034)
            I.H+=.00020*np.cos((BL-.0040-y)/.0066*TAU+np.pi)*ss(BL-.0005,BL-.004,y); I.T*=1-.36*np.exp(-(np.maximum(y,0)/.0016)**2)-.10*np.exp(-(np.maximum(y,0)/.007)**2); pucker(I,abs(y-BL*.6),I.gx+1,.08,.00005,wl=.0065,seed=44 if nm=='b0' else 45); isl[nm]=I
        Wd=max(isl['b0'].w,isl['w0'].w)/K+.0006; Hd=(isl['w0'].h*2+isl['b0'].h*2+isl['top'].h)/K+.003; AT=Atlas(Wd,Hd,K); y=0
        for nm in('w0','w1','b0','b1','top'): AT.put(nm,isl[nm],0,y); y+=isl[nm].h/K+.0004
        nt=AT.save('bucket'); atlas=AT; AT.ref=dict(b1=b1,hw=hw,rm=rm,edge=np.abs(edge).max(0))
        cv2.imwrite(W+'t/bucket-maps.jpg',np.hstack([cv2.resize((nt[0][...,::-1]+1)*127,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA).astype(np.uint8),cv2.cvtColor(cv2.resize((nt[1]*255).astype(np.uint8),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),cv2.COLOR_GRAY2BGR)]))
    r=atlas.ref; nr=26
    # brim surface
    def brim(t,x,off):
        P0=ev(wall,t,0*t); d=np.stack([np.sin(t),0*t,np.cos(t)],-1); sl=np.radians(33+4.5*(1-np.cos(2*t))/2*1.6+3.0*wave(t,(2,3,5),13)); sl=sl+np.radians(10)*(x-.3); Lx=x*BL; mid=np.radians(33+4.5*(1-np.cos(2*t))/2*1.6+3.0*wave(t,(2,3,5),13)-3+5*x)
        P=P0-d*.0012+d*(Lx*np.cos(mid))[...,None]-np.array([0,1.,0])*(Lx*np.sin(mid)+.0016)[...,None]; P[...,1]+=.0026*x**2*wave(t,(3,5,7),17); nn=d*np.sin(sl)[...,None]+np.array([0,1.,0])*np.cos(sl)[...,None]; return P+nn*off[...,None]
    for hi in(0,1):
        t=np.linspace(-np.pi/2,np.pi/2,NT)+hi*np.pi; tl=t-hi*np.pi; s=np.linspace(0,1,nr); T,S=np.meshgrid(t,s); TL=T-hi*np.pi; P=ev(wall,T,S)
        nw=sheet_normals(P); nw*=np.sign((nw*P*[1,0,1]).sum(-1,keepdims=True)); val=-.0009*np.exp(-((np.pi/2-abs(TL))*b1/.0022)**2)-.0006*np.exp(-((1-S)*hw/.0022)**2); P=P+nw*val[...,None]; E=[P[0]+nw[0]*a_+[0,b_,0] for a_,b_ in((-.0004,-.0006),(-.0012,-.0004),(-.0016,.006))]
        PP=np.concatenate([np.array(E)[::-1],P]); ly=np.r_[-.004,-.0012,-.0006,s*hw]; uu=np.stack([np.repeat((tl*b1)[None],len(ly),0),np.repeat(ly[:,None],NT,1)],-1); q=np.stack([uu[...,0]*r['b1']/b1,uu[...,1]*r['hw']/hw],-1); U0=uu+[hi*np.pi*b1,0]; M.add('cloth',h.world(PP),U0,atlas.uv(f'w{hi}',q),c=h.O+h.nv*.05)
        j=slice(None,None,3); Pi=(P-nw*.0016)[:,::2][list(range(0,nr,3))+[nr-1]]; M.add('lining',h.world(Pi),np.zeros(Pi.shape[:2]+(2,)),np.zeros(Pi.shape[:2]+(2,)),True)
        x=np.r_[-.02,np.linspace(0,.97,15)]; TH=.0013; X=np.repeat(x[:,None],NT,1); Tb=np.repeat(t[None],len(x),0); up=brim(Tb,X,0*X+TH); ang=np.linspace(np.radians(60),0,4); Eg=np.stack([brim(t,0*t+.975+.025*np.cos(a_),0*t+TH*np.sin(a_)) for a_ in ang]); dn=np.stack([brim(t,0*t+.975+.025*np.cos(a_),0*t-TH*np.sin(a_)) for a_ in ang[::-1]]); lo=brim(Tb[::-1],X[::-1],0*X-TH)
        fy=np.r_[x*BL,np.full(4,BL*.995)]; fl=np.stack([np.repeat((tl*rm)[None],len(fy),0),np.repeat(fy[:,None],NT,1)],-1); q=np.stack([fl[...,0]*r['rm']/rm,fl[...,1]],-1); U0=fl+[hi*np.pi*rm,0]; M.add('cloth',h.world(np.concatenate([up,Eg])),U0,atlas.uv(f'b{hi}',q),d=h.nv); M.add('under',h.world(np.concatenate([dn,lo])),U0[::-1],atlas.uv(f'b{hi}',q[::-1]),d=-h.nv)
    t=np.linspace(-np.pi,np.pi,2*NT-1); s=np.linspace(0,1,14); T,S=np.meshgrid(t,s); P=ev(topf,T,S); P[...,1]-=.0006*np.exp(-(S*b1/.0022)**2); ed=np.stack([np.interp(t,e_t,edge[:,0]),np.interp(t,e_t,edge[:,1])],-1); fl=ed[None]*(1-S)[...,None]; q=fl*sc*(r['edge']/np.abs(edge).max(0)); M.add('cloth',h.world(P),fl,atlas.uv('top',q),d=h.nv); Pi=(P-[0,.0016,0])[::3][:, ::2]; Pi=np.concatenate([Pi,(P-[0,.0016,0])[-1:, ::2]]); M.add('lining',h.world(Pi),np.zeros(Pi.shape[:2]+(2,)),np.zeros(Pi.shape[:2]+(2,)),True)
    ys=[(.0000,-.0012),(-.0008,-.0022),(.0004,-.0034),(.011,-.0036),(.022,-.0034),(.030,-.0030),(.0304,-.0018)]; Pq=[]
    for y,o in ys: P0=ev(wall,t,0*t+max(y,0)/hw); d=np.stack([np.sin(t),0*t,np.cos(t)],-1); Pq.append(P0+d*o+[0,min(y,0),0])
    Pq=np.array(Pq); uu=np.stack([np.repeat((t*b1)[None],len(ys),0),np.repeat(np.array([y for y,_ in ys])[:,None],len(t),1)],-1); M.add('sweatband',h.world(Pq),uu,uu*0+.5,True)
    # two metal eyelets each side
    for c0 in(np.pi/2,-np.pi/2):
        for dt in(-.21,.21):
            tc=np.array([c0+dt]); sy=np.array([.56]); c=ev(wall,tc,sy)[0]; e1=ev(wall,tc+.02,sy)[0]-c; e1/=np.linalg.norm(e1); up=ev(wall,tc,sy+.03)[0]-c; up/=np.linalg.norm(up); nn=np.cross(e1,up); nn*=np.sign(nn@(c*[1,0,1])); a=np.linspace(0,TAU,29); k=np.linspace(np.pi*.0,np.pi,7); Q=np.stack([c+nn*(.0002+.0010*np.sin(x))+(np.cos(a)[:,None]*e1+np.sin(a)[:,None]*up)*(.0043+.0014*np.cos(x)) for x in k]); M.add('metal',h.world(Q),np.zeros(Q.shape[:2]+(2,)),np.zeros(Q.shape[:2]+(2,))+.5,d=h.world(nn[None])[0]-h.O)
            Q=np.stack([c+nn*.0006+(np.cos(a)[:,None]*e1+np.sin(a)[:,None]*up)*x for x in(.0032,.0)]); M.add('holes',h.world(Q),np.zeros(Q.shape[:2]+(2,)),np.zeros(Q.shape[:2]+(2,))+.5,d=h.world(nn[None])[0]-h.O)
    return h,M.parts(3e-5),atlas
if __name__=='__main__':
    h,P,A=build('tall'); X=dict(); 
    def fix(P,h):   # orientation of cloth sheets: outside of the crown / top of the brim faces out
        for p in P:
            if p['name'] in():
                c=p['V']-(h.O+h.nv*.02); 
                if (c*p['N']).sum()<0: p['F']=p['F'][:,::-1]; p['N']=-p['N']
    fix(P,h); finish('bucket',h,P); h,P,_=build('petite',A); fix(P,h); finish('bucket',h,P)
