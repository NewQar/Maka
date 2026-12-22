# builds every flat piece as g/k-<name>.npz from the source garments
import numpy as np,trimesh,cv2
from scipy.spatial import cKDTree
G='/tmp/cut/g/'
def ld(n): d=np.load(G+n+'.npz'); return [d['V'].copy(),d['F'],d['UV'].copy(),d['M'].copy()]
def sv(n,V,F,UV,M): np.savez(G+'k-'+n,V=V,F=F,UV=UV,M=M); print(n,len(F),V.min(0).round(3),V.max(0).round(3))
ss=lambda a,b,v:(lambda t:t*t*(3-2*t))(np.clip((v-a)/(b-a),0,1))
def arms(V,deg,x0,x1,py):      # let the sleeves hang closer to the body
    V=V.copy()
    for s in(1,-1):
        x=V[:,0]*s; w=ss(x0,x1,x); a=np.radians(deg)*w; dx,dy=x-x0,V[:,1]-py; k=x>x0; X=x0+dx*np.cos(a)+dy*np.sin(a); Y=py-dx*np.sin(a)+dy*np.cos(a); V[k,0]=(X*s)[k]; V[k,1]=Y[k]
    return V
V,F,U,M=ld('tee'); sv('tee',V,F,U,M)
V,F,U,M=ld('tee-classic'); sv('tee-classic',arms(V,14,.15,.28,1.53),F,U,M)
V,F,U,M=ld('hoodie'); hy=1.585; h=V[:,1]>hy; q=ss(hy,hy+.12,V[:,1]); V[:,0]*=1+.22*q; V[h,1]=hy+(V[h,1]-hy)*.36; sv('hoodie',arms(V,20,.17,.33,1.50),F,U/1000,M)
# jacket: fabric grain follows body and sleeve
d=np.load('/tmp/drape/jacket_full.npz'); V,F=d['V'],d['F']; s=np.sign(V[:,0]); a=np.radians(42)*(np.abs(V[:,0])>.235); x=np.abs(V[:,0]); g=np.c_[np.where(np.abs(d['N'][:,0])>.8,V[:,2],0)*0+x*np.cos(a)-(V[:,1])*np.sin(a)*-1*0+0, V[:,1]]
g=np.c_[np.where(a>0,x*np.sin(a)+V[:,1]*np.cos(a)*1.0,V[:,0]),np.where(a>0,x*np.cos(a)-V[:,1]*np.sin(a),V[:,1])]
sv('jacket',arms(V,24,.17,.33,.60),F,g,np.zeros(len(F),int))
V,F,U,M=ld('biker'); sv('biker',arms(V,6,.17,.33,1.55),F,U,M)
P=trimesh.load('/tmp/rig/hoodie-knit_s.glb',force='mesh',process=False); sv('knit',P.vertices,P.faces,np.array(P.visual.uv),np.zeros(len(P.faces),int))
# pants family
V,F,U,M=ld('pants'); V=V*.0125; V[:,2]-=V[:,2].mean(); CR=.70    # crotch height
print('crotch check',[ (y,np.abs(V[np.abs(V[:,1]-y)<.004][:,0]).min().round(3)) for y in(.66,.70,.74,.78,.82)])
def widen(V,k,hip=0):
    V=V.copy(); y=V[:,1]; x=np.abs(V[:,0]); w=1-ss(-.35,1.0,y); c=.105-.0*y; f=1+k*w; low=1-ss(.72,.82,y); X=np.where(low>0,(c+.02*k*w*4+(x-c)*f)*low+x*(1+hip*k)*(1-low),x*(1+hip*k*(1-ss(.9,1.03,y)))); V[:,0]=np.sign(V[:,0])*np.maximum(X,0); V[:,2]*=1+(k*.7)*w; return V
def clip(V,F,U,M,planes):
    out=[]
    for m in np.unique(M):
        f=F[M==m]; u=np.unique(f); r=-np.ones(len(V),int); r[u]=np.arange(len(u)); v,f=V[u],r[f]; T=cKDTree(v); uv=U[u]
        for n,o in planes:
            if len(f)==0: break
            v,f=trimesh.intersections.slice_faces_plane(v,f,np.array(n,float),np.array(o,float))[:2]
        if len(f): out.append((v,f,uv[T.query(v)[1]],np.full(len(f),m)))
    n=0; R=[[],[],[],[]]
    for v,f,u,m in out: R[0].append(v);R[1].append(f+n);R[2].append(u);R[3].append(m);n+=len(v)
    return [np.concatenate(r) for r in R]
def join(*A):
    n=0;R=[[],[],[],[]]
    for v,f,u,m in A: R[0].append(v);R[1].append(f+n);R[2].append(u);R[3].append(m);n+=len(v)
    return [np.concatenate(r) for r in R]
