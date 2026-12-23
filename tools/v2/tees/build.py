"""Solver result -> render mesh (folded hems, rib tube, neck tape, inside faces), stitched maps, AO, skin -> public/models/v2"""
import sys,os,json,numpy as np,cv2; sys.path.insert(0,'/home/claude/work/shared'); import makaglb
from garment import *; from view import vnorm; from scipy.spatial import cKDTree; from scipy import ndimage as nd
OUT='/home/claude/maka/public/models/v2/'; RES=2048
def smooth(x,A,it,l=.5,keep=None):
    D=1/np.maximum(np.asarray(A.sum(1)).ravel(),1); x=x.copy()
    for _ in range(it):
        for s in(l,-l*1.04): d=(A@x)*D[:,None]-x; d=d if keep is None else d*keep[:,None]; x+=s*d
    return x
class Part:
    def __init__(s,n): s.n=n; s.V=[];s.N=[];s.U0=[];s.U1=[];s.F=[];s.S=[];s.k=0
    def add(s,V,N,U0,U1,F,S): s.V.append(V);s.N.append(N);s.U0.append(U0);s.U1.append(U1);s.F.append(np.asarray(F,int)+s.k);s.S.append(S);o=s.k;s.k+=len(V);return o
    def out(s): return dict(name=s.n,V=np.vstack(s.V),N=np.vstack(s.N),UV0=np.vstack(s.U0),UV1=np.vstack(s.U1),F=np.vstack(s.F),S=np.concatenate(s.S))
class Atlas:
    """boxes placed by shelves. each island: metres box (u0,v0,u1,v1) at density d px/m"""
    def __init__(s): s.I={}
    def put(s,k,box,d): s.I[k]=[box,d,None]
    def pack(s,pad=6):
        sc=1.
        while True:
            x=y=pad;row=0;ok=True
            for k in sorted(s.I,key=lambda k:-(s.I[k][0][3]-s.I[k][0][1])*s.I[k][1]*(sc if s.I[k][1]<1800 else 1)):
                (a,b,c,d),den,_=s.I[k]; den=den*sc if den<1800 else den; w,h=int(np.ceil((c-a)*den)),int(np.ceil((d-b)*den))
                if x+w+pad>RES: x=pad;y+=row+pad;row=0
                if x+w+pad>RES or y+h+pad>RES: ok=False;break
                s.I[k][2]=(x,y,den,w,h); x+=w+pad;row=max(row,h)
            if ok: break
            sc*=.985
        print('atlas main density %.0f px/m'%min(i[2][2] for i in s.I.values()))
    def uv(s,k,P): (a,b,c,d),_,(x,y,den,w,h)=s.I[k]; P=np.asarray(P); return np.c_[(x+(P[:,0]-a)*den)/RES,(y+(d-P[:,1])*den)/RES]
    def grid(s,k):
        (a,b,c,d),_,(x,y,den,w,h)=s.I[k]; m=4; X,Y=np.meshgrid(a+(np.arange(-m,w+m)+.5)/den,d-(np.arange(-m,h+m)+.5)/den); return X,Y,(slice(max(y-m,0),y+h+m),slice(max(x-m,0),x+w+m)),den
rng=np.random.default_rng(7)
def noise1(u,wl,seed): # smooth 1d noise along a seam
    r=np.random.default_rng(seed); n=int((u.max()-u.min())/wl)+6; k=r.normal(size=n); t=(u-u.min())/wl+1; i=t.astype(int); f=t-i; f=f*f*(3-2*f); return k[i]*(1-f)+k[i+1]*f
def stitches(u,v,v0,pitch=.0034,gap=.0007,w=.00030,phase=0.):
    """one needle row at v=v0: (height m, tone)"""
    d=v-v0; s=(u/pitch+phase)%1; L=pitch-gap; e=np.maximum(np.abs(s-.5)*pitch-(L/2-w),0); r=np.sqrt(d*d+e*e)/w; th=np.sqrt(np.clip(1-r*r*.9,0,1)); hole=np.exp(-((np.minimum(s,1-s)*pitch)**2+d*d)/(.00035**2)); groove=np.exp(-(d/.0011)**2)
    return .00030*th-.00034*groove-.0003*hole, 1-.13*groove*(1-(r<1))-.40*hole+.03*(r<1)
