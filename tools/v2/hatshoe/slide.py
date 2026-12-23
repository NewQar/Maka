"""Moulded one-piece slide sandal, cut to each figure's own foot. The bare foot stays visible."""
from hatlib import *; from shoeplace import CFG
from scipy.spatial import ConvexHull
LIFT=dict(tall=.028,petite=.025); K=3300
def footlocal(fig):
    r=makaglb.load_rig(fig); V=r['V'];F=r['F'].astype(int); c=CFG[fig]; t=np.radians(c['out']); out=[]
    for sg in(1,-1): Q=V*[sg,1,1]; k=(Q[:,0]>0)&(Q[:,1]<.16); q=Q[k]-[c['c'][0],0,c['c'][1]]; out.append(np.c_[q[:,0]*np.cos(t)-q[:,2]*np.sin(t),q[:,1],q[:,0]*np.sin(t)+q[:,2]*np.cos(t)])
    return r,np.vstack(out),c,t
def outline(P):
    k=2000; o=np.array([-.12,-.26]); im=np.zeros((int(.44*k),int(.24*k)),np.uint8); q=P[P[:,1]<.035]
    for x,z in q[:,[0,2]]: cv2.circle(im,(int((x-o[0])*k),int((z-o[1])*k)),4,255,-1)
    el=lambda r:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(r*k)+1,)*2); im=cv2.morphologyEx(im,cv2.MORPH_CLOSE,el(.045)); im=cv2.dilate(im,el(.0075)); im=((cv2.GaussianBlur(im.astype(np.float32),(0,0),.011*k)>120)*255).astype(np.uint8); c=max(cv2.findContours(im,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len)[:,0]/k+o
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[c,c[:1]],axis=0),axis=1))]; n=168; s=np.linspace(0,d[-1],n,endpoint=False); C=np.c_[np.interp(s,d,np.r_[c[:,0],c[0,0]]),np.interp(s,d,np.r_[c[:,1],c[0,1]])]; C=gaussian_filter(C,(2.5,0),mode='wrap')
    a=np.roll(C,-1,0)-np.roll(C,1,0); area=(C[:,0]*np.roll(C[:,1],-1)-np.roll(C[:,0],-1)*C[:,1]).sum()
    if area<0: C=C[::-1]
    C=np.roll(C,-int(np.argmin(C[:,1])),0); a=np.roll(C,-1,0)-np.roll(C,1,0); N=np.c_[-a[:,1],a[:,0]]; N/=np.linalg.norm(N,axis=1,keepdims=True); return C,N   # N points inward