def patch(V,F,U,M,planes,off,front=True):      # a piece of the same cloth sewn on top
    v,f,u,m=clip(V,F[M==0],U,M[M==0],planes); t=trimesh.Trimesh(v,f,process=False); w=trimesh.Trimesh(v,f,process=True,merge_tex=True); w.merge_vertices(merge_tex=True,merge_norm=True)
    nv=w.vertex_normals[cKDTree(w.vertices).query(v)[1]]; k=(t.face_normals[:,2]>-.35) if front else np.ones(len(f),bool); nv=np.where((nv[:,2:]<-.35),-nv,nv); nv=np.where((nv[:,:1]*v[:,:1]<0)&(np.abs(nv[:,2:])<.5),-nv,nv)
    return v+nv*off,f[k],u,m[k]
sv('straight',widen(V,.12),F,U,M)
R=widen(V,.34,.10); kn=[patch(R,F,U,M,[((s,0,0),(s*.012,0,0)),((0,1,0),(0,.27,0)),((0,-1,0),(0,.66,0)),((0,0,1),(0,0,-.03))],.0035) for s in(1,-1)]; sv('relaxed',*join((R,F,U,M),*kn))
W=widen(V,.62,.16); X=[]
for s in(1,-1):
    e=[((s,0,0),(s*.142,0,0)),((0,0,1),(0,0,-.05))]; X+=[patch(W,F,U,M,e+[((0,1,0),(0,.43,0)),((0,-1,0),(0,.63,0))],.008),patch(W,F,U,M,e+[((0,1,0),(0,.585,0)),((0,-1,0),(0,.645,0))],.013)]
sv('cargo',*join((W,F,U,M),*X)); sv('wide',W,F,U,M)
S=widen(V,.42,.10); sv('shorts',*join(clip(S,F,U,M,[((0,1,0),(0,.55,0))]),patch(S,F,U,M,[((0,1,0),(0,.548,0)),((0,-1,0),(0,.578,0)),((0,0,1),(0,0,-.04))],.0022)))
# hats
def grid(fn,nu,nv,m=0,flip=False):
    u,v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij'); p,t=fn(u,v); i=np.arange(nu*nv).reshape(nu,nv); q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); f=np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]]); f=f[:,::-1] if flip else f
    return p.reshape(-1,3),f,t.reshape(-1,2),np.full(len(f),m)
def ball(c,r,sq,m=0): s=trimesh.creation.icosphere(4,r); return s.vertices*[1,sq,1]+c,s.faces,s.vertices[:,[0,2]],np.full(len(s.faces),m)
def ring(c,n,r,w,m=0):
    t=trimesh.creation.torus(r,w); T=trimesh.geometry.align_vectors([0,0,1],n); v=t.vertices@T[:3,:3].T+c; return v,t.faces,v[:,:2],np.full(len(t.faces),m)
def cap(H=.112,flat=0,brim=.074,sq=.70,panels=6):
    A,B=.088,.103; off=np.pi/2+(np.pi/panels if panels==5 else 0)
    def cr(in_=0):
        def f(u,v):
            a=u*2*np.pi; s=v*np.pi/2; r=np.cos(s)**sq; y=H*np.sin(s)**.92; d=np.abs((a-off+np.pi/panels)%(2*np.pi/panels)-np.pi/panels)*r*.095   # distance to nearest seam
            gr=-.0011*np.exp(-(d/.0010)**2)+.0003*np.exp(-((d-.0035)/.0020)**2)-.0004*np.exp(-((d-.0065)/.0006)**2); fr=np.clip(np.sin(a),0,1)**2; e=1-in_*.03; k=1+gr/.095
            return np.stack([A*r*np.cos(a)*e*k,y*e*k+.006*fr*np.sin(s*2),(B*r*np.sin(a)+.008*fr*np.cos(s)**.4*np.sin(s*1.6))*e*k],-1),np.stack([a*.095,s*.12],-1)
        return f
    def br(o):
        def f(u,v):
            a=np.pi*(.5+(u-.5)*.80); L=brim*(np.clip(np.sin((u)*np.pi),0,1)**.55); x0,z0=A*np.cos(a),B*np.sin(a)+.004; x=x0*(1+.10*v*np.sin(u*np.pi)); z=z0+L*v; st=sum(-.0006*np.exp(-((v-c)/.009)**2) for c in np.arange(.16,1,.13)); vv=1-(1-np.clip(v*1.15,0,1))**2; y=.003-(5.6-4.6*flat)*x**2*vv*np.clip(L/brim,0,1)-.20*(1-.75*flat)*(z-z0)+o*(.0032*np.sqrt(np.clip(1-v**8,0,1))+st); return np.stack([x,y,z],-1),np.stack([x,z],-1)
        return f
    E=[grid(cr(),1441,300),grid(cr(1),361,80,1),grid(br(1),500,220),grid(br(-1),200,80),ball([0,H+.001,0],.0085,.5)]
    for i in range(panels):
        a=off+(i+.5)*2*np.pi/panels; s=.93; r=np.cos(s)**sq; c=np.array([A*r*np.cos(a),H*np.sin(s)**.92+.001,B*r*np.sin(a)+.004*max(np.sin(a),0)]); n=c-[0,.02,0]; E.append(ring(c,n/np.linalg.norm(n),.0036,.0011))
    return join(*E)