def pucker(u,v,vc,amp,reach,seed): f=np.exp(-((v-vc)/reach)**2); return amp*f*(noise1(u,.0062,seed)*.6+noise1(u,.013,seed+1)*.7+noise1(u,.03,seed+2)*.5)
def maps(at,shapes,extra,name,q=(82,86)):
    H=np.zeros((RES,RES),np.float32);D=np.ones((RES,RES),np.float32);G=np.ones((RES,RES),np.float32); nx=np.zeros((RES,RES),np.float32);ny=nx.copy()
    for k in at.I:
        X,Y,sl,den=at.grid(k); h,t=shapes[k](X,Y,den); nxx=-np.gradient(h,axis=1)*den; nyy=np.gradient(h,axis=0)*den; a,b=H[sl].shape; oy=h.shape[0]-a if sl[0].start==0 else 0; ox=h.shape[1]-b if sl[1].start==0 else 0; c=(slice(oy,oy+a),slice(ox,ox+b)); nx[sl]=nxx[c];ny[sl]=nyy[c];D[sl]=t[c]
    n=np.dstack([nx,ny,np.ones_like(nx)]); n/=np.linalg.norm(n,axis=2,keepdims=True); im=((n*.5+.5)*255+.5).astype(np.uint8)[...,::-1]; cv2.imwrite(OUT+name+'-nrm.webp',im,[cv2.IMWRITE_WEBP_QUALITY,q[1]]); cv2.imwrite(OUT+name+'-detail.webp',(np.clip(D,0,1)*255+.5).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,q[0]])
    return [os.path.getsize(OUT+name+s)//1024 for s in('-nrm.webp','-detail.webp')]
def segdist(P,X,Y,den):
    """distance (m) of each texel to a polyline"""
    im=np.full(X.shape,255,np.uint8); a,b=X[0,0],Y[0,0]; q=np.c_[(P[:,0]-a)*den,(b-P[:,1])*den]; cv2.polylines(im,[(q*16).round().astype(np.int32)],False,0,1,cv2.LINE_8,4); return cv2.distanceTransform(im,cv2.DIST_L2,5)/den
def band_rings(g):
    """closed loops of solver vertices: every row of every hem, neckline and rib, so edges can be smoothed along their length only"""
    P,off,sim=g['P'],g['off'],g['sim']; R=[]
    def row(k,b): return sim[off[k]+P[k].rows[b]]
    if 'hem' in P['front'].bands:
        for a,c in zip(row('front','hem'),row('back','hem')): R.append(np.r_[a,c[1:-1]] if a[0]==c[-1] else np.r_[a,c])
    if 'neck' in P['front'].bands:
        for a,c in zip(row('front','neck'),row('back','neck')): R.append(np.r_[a[:-1],c[:-1]])
    for k in('slR','slL'):
        if 'hem' in P[k].bands:
            for a in row(k,'hem'): R.append(a[:-1])
    for r in g.get('ribs',{}).values(): R+=list(r['ids'])
    return R
def ring_smooth(x,rings,it):
    x=x.copy()
    for r in rings:
        q=x[r]
        for _ in range(it):
            for l in(.5,-.53): q=q+l*((np.roll(q,1,0)+np.roll(q,-1,0))/2-q)
        x[r]=q
    return x
def calm(x,A,keep,lim=.0017,it=40):
    """iron out only the sharp pinches (elbow and underarm nips); broad folds are left alone"""
    D=1/np.maximum(np.asarray(A.sum(1)).ravel(),1); x=x.copy()
    for _ in range(it):
        d=(A@x)*D[:,None]-x; w=np.clip((np.linalg.norm(d,axis=1)-lim)/.0012,0,1); w=np.maximum(w,.9*(A@w)*D*1.6).clip(0,1)*np.maximum(keep,.35); x+=.6*w[:,None]*d
    return x
def seam_lines(g):
    return [g['sim'][g['off'][k]+g['P'][k].seg[n]] for k,ns in(('front',('sideR','sideL','shR','shL','armR','armL')),('back',('armR','armL')),('slR',('unR',)),('slL',('unR',))) for n in ns if n in g['P'][k].seg]
def line_smooth(x,lines,it):
    x=x.copy()
    for r in lines:
        q=x[r].copy()
        for _ in range(it):
            for l in(.5,-.51): d=np.zeros_like(q); d[1:-1]=(q[2:]+q[:-2])/2-q[1:-1]; q=q+l*d
        x[r]=q
    return x
def low_dir(g,x,nme='collar'):
    """per collar vertex: direction down into the body panel"""
    P,off,sim=g['P'],g['off'],g['sim']; o=np.zeros_like(x)
    if nme!='collar': k='sl'+nme[-1]; r=g['ribs'][nme]['ids']; return -(x[r[1]]-x[r[0]])/np.maximum(np.linalg.norm(x[r[1]]-x[r[0]],axis=1,keepdims=True),1e-9)
    for k in('front','back'): R=sim[off[k]+P[k].rows['neck']]; o[R[0]]=x[R[1]]-x[R[0]]
    v=o[g['ribs']['collar']['ids'][0]]; return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9)