def build(fig,atlas=None):
    rig,P,c,t=footlocal(fig); C,Ni=outline(P); L=LIFT[fig]; z0,z1=C[:,1].min(),C[:,1].max(); ln=z1-z0; u=lambda z:(z-z0)/ln
    bot=lambda z:-L+.0065*ss(.74,1.0,u(z))**1.3; topy=lambda z:-.0008+.0008*ss(.7,1,u(z))
    n=len(C); M=Mesh(); per=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[C,C[:1]],axis=0),axis=1))]; cl=lambda A:np.concatenate([A,A[:,:1]],1)
    # wall: (inset, height fraction 0 bottom..1 footbed level, extra y)
    prof=[(.0055,0,0),(.0022,0,.0003),(.0006,0,.0016),(.0000,0,.004),(.0006,.30,0),(.0015,.50,0),(.0006,.72,0),(-.0002,.9,0),(.0000,1,.0012),(.0008,1,.0032),(.0022,1,.0045),(.0040,1,.0048),(.0060,1,.0040),(.0085,1,.0022),(.0115,1,.0006)]
    W_=[]
    for d,h,e in prof: q=C+Ni*d; yb,yt=bot(q[:,1]),topy(q[:,1]); rim=1+.35*ss(.25,.0,u(q[:,1])); W_.append(np.c_[q[:,0],yb+(yt-yb)*h+e*(rim if h==1 else 1),q[:,1]])
    W_=np.array(W_); v=np.r_[0,np.cumsum(np.linalg.norm(np.diff(W_[:,n//4],axis=0),axis=1))]; uvw=np.stack([np.repeat(per[None],len(v),0),np.repeat(v[:,None],n+1,1)],-1)
    # footbed and underside: rings shrinking to a spine
    zz=np.clip(C[:,1],z0+.045*ln/.29,z1-.05*ln/.29); half=np.array([np.interp(z,np.linspace(z0,z1,60),[0]*60) for z in zz]); 
    zg=np.linspace(z0,z1,80); mid=[]; 
    for z in zg:
        s=[]; 
        for i in range(n):
            a,b=C[i],C[(i+1)%n]
            if (a[1]-z)*(b[1]-z)<=0 and a[1]!=b[1]: s.append(a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1]))
        mid.append(np.mean([min(s),max(s)]) if s else np.nan)
    mid=np.array(mid); mid=np.interp(zg,zg[~np.isnan(mid)],mid[~np.isnan(mid)]); mid=gaussian_filter(mid,4,mode='nearest'); sp=np.c_[np.interp(zz,zg,mid),zz]
    q0=C+Ni*.0115; f=np.linspace(0,1,9); Bd=np.array([np.c_[(q0*(1-a)+sp*a)[:,0],topy((q0*(1-a)+sp*a)[:,1])+.0006*(1-a)**4,(q0*(1-a)+sp*a)[:,1]] for a in f]); q1=C+Ni*.0055; Ud=np.array([np.c_[(q1*(1-a)+sp*a)[:,0],bot((q1*(1-a)+sp*a)[:,1]),(q1*(1-a)+sp*a)[:,1]] for a in f[::2]])
    # strap: taut skin over the instep, a quarter back from the toes
    k=ln/.295; zf,zb=.040*k,-.052*k; ns,na=23,49; S=[]
    side=lambda z,sg:(lambda i:C[i][0])(np.argmin(abs(C[:,1]-z)+ (C[:,0]*sg<0)*9))
    for a in np.linspace(0,1,ns):
        z=zf+(zb-zf)*a; lean=.35; tilt=lambda y:z-(y-.03)*lean*.0
        q=P[abs(P[:,2]-z)<.0055]; q=q[q[:,1]>.002]; xl,xr=side(z,1)-.0012,side(z,-1)+.0012; xl,xr=max(xl,xr),min(xl,xr); pt=np.r_[q[:,:2]*[1.0,1.0],[[xl,-.010],[xl-.0004,.004],[xr,-.010],[xr+.0004,.004],[0,-.02]]]; H=pt[ConvexHull(pt).vertices]; ctr=np.array([(xl+xr)/2,.0]); ang=np.linspace(-.13,np.pi+.13,241); D=np.c_[np.cos(ang),np.sin(ang)]; H2=np.r_[H,H[:1]]
        r=np.zeros(241)
        for i in range(len(H)):
            p,e=H2[i]-ctr,H2[i+1]-H2[i]; den=D[:,0]*e[1]-D[:,1]*e[0]; 
            with np.errstate(all='ignore'): rr=(p[0]*e[1]-p[1]*e[0])/den; ss_=(p[0]*D[:,1]-p[1]*D[:,0])/den
            r=np.where((ss_>=-1e-6)&(ss_<=1+1e-6)&(rr>0),np.maximum(r,rr),r)
        S.append(ctr+D*gaussian_filter(r,3,mode='nearest')[:,None])
    S=gaussian_filter(np.array(S),(1.6,0,0),mode='nearest'); S2=np.zeros((ns,na,3))
    for i in range(ns): d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(S[i],axis=0),axis=1))]; g=np.linspace(0,d[-1],na); S2[i]=np.c_[np.interp(g,d,S[i][:,0]),np.interp(g,d,S[i][:,1]),np.full(na,zf+(zb-zf)*i/(ns-1))]
    hgt=np.clip(S2[...,1]/.05,0,1.3); aa=np.linspace(0,1,ns)[:,None]; S2[...,2]+=(-.018*k*hgt)*(1-aa)+(-.006*k*hgt)*aa+0.004*np.sin(np.pi*np.linspace(0,1,na))[None]*(1-aa)      # edges sweep back over the top of the foot
    from trimesh.proximity import ProximityQuery     # lift the strap wherever the foot still reaches it
    BF0=rig['F'].astype(int); PQ=[]
    for sg in(1,-1):
        Q=rig['V']*[sg,1,1]; q=Q-[c['c'][0],0,c['c'][1]]; q=np.c_[q[:,0]*np.cos(t)-q[:,2]*np.sin(t),q[:,1],q[:,0]*np.sin(t)+q[:,2]*np.cos(t)]; k_=(Q[:,0]>0)&(Q[:,1]<.13); f_=BF0[k_[BF0].all(1)]; m_=trimesh.Trimesh(q,f_ if sg>0 else f_[:,::-1],process=False); PQ.append((ProximityQuery(m_),m_.face_normals))
    for it in range(8):
        nn=sheet_normals(S2); nn*=np.sign((nn*(S2-[0,-.01,0])*[1,1,0]).sum(-1,keepdims=True)); need=np.zeros(S2.shape[:2])
        for pq,fn_ in PQ: cp,_,ti=pq.on_surface(S2.reshape(-1,3)); sd=((S2.reshape(-1,3)-cp)*fn_[ti]).sum(1).reshape(need.shape); need=np.maximum(need,np.clip(.0012-sd,0,.02)*(S2[...,1]>.004))
        if it<6: need=np.maximum(need,gaussian_filter(need,(2.5,2.5),mode='nearest')*1.05)
        S2=S2+nn*need[...,None]
    print('strap still short by mm',(need.max()*1000).round(2))
    nn=sheet_normals(S2); nn*=np.sign((nn*(S2-[0,-.01,0])*[1,1,0]).sum(-1,keepdims=True)); sl=np.linspace(0,1,ns); Tn=.0048; e=np.linspace(-1,1,ns)
    rows=[]; 
    prof2=np.concatenate([np.c_[np.linspace(0,1,ns),np.full(ns,1.)]]); al=np.linalg.norm(np.diff(S2,axis=0),axis=2).mean(1).sum(); ins=.0012
    def strap(off,edge): return S2+nn*(off)
    T_=.0012+.0042*np.clip(1-abs(e)**9,0,1)**.5; upS=S2+nn*T_[:,None,None]; loS=S2+nn*np.where(abs(e)>.98,.0012,.0009)[:,None,None]
    ring=np.concatenate([upS,loS[::-1],upS[:1]]); vs=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ring[:,na//2],axis=0),axis=1))]; al=np.linalg.norm(np.diff(S2[ns//2],axis=0),axis=1).sum(); us=np.linspace(0,al,na)
    uvs=np.stack([np.repeat(us[None],len(vs),0),np.repeat(vs[:,None],na,1)],-1); wS=vs[ns-1]
    plan=lambda A:np.stack([A[...,0],A[...,2]],-1); ref=dict(per=per[-1],v=v[-1],us=al,vs=vs[-1],box=np.array([C[:,0].min(),C[:,0].max(),z0,z1]))
    if atlas is None:
        g=np.random.default_rng(3); isl={}; grain=lambda I,a=1:np.asarray(gaussian_filter(g.normal(size=I.H.shape),.9))*.00002*a
        I=Isl(0,per[-1],0,v[-1],K,.002); I.H+=grain(I); yl=v[4]; 
        for y in(.42,.50): D=abs(I.gy-v[-1]*y); I.H-=.0004*np.exp(-(D/.0007)**2); I.T*=1-.10*np.exp(-(D/.0008)**2)
        isl['wall']=I
        I=Isl(0,al,0,vs[-1],K,.002); I.H+=grain(I); ed=np.minimum(I.gy,wS-I.gy); D=abs(ed-.0085); on=(I.gy<wS); I.H-=on*.0005*np.exp(-(D/.0008)**2); I.T*=1-on*.12*np.exp(-(D/.0009)**2); isl['strap']=I
        I=Isl(C[:,0].min(),C[:,0].max(),z0,z1,K,.002); D,A=I.dist(np.r_[q0,q0[:1]]); uz=(I.gy-z0)/ln; gx,gy=I.gx/.0052,I.gy/.0045; gx=gx+.5*(np.floor(gy)%2); r=np.hypot((gx%1-.5)*.0052,(gy%1-.5)*.0045); inside=ss(.006,.011,D); nub=np.clip(1-(r/.0017)**2,0,1)**.6; I.H+=nub*.00055*inside; I.T*=1-.10*inside*(1-nub); I.H+=grain(I); isl['bed']=I
        Wd=max(per[-1]+.006,0); AT=Atlas(max(isl['wall'].w,isl['bed'].h+isl['strap'].w)/K+.002,(isl['wall'].h+max(isl['bed'].w,isl['strap'].h))/K+.003,K); AT.put('wall',isl['wall'],0,0); y=isl['wall'].h/K+.0006; AT.put('bed',isl['bed'],0,y,rot=True); AT.put('strap',isl['strap'],isl['bed'].h/K+.0006,y); AT.ref=ref; AT.save('slide'); atlas=AT
    R=atlas.ref; b,B=ref['box'],R['box']; pm=lambda q:np.stack([B[0]+(q[...,0]-b[0])/(b[1]-b[0])*(B[1]-B[0]),B[2]+(q[...,1]-b[2])/(b[3]-b[2])*(B[3]-B[2])],-1)
    M.add('cloth',cl(W_),uvw,atlas.uv('wall',uvw*[R['per']/ref['per'],R['v']/ref['v']])); M.add('footbed',cl(Bd),plan(cl(Bd)),atlas.uv('bed',pm(plan(cl(Bd))))); M.add('sole',cl(Ud),plan(cl(Ud)),atlas.uv('bed',pm(plan(cl(Ud))))*0+.5); M.add('cloth',ring,uvs,atlas.uv('strap',uvs*[R['us']/ref['us'],R['vs']/ref['vs']]))
    parts=M.parts(2e-5); 
    for p in parts:   # put sheets the right way out by component
        tm=trimesh.Trimesh(p['V'],p['F'],process=False); u_,inv=np.unique(p['V'].round(6),axis=0,return_inverse=True); from scipy.sparse.csgraph import connected_components; from scipy.sparse import coo_matrix; G_=inv.ravel()[p['F']]; _,l=connected_components(coo_matrix((np.ones(G_.size),(G_.ravel(),np.roll(G_,1,1).ravel())),shape=(len(u_),)*2),directed=False); lf=l[G_[:,0]]; lv=l[inv.ravel()]
        for i in np.unique(lf):
            kv=lv==i; m=p['V'][kv]; w_=np.array([0,-1.,0]) if p['name']=='sole' else np.array([0,1.,0]) if p['name']=='footbed' else None; sc=(p['N'][kv]@w_).sum() if w_ is not None else ((m-m.mean(0))*p['N'][kv]).sum()
            if sc<0: p['F'][lf==i]=p['F'][lf==i][:,::-1]; p['N'][kv]*=-1
    rot=lambda A:np.c_[A[:,0]*np.cos(t)+A[:,2]*np.sin(t),A[:,1],-A[:,0]*np.sin(t)+A[:,2]*np.cos(t)]
    for p in parts: p['V']=rot(p['V'])+[c['c'][0],0,c['c'][1]]; p['N']=rot(p['N'])
    BV,BF=rig['V'],rig['F'].astype(int); leg=(BV[:,0]>0)&(BV[:,1]<.5); ao(parts,[(BV,BF[leg[BF].all(1)])],dist=.05,rays=128,floor=-L-.0005) if not os.environ.get('NOAO') else [p.update(AO=np.ones(len(p['V']))) for p in parts]
    out=[]
    for p in parts:
        p['AO']=np.clip(smooth_attr(p['V'],p['F'],p['AO'],1)*1.06,0,1); m=len(p['V']); a=rigid(dict(p),rig,'footR'); b_=rigid(dict(p,V=p['V']*[-1,1,1],N=p['N']*[-1,1,1],F=p['F'][:,::-1]),rig,'footL'); out.append({x:(p[x] if x=='name' else np.r_[a[x],b_[x]+m] if x=='F' else np.r_[a[x],b_[x]]) for x in a})
    mp=dict(detail='slide-detail.webp',nrm='slide-nrm.webp'); base=dict(fabric='rubber',weave=False,rough=.58,sheen=0); J=dict(parts=dict(cloth=dict(base,tint=True,maps=mp),footbed=dict(base,tint=True,shade=.9,rough=.7,maps=mp),sole=dict(base,tint=True,shade=.8)),lift=L,covers=dict(body=[]),notes='Bare foot stays visible: hide nothing of the body. Raise the figure by lift while worn. Left/right share UV1.')
    save('slide',fig,out,J,rig); return atlas
if __name__=='__main__': A=build('tall'); build('petite',A)