sv('cap',*cap()); sv('fitted',*cap(.126,.85,.072,.58)); 
def bucket():
    A,B=.09,.103; H=.095
    def pro(v):      # top disc -> side -> brim
        s=v; r=np.where(s<.22,s/.22*.80,np.where(s<.62,.80+(s-.22)/.4*.22,1.02+(s-.62)/.38*.62)); y=np.where(s<.22,H-.0*s,np.where(s<.62,H-(s-.22)/.4*H,-(s-.62)/.38*.052)); return r,y
    def f(in_):
        def g(u,v):
            a=u*2*np.pi; vv=np.linspace(0,1,2000); r,y=pro(vv); k=np.exp(-np.linspace(-3,3,61)**2); k/=k.sum(); P=lambda q:np.convolve(np.pad(q,30,mode='edge'),k,'valid'); r,y=P(r),P(y); rr,yy=np.interp(v,vv,r),np.interp(v,vv,y); st=sum(np.exp(-((v-c)/.0028)**2) for c in np.arange(.67,.99,.045))*-.0007-.0014*np.exp(-((v-.215)/.004)**2)-.0014*np.exp(-((v-.62)/.004)**2); wv=.004*np.sin(a*3+.6)*ss(.62,1,v); e=1-in_*.025
            return np.stack([(A*rr)*np.cos(a)*e,yy+st+wv-in_*.002,(B*rr)*np.sin(a)*e],-1),np.stack([a*.1,v*.25],-1)
        return g
    return join(grid(f(0),1200,700),grid(f(1),300,200,1))
sv('bucket',*bucket())
# shoes
V,F,U,M=ld('shoe'); V=V[:,[2,1,0]]*[-1,1,1]; sv('sneaker',V,F,U,M)
D='/tmp/cut/shoe/Models/MaterialsVariantsShoe/glTF/'; m=cv2.imread(D+'diffuseMidnight.jpg').astype(np.float32)/255; t=cv2.imread(D+'diffuseStreet.jpg').astype(np.float32)/255
sat=m[...,0]-m[...,2]; red=t[...,2]-t[...,0]; mk=np.clip((sat-.08)/.1,0,1); logo=cv2.dilate(((red>.2)).astype(np.uint8),np.ones((31,31)))>0; H,W=mk.shape; ins=np.zeros((H,W),bool); ins[int(.23*H):int(.41*H),int(.25*W):int(.34*W)]=True
gray=t.mean(2); up=np.clip(m[...,0]/.62,.6,1.25)*.72; alb=np.where(mk>.5,up,np.clip(gray,0,.9)); side=logo&~ins; mk=np.where(side,1,mk); alb=np.where(side,.70,alb); alb=np.where(ins&(gray<.6),.06,alb); mk=np.where(ins,0,mk) 
cv2.imwrite('/tmp/cut/tx/shoe-a.png',(np.clip(alb,0,1)*255).astype(np.uint8)); cv2.imwrite('/tmp/cut/tx/shoe-m.png',(mk*255).astype(np.uint8))
# leather and knit
b=cv2.imread('/tmp/new/a/2048/V1_Leather_Full_Grain_Leather_FRONT_3155.003_BaseColor.1001.png')[...,:3].astype(np.float32)/255; l=b**2.2; r=np.clip(((l[...,2]-l[...,:2].max(2))/np.maximum(l[...,2],.004)-.35)/.4,0,1)*np.clip((l[...,2]-.004)/.016,0,1); A=r*np.clip(l[...,2]/.2,.3,1.8)*.5+(1-r)*l.mean(2)
cv2.imwrite('/tmp/cut/tx/biker-a.png',(np.clip(A,0,1)**(1/2.2)*255).astype(np.uint8)); cv2.imwrite('/tmp/cut/tx/biker-m.png',(r*255).astype(np.uint8))
k=cv2.imread('/home/claude/maka/public/models/knit-detail.jpg').astype(np.float32); print('knit detail',k.shape,k.reshape(-1,3).mean(0),np.percentile(k.max(2)-k.min(2),[50,99,99.9]))
y=np.arange(512)/512; cv2.imwrite('/tmp/cut/tx/cord.png',np.tile((np.abs(np.sin(y*np.pi*8))**.6*255).astype(np.uint8)[None],(512,1)))
