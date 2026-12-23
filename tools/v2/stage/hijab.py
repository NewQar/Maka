"""The woman's hijab as real draped cloth: one soft instant-hijab piece (face opening, over the crown, cape to the chest), laid over
the petite figure by Blender's cloth simulation.  python3 hijab.py out.glb top.glb ...  (about a minute; needs bpy, scipy, the shared rig)
The tops are the ones it must sit over: it is laid on one smooth outline round all of them, so it can't cut into a hood or sleeve."""
import sys,os,json,numpy as np; sys.path.insert(0,'/home/claude/work/shared')
from makaglb import load_rig,write,read
import bpy; from mathutils.bvhtree import BVHTree; from mathutils import Vector; from scipy.spatial import cKDTree
OUT=sys.argv[1] if len(sys.argv)>1 else '/home/claude/maka/public/models/v2/hijab-petite.glb'
rig=load_rig('petite'); V=rig['V'].astype(float); F=rig['F'].astype(int)
def normals(V,F): n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N=np.zeros_like(V); [np.add.at(N,F[:,k],n) for k in range(3)]; return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
BN=normals(V,F)
if (BN*(V-V.mean(0))).sum(1).mean()<0: BN=-BN
C=np.array([0,1.645,.052]); A=np.array([.090,.122,.110]); NC,NR=int(os.environ.get('NC','132')),int(os.environ.get('NR','48'))
ph=np.linspace(0,2*np.pi,NC,endpoint=False)
def unit(a): return a/np.linalg.norm(a,axis=-1,keepdims=True)
# outline round everything worn under it: radius by angle and height, never narrowing on the way down
cz=.02; NA_=120; YS=np.arange(1.54,.95,-.012); pts=[V[(V[:,1]>.95)&(V[:,1]<1.55)]]+[d['POSITION'][d['POSITION'][:,1]<1.62].astype(float) for t in sys.argv[2:] for d in read(t)]; pts=np.vstack(pts); pts=pts[(np.abs(pts[:,0])<.31)]
ai=((np.arctan2(pts[:,0],pts[:,2]-cz)/(2*np.pi)%1)*NA_).astype(int)%NA_; r_=np.hypot(pts[:,0],pts[:,2]-cz); hi=np.clip(((1.54-pts[:,1])/.012).round().astype(int),0,len(YS)-1); EN=np.zeros((len(YS),NA_)); np.maximum.at(EN,(hi,ai),r_)
from scipy.ndimage import maximum_filter,gaussian_filter
EN=maximum_filter(EN,(3,5),mode=('nearest','wrap')); EN=np.maximum.accumulate(EN,0); EN=np.maximum(EN,gaussian_filter(EN,(2.5,4),mode=('nearest','wrap'))); EN=gaussian_filter(EN,(1.5,2.5),mode=('nearest','wrap'))+.007
def env(th_,y): from scipy.ndimage import map_coordinates as mc; return mc(EN,[np.clip((1.54-y)/.012,0,len(YS)-1),(th_/(2*np.pi)%1)*NA_],order=1,mode='grid-wrap')
# face opening
x0=.056*np.sin(ph); y0=1.632+.083*np.cos(ph); d=np.c_[x0,y0,np.full(NC,.12)]; tr=cKDTree(V[V[:,1]>1.5]); hb=np.where(V[:,1]>1.5)[0]
bv=BVHTree.FromPolygons(V.tolist(),F.tolist())
p0=[]
for x,y in zip(x0,y0):
    h=bv.ray_cast(Vector((x,y,.6)),Vector((0,0,-1)))[0]; z=h.z if h is not None else .06; p0.append((x,y,max(z,.075)))