def shell(g,x):
    """names of render pieces with solver ids; returns dict of arrays"""
    N=vnorm(x,g['Fs'][:len(g['F'])]); return N
def ao(parts,rig,n=72,R=.40):
    import trimesh; V=[rig['V'].astype(float)];F=[rig['F'].astype(int)];k=len(V[0])
    for p in parts: V.append(p['V']);F.append(p['F']+k);k+=len(p['V'])
    m=trimesh.Trimesh(np.vstack(V),np.vstack(F),process=False); I=trimesh.ray.ray_pyembree.RayMeshIntersector(m); i=np.arange(n)+.5; r=np.sqrt(i/n);ph=i*2.39996; d=np.c_[r*np.cos(ph),r*np.sin(ph),np.sqrt(1-i/n)]
    for p in parts:
        N=p['N']/np.linalg.norm(p['N'],axis=1,keepdims=True); a=np.where(np.abs(N[:,1:2])<.9,[[0,1,0]],[[1,0,0]]); t=np.cross(a,N);t/=np.linalg.norm(t,axis=1,keepdims=True);b=np.cross(N,t); occ=np.zeros(len(N)); o=p['V']+N*.0022
        for q in d: D=t*q[0]+b*q[1]+N*q[2]; hit=I.intersects_location(o,D,multiple_hits=False); L=np.full(len(N),9.); L[hit[1]]=np.linalg.norm(hit[0]-o[hit[1]],axis=1); occ+=np.clip(1-L/R,0,1)**.6*(L<8)
        p['AO']=np.clip(1-occ/n*1.05,.06,1)
    return parts
def skin(P,rig,kind,keepfore,A=None):
    """kind 0 = body panel, 1 = sleeve (per vertex). weights from nearby body points, legs folded into the hips, then smoothed"""
    nm=[str(s) for s in rig['names']]; B=np.zeros((len(rig['V']),len(nm))); np.add.at(B,(np.arange(len(B))[:,None],rig['J']),rig['W']); ix=nm.index
    for s in'LR':
        for l in('thigh','shin','foot'): B[:,ix('hips')]+=B[:,ix(l+s)]; B[:,ix(l+s)]=0
        if not keepfore: B[:,ix('upper'+s)]+=B[:,ix('fore'+s)]+B[:,ix('hand'+s)]; B[:,ix('fore'+s)]=B[:,ix('hand'+s)]=0
        else: B[:,ix('fore'+s)]+=.6*B[:,ix('hand'+s)]; B[:,ix('hand'+s)]*=.4
    arm=[ix(a+s) for a in('upper','fore','hand') for s in'LR']; ba=B[:,arm].sum(1); W=np.zeros((len(P),len(nm)))
    for k,sel in((0,ba<.55),(1,ba>.45)):
        m=kind==k
        if not m.any(): continue
        id_=np.where(sel)[0]; d,i=cKDTree(rig['V'][id_]).query(P[m],k=16); w=1/(d+.01)**2; w/=w.sum(1,keepdims=True); W[m]=(B[id_][i]*w[...,None]).sum(1)
    return W
