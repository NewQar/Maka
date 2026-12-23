"""Turn a fitted full-detail garment into the web asset: UV sheets, painted seams and stitches, soft shadow, skin weights, decimation, GLB + JSON."""
import numpy as np,json,os,cv2,sys
from core import *
import makaglb
from scipy.sparse.csgraph import connected_components as cc
OUT='/home/claude/maka/public/models/v2/'
def islands(FV,FT):
    """islands of the UV layout: triangles joined by an edge that has the same UVs on both sides"""
    k=FV.astype(np.int64)*(FT.max()+1)+FT; u,ix=np.unique(k,return_inverse=True); ix=ix.reshape(-1,3); E=np.vstack([ix[:,[0,1]],ix[:,[1,2]]]); n,l=cc(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),(len(u),)*2),False); return l[ix[:,0]],ix,(u//(FT.max()+1)).astype(int),(u%(FT.max()+1)).astype(int)
def tri_area(P): return np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1)/2
def uv_area(t): a,b=t[:,1]-t[:,0],t[:,2]-t[:,0]; return (a[:,0]*b[:,1]-a[:,1]*b[:,0])/2
def pack(sz,pad=.006):
    """boxes (w,h) in metres -> positions, side length of the square sheet. Shelf search over a few sheet widths."""
    best=None; tot=sum((w+pad)*(h+pad) for w,h in sz); o=sorted(range(len(sz)),key=lambda i:-sz[i][1])
    for q in np.linspace(1.0,1.6,25):
        S=(tot**.5)*q; sky=[(0.,0.,S)]; pos={}; ok=True
        for i in o:
            w,h=sz[i][0]+pad,sz[i][1]+pad; c=None
            for a in range(len(sky)):
                x=sky[a][0]; 
                if x+w>S+1e-9: continue
                y=0;b=a;r=w
                while r>1e-9 and b<len(sky): y=max(y,sky[b][1]); r-=sky[b][2]; b+=1
                if y+h<=S+1e-9 and (c is None or (y+h,x)<c[:2]): c=(y+h,x,y)
            if c is None: ok=False; break
            _,x,y=c; pos[i]=(x+pad/2,y+pad/2); ns=[]
            for (sx,sy,sw) in sky:
                if sx+sw<=x+1e-9 or sx>=x+w-1e-9: ns.append((sx,sy,sw)); continue
                if sx<x: ns.append((sx,sy,x-sx))
                if sx+sw>x+w: ns.append((x+w,sy,sx+sw-x-w))
            ns.append((x,y+h,w)); sky=sorted(ns)
        if ok and (best is None or S<best[1]): best=(pos,S)
    return best
class Sheet:
    """everything about the UV layout of one garment (same for both figures)"""
    def __init__(s,V,FV,FT,T,rot=(),tag=None,res=2048):
        s.FV,s.FT=FV,FT; s.isl,s.cx,s.cv,s.ct=islands(FV,FT); s.n=s.isl.max()+1; P=V[FV]; a=tri_area(P); t=T[FT]; ua=uv_area(t); s.area=np.bincount(s.isl,a,s.n); sc=np.sqrt(np.bincount(s.isl,abs(ua),s.n)/np.maximum(s.area,1e-12)); s.flip=np.bincount(s.isl,ua,s.n)<0
        ci=np.zeros(len(s.cv),int); ci[s.cx.ravel()]=np.repeat(s.isl,3); s.ci=ci; U=T[s.ct]/sc[ci][:,None]; lo=np.full((s.n,2),1e9); hi=-lo
        np.minimum.at(lo,ci,U); np.maximum.at(hi,ci,U); s.U0=U; s.lo,s.hi=lo,hi; s.res=res; L=U-lo[ci]; wh=hi-lo; 
        for i in rot: m=ci==i; L[m]=np.c_[L[m][:,1],wh[i,0]-L[m][:,0]]; wh[i]=wh[i][::-1]
        pos,S=pack([tuple(x) for x in wh]); s.S=S; s.off=np.array([pos[i] for i in range(s.n)]); s.M=L+s.off[ci]; s.UV1=np.c_[s.M[:,0]/S,1-s.M[:,1]/S]   # v down
        s.cen=np.stack([np.bincount(s.isl,P.mean(1)[:,k]*a,s.n)/np.maximum(s.area,1e-12) for k in range(3)],1); s.tag=tag
    def table(s):
        for i in np.argsort(-s.area): print(i,'area %.3f'%s.area[i],'size',(s.hi-s.lo)[i].round(3),'cen',s.cen[i].round(2),'flip' if s.flip[i] else '')
    def borders(s,step=.0006,seam=.004):
        """sample points along every island border: position on the sheet, running length, island, the island on the other side (-1 = open edge)"""
        E=np.vstack([s.cx[:,[0,1]],s.cx[:,[1,2]],s.cx[:,[2,0]]]); ti=np.tile(np.arange(len(s.cx)),3); k=np.sort(E,1); _,ix,ct=np.unique(k,axis=0,return_inverse=True,return_counts=True); b=ct[ix.ravel()]==1; E=E[b]; I=s.isl[ti[b]]
        return E,I