p0=np.array(p0); k=np.ones(9)/9; p0[:,2]=np.convolve(np.r_[p0[-4:,2],p0[:,2],p0[:4,2]],k,'valid'); p0[:,2]+=.004; p0[:,:2]=(p0[:,:2]-[0,1.632])*1.02+[0,1.632]
u0=unit((p0-C)/A); th=np.pi-np.where(ph<=np.pi,ph,2*np.pi-ph); sg=np.where(ph<=np.pi,1,-1)
th=np.pi*(th/np.pi)**.92; az=np.c_[np.sin(th)*sg,np.zeros(NC),np.cos(th)]; uE=unit(az*np.cos(np.radians(32))+np.array([0,-np.sin(np.radians(32)),0])); uM=unit(u0*.7+uE*.7+np.c_[np.zeros(NC),1.5*np.maximum(0,np.cos(ph))**1.0,np.zeros(NC)])
def sl(a,b,t): w=np.arccos(np.clip((a*b).sum(-1,keepdims=True),-1,1)); s=np.maximum(np.sin(w),1e-6); return (np.sin((1-t)*w)*a+np.sin(t*w)*b)/s
P=[p0]
for t in np.linspace(0,1,40)[1:]: q=unit(sl(sl(u0,uM,t),sl(uM,uE,t),t)); g=min(1,t*5); P.append((C+q*A)*g+(p0+(q-u0)*A)*(1-g))
front=np.cos(th); hem=1.185+.150*np.abs(np.sin(th))**1.6-.02*front; e=P[-1]
shy=1.40; ta=np.arctan2(np.sin(th)*sg,np.cos(th)); r1=env(ta,np.full(NC,shy))+.012; r2=env(ta,hem)+.030; sh=np.c_[r1*np.sin(ta),np.full(NC,shy),cz+r1*np.cos(ta)]; hm=np.c_[r2*np.sin(ta),hem,cz+r2*np.cos(ta)]
for t in np.linspace(0,1,26)[1:]: P.append(e*(1-t)+sh*t+np.c_[np.zeros(NC),-.02*np.sin(np.pi*t)*np.ones(NC),np.zeros(NC)])
for t in np.linspace(0,1,26)[1:]: P.append(sh*(1-t)+hm*t)
P=np.array(P)       # paths x columns x 3 -> even steps along each path
Q=np.zeros((NR,NC,3)); S=np.zeros((NR,NC))
for c in range(NC):
    l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,c],axis=0),axis=1))]; s=np.linspace(0,l[-1],NR); S[:,c]=s; Q[:,c]=np.stack([np.interp(s,l,P[:,c,k]) for k in range(3)],1)
X=Q.reshape(-1,3); m_=X[:,1]<1.535; t_=np.arctan2(X[:,0],X[:,2]-cz); r0=np.hypot(X[:,0],X[:,2]-cz); rr=np.where(m_,np.maximum(r0,env(t_,X[:,1])+.006),r0); X=np.c_[rr*np.sin(t_),X[:,1],cz+rr*np.cos(t_)]; T=[]
for r in range(NR-1):
    for c in range(NC): a=r*NC+c; b=r*NC+(c+1)%NC; T.append((a,b,b+NC,a+NC))
T=np.array(T)
# what it lies on: the figure with room for a shirt under it
B=V.copy(); off=np.interp(V[:,1],[1.0,1.44,1.50,1.56],[.016,.014,.007,.0035]); B+=BN*off[:,None]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.gravity=(0,0,-9.81)
z=lambda a:np.c_[a[:,0],-a[:,2],a[:,1]].tolist()
def ob(n,V,F): m=bpy.data.meshes.new(n); m.from_pydata(z(V),[],F.tolist()); o=bpy.data.objects.new(n,m); sc.collection.objects.link(o); return o
keep=V[:,1]>.9; Fk=F[keep[F].all(1)]; bo=ob('b',B,Fk); bo.modifiers.new('c','COLLISION'); bo.collision.thickness_outer=.003; bo.collision.thickness_inner=.004; bo.collision.cloth_friction=18
gy,ga=np.meshgrid(np.arange(len(YS)),np.arange(NA_+1),indexing='ij'); an=ga/NA_*2*np.pi; ev_=EN[gy,ga%NA_]; BV=np.c_[(ev_*np.sin(an)).ravel(),YS[gy].ravel(),(cz+ev_*np.cos(an)).ravel()]; q_=(np.arange(len(YS)-1)[:,None]*(NA_+1)+np.arange(NA_)[None]).ravel()
en=ob('e',BV,np.c_[q_,q_+NA_+1,q_+NA_+2,q_+1]); en.modifiers.new('c','COLLISION'); en.collision.thickness_outer=.003; en.collision.thickness_inner=.004; en.collision.cloth_friction=10
co=ob('h',X,T); g=co.vertex_groups.new(name='pin')
for r in range(6): g.add([r*NC+c for c in range(NC)],[1,1,.7,.35,.12,.04][r],'REPLACE')
m=co.modifiers.new('cloth','CLOTH'); s=m.settings; h=m.collision_settings; s.quality=5; s.mass=.16; s.air_damping=1.5; s.tension_stiffness=18; s.compression_stiffness=18; s.shear_stiffness=6; s.bending_stiffness=1.2; s.tension_damping=8; s.compression_damping=8; s.bending_damping=.6
s.vertex_group_mass='pin'; s.pin_stiffness=1; h.collision_quality=2; h.distance_min=.003; h.use_self_collision=os.environ.get('SELF')=='1'; h.self_distance_min=.003; h.self_friction=3
FR=int(os.environ.get('FRAMES','90')); m.point_cache.frame_end=FR; sc.frame_end=FR
import time; t0=time.time()
for f in range(1,FR+1):
    sc.frame_set(f)
    if f%30==0: print(f,round(time.time()-t0),'s',flush=True)
ev=co.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; a=np.zeros(len(ev.vertices)*3,np.float32); ev.vertices.foreach_get('co',a); a=a.reshape(-1,3).astype(float); X=np.c_[a[:,0],a[:,2],-a[:,1]]
np.savez('/home/claude/work/stage/hijab-sim.npz',X=X,S=S)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'hijab_post.py')).read())
