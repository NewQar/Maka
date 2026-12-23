"""second half of hijab.py (also runs alone on the saved simulation): iron out the smallest dents, fold the edges in, soft shade, skin weights"""
import sys,os,json,numpy as np; sys.path.insert(0,'/home/claude/work/shared')
from makaglb import load_rig,write
from mathutils.bvhtree import BVHTree; from mathutils import Vector; from scipy.spatial import cKDTree
OUT=globals().get('OUT','/home/claude/maka/public/models/v2/hijab-petite.glb'); d=np.load('/home/claude/work/stage/hijab-sim.npz'); X=d['X']; S=d['S']; NR,NC=S.shape; rig=load_rig('petite'); V=rig['V'].astype(float); F=rig['F'].astype(int)
G=X.reshape(NR,NC,3)
if NC<200:   # the simulation runs on a light sheet; the finished cloth is twice as fine (smooth curves through the same points)
    from scipy.ndimage import zoom
    g=np.concatenate([G[:,-4:],G,G[:,:5]],1); from scipy.interpolate import RectBivariateSpline as RB
    fr=np.linspace(0,NR-1,2*NR-1); fc=np.arange(0,NC,.5)+4; G=np.stack([RB(np.arange(NR),np.arange(g.shape[1]),g[...,k],s=NR*NC*(.0016**2))(fr,fc) for k in range(3)],2); sg_=np.concatenate([S,S[:,:1]],1); S=RB(np.arange(NR),np.arange(NC+1),sg_)(fr,fc-4); NR,NC=S.shape
for i in range(4):  # light smoothing along the grid, edges kept
    H=G.copy(); H[1:-1]=(G[:-2]+G[2:]+np.roll(G,1,1)[1:-1]+np.roll(G,-1,1)[1:-1])/4; G=G*.55+H*.45 if i%2==0 else G*1.0+(G-H)*.0
G[0]=(np.roll(G[0],1,0)+2*G[0]+np.roll(G[0],-1,0))/4; G[-1]=(np.roll(G[-1],1,0)+2*G[-1]+np.roll(G[-1],-1,0))/4
def grid_n(G): du=np.roll(G,-1,1)-np.roll(G,1,1); dv=np.gradient(G,axis=0); n=np.cross(du,dv); return n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-9)
N=grid_n(G); c=G.mean((0,1)); s=np.sign(((G-c)*N).sum(2).mean()); N*=s
bn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
rows=[]; 
def fold(first,step,n,t):   # a turned-in hem: the cloth goes round the edge and back up inside
    out=[]; e=G[first]; back=e-G[first+step]; back/=np.linalg.norm(back,axis=1,keepdims=True); nn=N[first]
    for a in np.linspace(0,np.pi,5)[1:]: out.append((e+back*np.sin(a)*t-nn*(1-np.cos(a))*t, unit_(back*np.sin(a)+nn*np.cos(a))))
    for k in range(1,n+1): out.append((G[first+step*k]-N[first+step*k]*2*t,-N[first+step*k]))
    return out
unit_=lambda a:a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-9)
top=fold(0,1,5,.0011)[::-1]; bot=fold(NR-1,-1,4,.0008)
R=[p for p,_ in top]+[G[r] for r in range(NR)]+[p for p,_ in bot]; RN=[n for _,n in top]+[N[r] for r in range(NR)]+[n for _,n in bot]
sv=np.r_[[S[0]-.002*(len(top)-i) for i in range(len(top))],S,[S[-1]+.002*(i+1) for i in range(len(bot))]]
R=np.array(R); RN=np.array(RN); n=len(R); P=np.concatenate([R,R[:,:1]],1).reshape(-1,3); PN=np.concatenate([RN,RN[:,:1]],1).reshape(-1,3); M=NC+1
rad=np.linspace(0,1.25,M); UV=np.stack([np.tile(rad,(n,1)),np.concatenate([sv,sv[:,:1]],1)],2).reshape(-1,2)
T=[]
for r in range(n-1):
    q=r*M+np.arange(NC); a,b,c_,d_=q,q+1,q+1+M,q+M; T+= [np.c_[a,b,c_],np.c_[a,c_,d_]]
T=np.concatenate(T); fn=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]); 
if (fn*PN[T[:,0]]).sum()<0: T=T[:,::-1]
# soft shade from the cloth itself and the figure
allV=np.r_[P,V]; allF=np.r_[T,F+len(P)]; bv=BVHTree.FromPolygons(allV.tolist(),allF.tolist()); rg=np.random.default_rng(1); K=28; D=rg.normal(size=(K,3)); D/=np.linalg.norm(D,axis=1,keepdims=True)
base=R[len(top):len(top)+NR:2,::2]; bN=RN[len(top):len(top)+NR:2,::2]; ao=np.zeros(base.shape[:2])
for i in range(base.shape[0]):
    for j in range(base.shape[1]):
        o=Vector((base[i,j]+bN[i,j]*.004).tolist()); w=0; t=0
        for q in D:
            c=q@bN[i,j]
            if c<0: q=-q; c=-c
            w+=c; h=bv.ray_cast(o,Vector(q.tolist()),.25)[3]; t+=c*(1 if h is None else min(1,h/.25)**.5*.6)
        ao[i,j]=t/w
import cv2; ao=cv2.resize(np.concatenate([ao,ao[:,:1]],1).astype(np.float32),(M,NR)); ao=cv2.GaussianBlur(ao,(0,0),1.5); ao=np.clip(ao/np.percentile(ao,92),0,1); AO=np.r_[np.tile(ao[:1],(len(top),1))*.6,ao,np.tile(ao[-1:],(len(bot),1))*.6].ravel()
_,i=cKDTree(V).query(P,k=6); W=np.zeros((len(P),19)); 
for k in range(6): np.add.at(W,(np.arange(len(P))[:,None].repeat(4,1),rig['J'][i[:,k]]),rig['W'][i[:,k]]/6)
J=np.argsort(-W,1)[:,:4]; WW=np.take_along_axis(W,J,1)
sd=cKDTree(V).query(P)[0]; print('verts',len(P),'tris',len(T),'nearest body mm min',sd.min()*1000,'size MB',write(OUT,[dict(name='cloth',V=P,F=T,N=PN,UV0=UV,J=J,W=WW,AO=AO)],rig)/1e6)
json.dump({"parts":{"cloth":{"fabric":"jersey","tint":True,"rough":.86,"sheen":.22,"bump":.35,"grain":.2}},"notes":"instant hijab, draped over the petite figure (tools/v2/stage/hijab.py)"},open(OUT.replace('.glb','.json'),'w'),indent=1)