def borderinfo(sh,V,seam=.004,step=.0008,norm=None):
    E,I=sh.borders(); mid=(V[sh.cv[E[:,0]]]+V[sh.cv[E[:,1]]])/2; t=cKDTree(mid); d,j=t.query(mid,k=min(12,len(mid))); other=np.full(len(E),-1); od=np.full(len(E),9.)
    for c in range(d.shape[1]-1,-1,-1):
        ok=(I[j[:,c]]!=I)&(d[:,c]<seam); other[ok]=I[j[ok,c]]; od[ok]=d[ok,c]
    # self seam (e.g. underarm: same island both sides)
    M=sh.M; mm=(M[E[:,0]]+M[E[:,1]])/2
    for c in range(d.shape[1]-1,0,-1):
        ok=(I[j[:,c]]==I)&(d[:,c]<seam*.8)&(np.linalg.norm(mm[j[:,c]]-mm,axis=1)>.02)&(other<0); other[ok]=I[ok]
    # running length along each border chain
    nx={}; 
    for q,(a,b) in enumerate(E): nx.setdefault(a,[]).append(q)
    run=np.full(len(E),-1.); L=np.linalg.norm(M[E[:,1]]-M[E[:,0]],axis=1)
    for q0 in range(len(E)):
        if run[q0]>=0: continue
        q=q0; r=0.
        while q is not None and run[q]<0:
            run[q]=r; r+=L[q]; c=[z for z in nx.get(E[q,1],[]) if run[z]<0]; q=c[0] if c else None
    # samples
    n=np.maximum(np.ceil(L/step).astype(int),1); q=np.repeat(np.arange(len(E)),n); f=(np.arange(len(q))-np.repeat(np.r_[0,np.cumsum(n)[:-1]],n)+.5)/n[q]
    X=M[E[q,0]]*(1-f)[:,None]+M[E[q,1]]*f[:,None]; T=(M[E[q,1]]-M[E[q,0]])/L[q][:,None]; return dict(X=X,s=run[q]+f*L[q],I=I[q],O=other[q],T=T,P=V[sh.cv[E[q,0]]]*(1-f)[:,None]+V[sh.cv[E[q,1]]]*f[:,None])