def topJ(W): J=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,J,1); return J.astype(np.uint16),w/w.sum(1,keepdims=True)
def finish_tee(g,x,fig,name,fabric='jersey',cuffs=None,color=None,extra_parts=None,lining=True):
    rig=makaglb.load_rig(fig); P,off,sim=g['P'],g['off'],g['sim']; fld=field(fig); rings=band_rings(g); keep=np.ones(len(x)); keep[np.concatenate([r.ravel() for r in rings])]=0; x=x.astype(float); seams=seam_lines(g); keep[np.concatenate(seams)]=0; x=ring_smooth(x,rings,6); x=line_smooth(x,seams,30); x=smooth(x,g['adj'],4,.45,keep); x=calm(x,g['adj'],keep); x=line_smooth(x,seams,12); x=ring_smooth(x,rings,2)
    # hard guarantee: every garment point sits outside the real body
    from scipy.ndimage import map_coordinates as mc
    full,lo,h=fld[3],fld[1],fld[2]; gr=np.stack(np.gradient(nd.gaussian_filter(full,1.),h),-1)
    for _ in range(25):
        q=((x-lo)/h).T; d=mc(full,q,order=1,mode='nearest'); n=np.stack([mc(gr[...,k],q,order=1,mode='nearest') for k in range(3)],1); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); b=d<.0030; x[b]+=n[b]*(.0032-d[b])[:,None]
    ns0=sim.max()+1; Fc=g['Fs'][:len(g['F'])]; NS=vnorm(x,Fc); NS=smooth(NS,g['adj'][:len(x),:len(x)],1,.3); NS/=np.maximum(np.linalg.norm(NS,axis=1,keepdims=True),1e-9)
    at=Atlas(); T=.0026; shapes={}; sp=g['spec']; hr,hd=sp['hemr']; hb=hr*hd; nr_,ndd=sp['neckr']
    for k,p in P.items(): a,b=p.P.min(0),p.P.max(0); at.put(k,(a[0]-.003,a[1]-.003,b[0]+.003,b[1]+.003),1500.)
    strips={}
    for k,p in P.items():
        for b in p.bands:
            R=p.rows[b]; u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p.P[R[0]],axis=0),axis=1))]; u-=u[-1]/2; L=u[-1]*2; wd=(len(R)-1)*p.bands[b][1]; strips[(k,b)]=(u,L,wd); at.put((k,b),(-L/2-.001,-(.0062 if b=='hem' else .0005),L/2+.001,wd+.0005),3000. if L<.67 and k in('front','back') else 2050.)
    cl=Part('cloth'); rb=Part('rib'); li=Part('lining'); ribs=g.get('ribs',{}); ribsu={}
    for nme,r in ribs.items(): L=r['len'].sum(); ribsu[nme]=np.r_[0,np.cumsum(r['len'])]; at.put(nme,(-.001,-.0025,L+.001,r['width']+.0035),3000. if L<.67 else 2050.)
    at.pack()
    if 'color' not in g: pass
    for k,p in P.items():
        s=sim[off[k]:off[k]+len(p.P)]; Nn=NS[s]; X=x[s]; m=p.tag=='main'; vs=np.unique(p.F[m]); mp=np.full(len(p.P),-1); mp[vs]=np.arange(len(vs)); o0=np.array(list(P).index(k))*.37
        cl.add(X[vs],Nn[vs],p.P[vs]+o0,at.uv(k,p.P[vs]),mp[p.F[m]],s[vs])
        for b in p.bands:
            R=p.rows[b]; u,L,wd=strips[(k,b)]; mm=len(u); dr=p.bands[b][1]; f=p.F[p.tag==b]; vs=R.ravel(); mp=np.full(len(p.P),-1); mp[vs]=np.arange(len(vs)); lift=np.zeros(R.shape); 
            if b=='hem': lift[0]=.0004;lift[1]=.0004
            up=(X[R[1]]-X[R[0]]); up/=np.linalg.norm(up,axis=1,keepdims=True); XX=X[R]+Nn[R]*lift[...,None]; NN=Nn[R].copy(); UU=at.uv((k,b),np.c_[np.tile(u,len(R)),np.repeat(np.arange(len(R))*dr,mm)])
            if b=='hem': NN[0]=Nn[R[0]]*.9-up*.45
            cl.add(XX.reshape(-1,3),NN.reshape(-1,3),p.P[vs]+o0,UU,mp[f],s[vs])
            if b=='hem': # folded edge and the 2 cm turn-up inside
                nn=Nn[R[0]]; c=X[R[0]]; prof=[(c+nn*.0004,nn*.9-up*.45),(c-nn*.0001-up*.0010,nn*.45-up),(c-nn*(T-.0006)-up*.0010,-nn*.45-up),(c-nn*T,-nn*.9-up*.45)]+[(X[R[j]]-Nn[R[j]]*T,-Nn[R[j]]) for j in range(1,len(R)-1)]; j=len(R)-2; fr_=min(1,(.022-j*dr)/dr); q=X[R[j]]*(1-fr_)+X[R[j+1]]*fr_; prof+=[(q-Nn[R[j]]*T,-Nn[R[j]]+up*.6),(q-Nn[R[j]]*.0006,-Nn[R[j]]*.2+up)]
                a=len(prof); VV=np.vstack([q[0] for q in prof]);NN=np.vstack([q[1] for q in prof]); vv=np.r_[0,.0008,.0016,.0024,np.linspace(.0030,.0060,a-4)]; UU=at.uv((k,b),np.c_[np.tile(u,a),np.repeat(-vv,mm)]); I=np.arange(a*mm).reshape(a,mm); A_,B_,C_,D_=I[:-1,:-1].ravel(),I[:-1,1:].ravel(),I[1:,:-1].ravel(),I[1:,1:].ravel(); cl.add(VV,NN,np.tile(p.P[R[0]],(a,1))+o0+np.c_[np.zeros(a*mm),np.repeat(-vv*4,mm)],UU,np.r_[np.c_[A_,C_,D_],np.c_[A_,D_,B_]],np.tile(s[R[0]],a))
        # inside faces where one can look in
        if lining:
            y=p.P[:,1]; 
            if k in('front','back'): top=p.P[p.seg['neck'],1]; ok=(y>hb*.6)&(y<.11)|(np.linalg.norm(p.P-[0,top.max()],axis=1)<(.19 if k=='back' else .15))|(y>p.P[p.seg['shR'],1].min()-.03)&(np.abs(p.P[:,0])<sp['Xn']+.07)
            else: ok=(y>hb*.6)&(y<.15)
            f=p.F[ok[p.F].all(1)]; vs=np.unique(f); mp=np.full(len(p.P),-1); mp[vs]=np.arange(len(vs)); li.add(X[vs]-Nn[vs]*.0011,-Nn[vs],p.P[vs]+o0,at.uv(k,p.P[vs]),mp[f][:,::-1],s[vs])
    for nme,r in ribs.items():
        ids=r['ids']; J,M=ids.shape; Xr=x[ids]; w=r['width']; u=ribsu[nme]; cyc=np.arange(M+1)%M
        fr=vnorm(x,r['F']); Nr=fr[ids]; Nr=(np.roll(Nr,1,1)+Nr*2+np.roll(Nr,-1,1)); Nr/=np.linalg.norm(Nr,axis=2,keepdims=True); t=.0034; dn=Xr[0]-Xr[1]; dn/=np.linalg.norm(dn,axis=1,keepdims=True); up=Xr[-1]-Xr[-2]; up/=np.linalg.norm(up,axis=1,keepdims=True); N0=NS[ids[0]]
        lv=dn if nme=='collar_' else low_dir(g,x,nme); Nm=N0+Nr[0]; Nm/=np.linalg.norm(Nm,axis=1,keepdims=True); prof=[(Xr[0]+lv*.0018+N0*.0001,N0*.8+lv*.6,-.0018),(Xr[0]+lv*.0010+N0*.0012,N0+lv*.3,-.0008),(Xr[0]-lv*.0006+Nm*.0017,Nm,.0004)]+[(Xr[j]+Nr[j]*t/2,Nr[j],w*j/(J-1)) for j in range(1,J-1)]+[(Xr[-1]+Nr[-1]*t/2-up*.0014,Nr[-1],w-.0012),(Xr[-1]+Nr[-1]*t*.36,Nr[-1]*.75+up*.65,w),(Xr[-1]+up*.0005,up,w+.0010),(Xr[-1]-Nr[-1]*t*.36,-Nr[-1]*.75+up*.65,w+.0019),(Xr[-1]-Nr[-1]*t/2-up*.0014,-Nr[-1],w+.0024)]+[(Xr[j]-Nr[j]*t/2,-Nr[j],w+.0024+.0003*(J-1-j)) for j in range(J-2,-1,-1)]
        a=len(prof); VV=np.vstack([q[0][cyc] for q in prof]);NN=np.vstack([q[1][cyc] for q in prof]); vv=np.array([q[2] for q in prof]); real=np.r_[0,np.cumsum([np.linalg.norm(prof[j+1][0]-prof[j][0],axis=1).mean() for j in range(a-1)])]; I=np.arange(a*(M+1)).reshape(a,M+1); A_,B_,C_,D_=I[:-1,:-1].ravel(),I[:-1,1:].ravel(),I[1:,:-1].ravel(),I[1:,1:].ravel(); f=np.r_[np.c_[A_,D_,B_],np.c_[A_,C_,D_]]
        rb.add(VV,NN,np.c_[np.tile(u,a),np.repeat(real,M+1)],at.uv(nme,np.c_[np.tile(u,a),np.repeat(vv,M+1)]),f,np.tile(ids[0][cyc],a))
    if 'collar' in ribs: # neck tape over the back seam, inside
        r=ribs['collar']; ids=r['ids']; nF=len(P['front'].seg['neck'])-1; back=np.r_[np.arange(nF,ids.shape[1]),0]; pb=P['back']; row=sim[off['back']+pb.rows['neck']]; j=np.arange(len(back)); lowr=x[row[1]]; seam=x[row[0]]; hi_=x[ids[1][back]]; n0=NS[row[0]]; n1=NS[row[1]]; upv=hi_-seam; upv/=np.linalg.norm(upv,axis=1,keepdims=True); lv=lowr-seam; lv/=np.linalg.norm(lv,axis=1,keepdims=True)
        prof=[(seam+lv*.0062-n1*.0012,-n1+lv*.9),(seam+lv*.0058-n1*.0024,-n1),(seam-n0*.0032,-n0),(seam+upv*.0050-n0*.0034,-n0),(seam+upv*.0054-n0*.0018,-n0+upv*.9)]; a=len(prof); M=len(back)-1; u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(seam,axis=0),axis=1))]; I=np.arange(a*(M+1)).reshape(a,M+1); A_,B_,C_,D_=I[:-1,:-1].ravel(),I[:-1,1:].ravel(),I[1:,:-1].ravel(),I[1:,1:].ravel()
        VV=np.vstack([q[0] for q in prof]); NN=np.vstack([q[1] for q in prof]); f=np.r_[np.c_[A_,D_,B_],np.c_[A_,C_,D_]]; e=np.cross(VV[f[:,1]]-VV[f[:,0]],VV[f[:,2]]-VV[f[:,0]]); 
        if (e*NN[f[:,0]]).sum()<0: f=f[:,::-1]
        li.add(VV,NN,np.c_[np.tile(u,a),np.repeat([0,.0005,.006,.011,.0115],M+1)],np.tile(at.uv('back',[[0,.3]]),(len(VV),1)),f,np.tile(row[0],a))
    parts=[cl.out(),rb.out(),li.out()] if ribs else [cl.out(),li.out()]
    if extra_parts: parts+=extra_parts(g,x,NS,at,rig)
    # ---- maps
    for k,p in P.items():
        segs={n_:p.P[I] for n_,I in p.seg.items() if n_ not in('hem','neck')}; sd=abs(hash(k))%97
        def f(X,Y,den,segs=segs,seed=list(P).index(k)):
            h=np.zeros(X.shape);t=np.ones(X.shape)
            for i,(n_,Q) in enumerate(segs.items()):
                d=segdist(Q,X,Y,den); ridge=n_.startswith(('arm','sh','cap')); u=X*.6+Y; seam=np.exp(-(d/.0013)**2); h+=-.0007*seam+(.00022/(1+np.exp((d-.0075)/.0007)) if ridge else 0)+.00016*np.exp(-(d/.010)**2)*(noise1(u,.0075,seed*9+i)+.8*noise1(u,.019,seed*9+i+50)); t*=1-.30*np.exp(-(d/.0011)**2)-.05*np.exp(-(d/.006)**2)
            r=np.random.default_rng(seed); z=nd.gaussian_filter(r.normal(size=X.shape),.008*den)*.008*den*3.5; z2=nd.gaussian_filter(r.normal(size=X.shape),.022*den)*.022*den*3.5; h+=z*.000035+z2*.00012
            return h,t
        shapes[k]=f
        for b in p.bands:
            if b=='hem':
                def f(X,Y,den,seed=list(P).index(k)*3+11,L=strips[(k,b)][1]):
                    h=pucker(X,Y,.0175,.00013,.0095,seed); h1,t1=stitches(X,Y,.0150); h2,t2=stitches(X,Y,.0205,phase=.35); thick=.00035/(1+np.exp((Y-.0215)/.0006)); tt=1-.07*np.exp(-((Y-.0225)/.0013)**2)-.10*np.exp(-(Y/.0010)**2); e=np.exp(-((np.abs(X)-L/2)/.0011)**2); h=h-.0006*e; tt=tt*(1-.28*e); return h+h1+h2+thick+.00012*np.exp(-((Y-.0178)/.0016)**2),t1*t2*tt*(1+np.clip(pucker(X,Y,.0175,.02,.0095,seed),-.035,.02))
            else:
                def f(X,Y,den,seed=list(P).index(k)*3+31,L=strips[(k,b)][1]):
                    h=pucker(X,Y,.004,.00012,.008,seed); h1,t1=stitches(X,Y,.0022); h2,t2=stitches(X,Y,.0078,phase=.4); e=np.exp(-((np.abs(X)-L/2)/.0011)**2); h=h-.0006*e; t1=t1*(1-.28*e); return h+h1+h2-.0004*np.exp(-(Y/.0009)**2),t1*t2*(1-.16*np.exp(-(Y/.0010)**2))*(1+np.clip(pucker(X,Y,.004,.018,.008,seed),-.03,.02))
            shapes[(k,b)]=f
    for nme in ribs:
        def f(X,Y,den): h=pucker(X,Y,0,.00010,.006,77)-.0003*np.exp(-((Y+.0004)/.0009)**2); return h,1-.14*np.exp(-((Y+.0006)/.0010)**2)-.05*np.exp(-(Y/.004)**2)
        shapes[nme]=f
    if g.get('shapes'): shapes.update(g['shapes'](at,shapes))
    sz=maps(at,shapes,None,f'{name}-{fig}')
    # ---- weights on solver vertices, smoothed over the cloth so panels move as one
    kind=np.zeros(len(x),int); 
    for k in('slR','slL'):
        s=sim[off[k]:off[k]+len(P[k].P)]; kind[s]=1
    for nme,r in ribs.items():
        if nme.startswith('cuff'): kind[r['ids'][1:]]=1
    W=skin(x,rig,kind,sp.get('cuff',False)); A=g['adj']; D=1/np.maximum(np.asarray(A.sum(1)).ravel(),1)
    for _ in range(40): W=.5*W+.5*(A@W)*D[:,None]
    J,w=topJ(W); ao(parts,rig)
    for p in parts:
        if 'J' not in p: p['J'],p['W']=J[p['S']],w[p['S']]
    size=makaglb.write(OUT+f'{name}-{fig}.glb',parts,rig); mp_={'detail':f'{name}-{fig}-detail.webp','nrm':f'{name}-{fig}-nrm.webp'}
    js={'parts':{'cloth':dict(fabric=fabric,tint=True,rough=.92,sheen=.3,maps=mp_),'rib':dict(fabric='rib',tint=True,rough=.92,sheen=.3,maps=mp_),'lining':dict(fabric=fabric,tint=True,rough=.95,sheen=.2,maps={})},'covers':{'body':[['torso']]},'notes':'v2 tees: pattern-drafted from the CLO file; UV0 metres on the pattern, hems and neckline have their own sharper strips in UV1'}
    if not ribs: js['parts'].pop('rib')
    if g.get('json'): g['json'](js,mp_)
    json.dump(js,open(OUT+f'{name}-{fig}.json','w'),indent=1)
    fl=[mc(full,((p['V']-lo)/h).T,order=1,mode='nearest') for p in parts]; print(name,fig,'%.2f MB'%(size/1e6),'tris',sum(len(p['F']) for p in parts),{p['name']:len(p['F']) for p in parts},'maps kB',sz,'min body gap mm',[round(float(a.min())*1000,1) for a in fl],'verts<1.5mm',[int((a<.0015).sum()) for a in fl]); return parts,x