class Paint:
    """height (metres) and shade layers on the sheet"""
    def __init__(s,sh,res=2048):
        s.sh=sh; s.res=res; s.px=sh.S/res; s.H=np.zeros((res,res),np.float32); s.D=np.ones((res,res),np.float32); s.mask=np.full((res,res),-1,np.int32); q=np.c_[sh.UV1[:,0],sh.UV1[:,1]]*res
        for i in range(sh.n):
            m=np.zeros((res,res),np.uint8)
            for t in np.round(q[sh.cx[sh.isl==i]]*16-8).astype(np.int32): cv2.fillConvexPoly(m,t,1,lineType=cv2.LINE_8,shift=4)
            s.mask[m>0]=i
    def near(s,B,sel,R):
        """pixels within R of the chosen border samples, inside the sample's own island -> (rows, cols, dist, sample)"""
        if not sel.any(): return (np.zeros(0,int),)*4
        X=B['X'][sel]; ii=np.flatnonzero(sel); t=cKDTree(X); z=np.zeros((s.res,s.res),np.uint8); c=np.clip((X/s.px),0,s.res-1); z[(s.res-1-c[:,1]).astype(int),c[:,0].astype(int)]=1; r=int(R/s.px)+2; z=cv2.dilate(z,np.ones((2*r+1,2*r+1),np.uint8)); y,x=np.nonzero((z>0)&(s.mask>=0)); Q=np.c_[(x+.5)*s.px,sh_v(s,y)]; d,j=t.query(Q,distance_upper_bound=R); m=np.isfinite(d); y,x,d,j=y[m],x[m],d[m],ii[j[m]]; m=B['I'][j]==s.mask[y,x]; return y[m],x[m],d[m],j[m]
    def line(s,dist,at,w): a=s.px*.75; return np.clip((w/2+a-abs(dist-at))/(2*a),0,1)*min(1,w/(s.px*.9)+.15)
    def seam(s,B,sel,groove=.0008,gw=.002,shade=.18,roll=0.,rollw=.006,pucker=0.,pw=.012,period=.011,seed=0):
        y,x,d,j=s.near(B,sel,max(.02,pw*2,rollw*2)); rng=np.random.RandomState(seed); 
        s.H[y,x]-=groove*np.exp(-(d/gw)**2); s.D[y,x]*=1-shade*np.exp(-(d/(gw*1.1))**2)
        if roll: s.H[y,x]+=roll*np.sin(np.clip(d/rollw,0,1)*np.pi)
        if pucker:
            u=B['s'][j]; k=np.arange(0,np.ceil(B['s'].max()/period)+3); ph=rng.uniform(-.35,.35,len(k)); am=rng.uniform(.2,1,len(k)); i=np.floor(u/period).astype(int); w=np.zeros_like(u)
            for o in(-1,0,1): z=np.clip(i+o,0,len(k)-1); c=(z+.5+ph[z])*period; w+=am[z]*np.exp(-((u-c)/(period*.33))**2)
            e=np.exp(-(d/pw)**1.5)*np.clip(d/.0015,0,1); s.H[y,x]+=pucker*(w-.5)*e; s.D[y,x]*=1-np.clip((.5-w)*.10*pucker/.0004,-.02,.12)*e
    def stitch(s,B,sel,at,length=.0032,gap=.28,w=.0007,h=.0005,shade=.34,bed=.0002,jit=.0002,thread=None):
        y,x,d,j=s.near(B,sel,at+.004); u=B['s'][j]; dd=d+jit*np.sin(u*37.)*.6; l=s.line(dd,at,w); f=(u/length)%1; a=s.px/length; da=np.clip(np.minimum(f-gap/2,1-gap/2-f)/a+.5,0,1); s.H[y,x]+=h*l*da-bed*np.exp(-((dd-at)/(w*1.6))**2); s.D[y,x]*=1-shade*(l*da if thread is None else l*(1-da)*.7+.35*np.exp(-((dd-at)/(w*1.4))**2)*(1-l))
        if thread is not None: m=l*da>.02; s.T_=getattr(s,'T_',np.zeros((s.res,s.res),np.float32)); s.T_[y[m],x[m]]=np.maximum(s.T_[y[m],x[m]],(l*da)[m])
    def ribs(s,isl,axis=0,period=.0052,h=.0005,shade=.16,vary=.0):
        """vertical ribs across an island; axis = sheet axis that goes round the body"""
        y,x=np.nonzero(s.mask==isl); u=(x+.5)*s.px if axis==0 else sh_v(s,y); c=np.cos(2*np.pi*u/period); q=np.sign(c)*abs(c)**.6; s.H[y,x]+=h*q; s.D[y,x]*=1-shade*np.clip(-q,0,1)
    def noise(s,h,scale,seed=0,shade=0.):
        n=np.random.RandomState(seed).randn(s.res//2,s.res//2).astype(np.float32); n=cv2.GaussianBlur(n,(0,0),max(scale/s.px/2,.6)); n/=n.std(); n=cv2.resize(n,(s.res,s.res),interpolation=cv2.INTER_CUBIC); s.H+=h*n; s.D*=1-shade*n
    def save(s,name,strength=1.,dq=80,nq=82,nres=None,dres=None):
        m=(s.mask>=0).astype(np.uint8); H=s.H; ix=cv2.distanceTransformWithLabels(1-m,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; yy,xx=np.nonzero(m); lut=np.zeros(ix.max()+1,int); lut[ix[yy,xx]]=np.arange(len(yy)); k=lut[ix]; H=H[yy[k],xx[k]]; D=s.D[yy[k],xx[k]]
        gx=np.gradient(H,axis=1)/s.px*strength; gy=np.gradient(H,axis=0)/s.px*strength; N=np.stack([-gx,gy,np.ones_like(H)],-1); N/=np.linalg.norm(N,axis=2,keepdims=True); im=np.round((N*.5+.5)*255).astype(np.uint8)[...,::-1]; Di=np.round(np.clip(D,0,1)*255).astype(np.uint8)
        if nres: im=cv2.resize(im,(nres,nres),interpolation=cv2.INTER_AREA)
        if dres: Di=cv2.resize(Di,(dres,dres),interpolation=cv2.INTER_AREA)
        cv2.imwrite(OUT+name+'-nrm.webp',im,[cv2.IMWRITE_WEBP_QUALITY,nq]); cv2.imwrite(OUT+name+'-detail.webp',Di,[cv2.IMWRITE_WEBP_QUALITY,dq]); print(name,'px %.2fmm'%(s.px*1e3),*(f'{f} {os.path.getsize(OUT+name+f)//1024}K' for f in('-nrm.webp','-detail.webp')))
def sh_v(s,y): return (s.res-1-y+.5)*s.px
# ------------------------------------------------------------------ geometry
def simplify(P,N,F,target,lock=None,uv=None,err=.004):
    """subset of the original vertices, so UVs, normals and weights stay exact"""
    import meshoptimizer as mo,ctypes as C,meshoptimizer.simplifier as ms
    u,fl,z=C.POINTER(C.c_uint),C.POINTER(C.c_float),C.c_size_t; f=ms.lib.meshopt_simplifyWithAttributes; f.argtypes=[u,u,z,fl,z,z,fl,z,fl,z,C.POINTER(C.c_ubyte),z,C.c_float,C.c_uint,fl]; f.restype=z
    a=[N.astype(np.float32)*1.]; w=[.35]*3
    if uv is not None: a.append((uv*4).astype(np.float32)); w+=[.5,.5]
    a=np.ascontiguousarray(np.hstack(a),np.float32); out=np.zeros(F.size,np.uint32)
    n=mo.simplify_with_attributes(out,np.ascontiguousarray(F.ravel(),np.uint32),np.ascontiguousarray(P,np.float32),a,np.array(w,np.float32),target_index_count=int(target)*3,target_error=err,vertex_lock=None if lock is None else lock.astype(np.uint8))
    return out[:n].reshape(-1,3).astype(int),0.
def compact(F,*A): u,i=np.unique(F,return_inverse=True); return i.reshape(-1,3),[None if a is None else a[u] for a in A]
def ao(P,N,occV,occF,n=64,dist=.25,eps=.0012,seed=0,both=False):
    """cosine-weighted open-sky fraction per vertex, with falloff"""
    from embreex import rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
    sc=rs.EmbreeScene(); TriangleMesh(sc,occV[occF].astype(np.float32)); a=np.zeros(len(P)); g=(np.sqrt(5)-1)/2
    t1=np.cross(N,np.where(abs(N[:,[0]])<.9,[[1.,0,0]],[[0,1.,0]])); t1/=np.maximum(np.linalg.norm(t1,axis=1,keepdims=True),1e-9); t2=np.cross(N,t1); rot=np.random.RandomState(seed).uniform(0,2*np.pi,len(P))
    for k in range(n):
        r=np.sqrt((k+.5)/n); ph=2*np.pi*k*g+rot; d=(r*np.cos(ph))[:,None]*t1+(r*np.sin(ph))[:,None]*t2+np.sqrt(1-r*r)*N; q=sc.run((P+N*eps).astype(np.float32),d.astype(np.float32),query='DISTANCE'); a+=np.clip(np.where(q>1e8,1,q/dist),0,1)**.7
    return a/n
def bodyweights(net,x,fig,sleeve,it=20,chest=None,drop=('thigh','shin','foot')):
    r=load_rig(fig); nm=[str(n) for n in r['names']]; ix={n:i for i,n in enumerate(nm)}; B=np.zeros((len(r['V']),19)); np.add.at(B,(np.arange(len(B))[:,None],r['J']),r['W'])
    for i,n in enumerate(nm):
        if n[:-1] in drop: B[:,ix['hips']]+=B[:,i]; B[:,i]=0
        if n[:-1]=='hand': B[:,ix['fore'+n[-1]]]+=B[:,i]; B[:,i]=0
        if n=='head': B[:,ix['neck']]+=B[:,i]; B[:,i]=0
    arm=np.zeros(len(B)); 
    for n in('upperR','foreR','upperL','foreL'): arm+=B[:,ix[n]]
    tA=cKDTree(r['V'][arm>.5]); wA=B[arm>.5]; tB=cKDTree(r['V'][arm<=.6]); wB=B[arm<=.6]; out=np.zeros((len(x),19))
    for t,w,f in((tA,wA,sleeve),(tB,wB,1-sleeve)): d,j=t.query(x,k=8); q=1/np.maximum(d,.004)**2; q/=q.sum(1,keepdims=True); out+=f[:,None]*np.einsum('nk,nkj->nj',q,w[j])
    if chest is not None: out=out*(1-chest[:,None]); out[:,ix['chest']]+=chest
    out=net.lap(out,it); return out/out.sum(1,keepdims=True)
def top4(W_): j=np.argsort(-W_,1)[:,:4]; w=np.take_along_axis(W_,j,1); w=w/w.sum(1,keepdims=True); w[w<.004]=0; return j,w/w.sum(1,keepdims=True)
def tube(C,r,k=10,up=None,cap=True,vscale=1.):
    """round cord along centre points C -> P,N,F,UV(metres)"""
    T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); n=np.cross(T[0],[0,0,1.]); 
    if np.linalg.norm(n)<.1: n=np.cross(T[0],[1.,0,0])
    n/=np.linalg.norm(n); P=[];N=[];U=[]; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; r=np.broadcast_to(r,len(C)); th=np.linspace(0,2*np.pi,k+1)
    for i in range(len(C)):
        n=n-(n@T[i])*T[i]; n/=np.linalg.norm(n); b=np.cross(T[i],n); d=np.cos(th)[:,None]*n+np.sin(th)[:,None]*b; P.append(C[i]+r[i]*d); N.append(d); U.append(np.c_[th/(2*np.pi)*2*np.pi*max(r.max(),1e-6),np.full(k+1,s[i])])
    m=k+1; F=[]
    for i in range(len(C)-1):
        a=i*m+np.arange(k); F+= [np.c_[a,a+m,a+1],np.c_[a+1,a+m,a+m+1]]
    P,N,U=map(np.vstack,(P,N,U)); F=np.vstack(F)
    if cap:
        for i,sg in((0,-1),(len(C)-1,1)):
            o=len(P); P=np.vstack([P,C[i],P[i*m:i*m+k]]); N=np.vstack([N,np.tile(sg*T[i],(k+1,1))]); U=np.vstack([U,np.zeros((k+1,2))]); q=o+1+np.arange(k); q2=np.roll(q,-1); F=np.vstack([F,np.c_[np.full(k,o),q,q2] if sg>0 else np.c_[np.full(k,o),q2,q]])
    if np.einsum('ij,ij->i',np.cross(P[F[:20,1]]-P[F[:20,0]],P[F[:20,2]]-P[F[:20,0]]),N[F[:20,0]]).sum()<0: F=F[:,::-1]
    return P,N,F,U
def ring(c,n,R,r,a=20,b=8):
    n=n/np.linalg.norm(n); u=np.cross(n,[0,1.,0]); u/=np.linalg.norm(u); v=np.cross(n,u); th=np.linspace(0,2*np.pi,a+1); C=c+R*(np.cos(th)[:,None]*u+np.sin(th)[:,None]*v); D=np.cos(th)[:,None]*u+np.sin(th)[:,None]*v; ph=np.linspace(0,2*np.pi,b+1); N=(np.cos(ph)[None,:,None]*D[:,None]+np.sin(ph)[None,:,None]*n); P=C[:,None]+N*np.array([r,r,r*.7])[None,None,0]; m=b+1; i=np.arange(a)[:,None]*m+np.arange(b)[None]; i=i.ravel(); F=np.vstack([np.c_[i,i+1,i+m],np.c_[i+1,i+m+1,i+m]]); P=P.reshape(-1,3); N=N.reshape(-1,3)
    if np.einsum('ij,ij->i',np.cross(P[F[:20,1]]-P[F[:20,0]],P[F[:20,2]]-P[F[:20,0]]),N[F[:20,0]]).sum()<0: F=F[:,::-1]
    return P,N,F,np.c_[np.repeat(th*R,b+1),np.tile(ph*r,a+1)]
def hang(e,n,L,V,N,r,step=.005,out=.012,side=0.,it=900,stiff=.35):
    """a cord of length L pushed out of the cloth at e, hanging down and resting on the garment V,N"""
    k=int(L/step); t=cKDTree(V); x=np.zeros((k,3)); x[0]=e-n*.002; x[1]=e+n*.004
    for i in range(2,k): x[i]=x[i-1]+step*(np.array([side,-1,.25]) /np.linalg.norm([side,-1,.25]) if i>4 else n*.7+np.array([0,-.7,0]))
    f=x[:2].copy(); v=np.zeros_like(x)
    for q in range(it):
        o=x.copy(); x=x+v*.9; x[:,1]-=.00025
        for _ in range(8):
            for par in(0,1):
                a=np.arange(par,k-1,2); d=x[a+1]-x[a]; l=np.linalg.norm(d,axis=1,keepdims=True); s=.5*(l-step)/l*d; x[a]+=s; x[a+1]-=s
            m=(x[:-2]+x[2:])/2; x[1:-1]+=stiff*.5*(m-x[1:-1]); x[:2]=f
            if _%4==3:
                d,j=t.query(x,k=4); w=1/np.maximum(d,1e-4)**2; w/=w.sum(1,keepdims=True); q_=(V[j]*w[...,None]).sum(1); nn=(N[j]*w[...,None]).sum(1); nn/=np.linalg.norm(nn,axis=1,keepdims=True); h=((x-q_)*nn).sum(1); p=np.clip(r-h,0,.003)*(d[:,0]<.03); p[:3]=0; x+=p[:,None]*nn
        v=x-o
    from scipy.interpolate import make_interp_spline
    return x
def write(name,fig,parts,rig,js):
    ps=[]; T=0
    for p in parts: j,w=top4(p['W']); ps.append(dict(name=p['name'],V=p['V'],F=p['F'],N=p['N'],UV0=p['UV0'],UV1=p.get('UV1'),J=j,W=w,AO=p['AO'])); T+=len(p['F']); print('  part',p['name'],'verts',len(p['V']),'tris',len(p['F']))
    b=makaglb.write(OUT+f'{name}-{fig}.glb',ps,rig); json.dump(js,open(OUT+f'{name}-{fig}.json','w'),indent=1); print(name,fig,'tris',T,'%.2f MB'%(b/1e6))
def open_loops(V,F,seam=.006,minlen=.12):
    """chains of border edges with no cloth next to them (hem, cuff ends)"""
    e=np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); _,ix,ct=np.unique(np.sort(e,1),axis=0,return_inverse=True,return_counts=True); b=e[ct[ix.ravel()]==1]; nx={a:c for a,c in b}; used=set(); L=[]
    for a in list(nx):
        if a in used: continue
        l=[a]; used.add(a)
        while nx.get(l[-1]) is not None and nx[l[-1]] not in used: l.append(nx[l[-1]]); used.add(l[-1])
        l=np.array(l); 
        if np.linalg.norm(np.diff(V[l],axis=0),axis=1).sum()>minlen: L.append((l,nx.get(l[-1])==l[0]))
    return L
def fold(V,N,F,loop,closed,t=.0028,depth=.022,rows=None):
    """turn a bare edge into a folded one: round nose, then an inner layer running back up. Returns new V,N,F blocks to append; rows are copies so shading stays right"""
    p=V[loop]; n=N[loop]; a=np.roll(p,-1,0)-np.roll(p,1,0) if closed else np.gradient(p,axis=0); a/=np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-9); up=np.cross(n,a); up/=np.maximum(np.linalg.norm(up,axis=1,keepdims=True),1e-9)   # points into the cloth
    if closed:
        for _ in range(6): n=.5*n+.25*(np.roll(n,1,0)+np.roll(n,-1,0)); up=.5*up+.25*(np.roll(up,1,0)+np.roll(up,-1,0))
        n/=np.linalg.norm(n,axis=1,keepdims=True); up/=np.linalg.norm(up,axis=1,keepdims=True)
    R=[(p,n)]; 
    for th in(35,75,110,150,180): th=np.radians(th); R.append((p-n*t/2*(1-np.cos(th))-up*t/2*np.sin(th),n*np.cos(th)-up*np.sin(th)))
    for q in(.35,1.): R.append((p-n*t+up*depth*q,-n))
    m=len(loop); PV=np.vstack([r[0] for r in R]); PN=np.vstack([r[1] for r in R]); PN/=np.maximum(np.linalg.norm(PN,axis=1,keepdims=True),1e-9); Fs=[]
    for r in range(len(R)-1):
        i=np.arange(m if closed else m-1); j=(i+1)%m; a_,b_,c_,d_=r*m+i,r*m+j,(r+1)*m+i,(r+1)*m+j; Fs+=[np.c_[b_,a_,c_],np.c_[b_,c_,d_]]
    Fs=np.vstack(Fs); ok=np.einsum('ij,ij->i',np.cross(PV[Fs[:,1]]-PV[Fs[:,0]],PV[Fs[:,2]]-PV[Fs[:,0]]),PN[Fs].sum(1)).sum(); Fs=Fs if ok>0 else Fs[:,::-1]; return PV,PN,Fs,np.tile(loop,len(R)),np.repeat(np.arange(len(R)),m)

def bare(V,F,cv,pick=None,seam=.006,minlen=.12):
    """vertices (corner ids -> bool) on edges that end in the open: hem, cuff ends"""
    m=np.zeros(len(V),bool)
    for l,cl in open_loops(V,F,minlen=minlen):
        if pick is None or pick(V[l]): m[l]=True
    return m[cv]
def foldedges(p,t,depth,flag):
    """fold only the border chains whose vertices carry flag (corner-level bool in p['bare'])"""
    v,fw,ix=weld(p['V'],p['F'],1e-6); n=vnorm(v,fw); first=np.full(len(v),-1); first[ix[::-1]]=np.arange(len(ix))[::-1]; out=dict(p); fl=np.zeros(len(v),bool); np.logical_or.at(fl,ix,p[flag])
    for l,cl in open_loops(v,fw,minlen=.12):
        if fl[l].mean()<.8: continue
        pv,pn,pf,src,row=fold(v,n,fw,l,cl,t,depth); s=first[src]; o=len(out['V']); out['V']=np.vstack([out['V'],pv]); out['N']=np.vstack([out['N'],pn]); out['F']=np.vstack([out['F'],pf+o])
        for k in('UV0','UV1','W'): out[k]=np.vstack([out[k],p[k][s]])
        print('  folded edge, points',len(l),'closed',cl,'at',v[l].mean(0).round(2))
    return out
