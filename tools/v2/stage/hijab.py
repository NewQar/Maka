"""The woman's hijab as real draped cloth: one soft instant-hijab piece (face opening, over the crown, cape to the chest), laid over
the petite figure by Blender's cloth simulation.  python3 hijab.py [out.glb]  (about 3 minutes; needs bpy, scipy, the shared rig)"""
import sys,os,json,numpy as np; sys.path.insert(0,'/home/claude/work/shared')
from makaglb import load_rig,write
import bpy; from mathutils.bvhtree import BVHTree; from mathutils import Vector; from scipy.spatial import cKDTree
OUT=sys.argv[1] if len(sys.argv)>1 else '/home/claude/maka/public/models/v2/hijab-petite.glb'
rig=load_rig('petite'); V=rig['V'].astype(float); F=rig['F'].astype(int)
def normals(V,F): n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N=np.zeros_like(V); [np.add.at(N,F[:,k],n) for k in range(3)]; return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
BN=normals(V,F)
if (BN*(V-V.mean(0))).sum(1).mean()<0: BN=-BN
C=np.array([0,1.645,.052]); A=np.array([.090,.122,.110]); NC,NR=264,92
ph=np.linspace(0,2*np.pi,NC,endpoint=False)
def unit(a): return a/np.linalg.norm(a,axis=-1,keepdims=True)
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
front=np.cos(th); hem=1.215+.115*np.sin(th)**2-.02*front; e=P[-1]
shy=1.40; sh=np.c_[.262*np.sin(th)*sg,np.full(NC,shy),.02+.185*np.cos(th)]; hm=np.c_[.325*np.sin(th)*sg,hem,.03+.285*np.cos(th)]
for t in np.linspace(0,1,26)[1:]: P.append(e*(1-t)+sh*t+np.c_[np.zeros(NC),-.02*np.sin(np.pi*t)*np.ones(NC),np.zeros(NC)])
for t in np.linspace(0,1,26)[1:]: P.append(sh*(1-t)+hm*t)
P=np.array(P)       # paths x columns x 3 -> even steps along each path
Q=np.zeros((NR,NC,3)); S=np.zeros((NR,NC))
for c in range(NC):
    l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,c],axis=0),axis=1))]; s=np.linspace(0,l[-1],NR); S[:,c]=s; Q[:,c]=np.stack([np.interp(s,l,P[:,c,k]) for k in range(3)],1)
X=Q.reshape(-1,3); T=[]
for r in range(NR-1):
    for c in range(NC): a=r*NC+c; b=r*NC+(c+1)%NC; T.append((a,b,b+NC,a+NC))
T=np.array(T)
# what it lies on: the figure with room for a shirt under it
B=V.copy(); off=np.interp(V[:,1],[1.0,1.44,1.50,1.56],[.016,.014,.007,.0035]); B+=BN*off[:,None]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.gravity=(0,0,-9.81)
z=lambda a:np.c_[a[:,0],-a[:,2],a[:,1]].tolist()
def ob(n,V,F): m=bpy.data.meshes.new(n); m.from_pydata(z(V),[],F.tolist()); o=bpy.data.objects.new(n,m); sc.collection.objects.link(o); return o
keep=V[:,1]>.9; Fk=F[keep[F].all(1)]; bo=ob('b',B,Fk); bo.modifiers.new('c','COLLISION'); bo.collision.thickness_outer=.003; bo.collision.thickness_inner=.004; bo.collision.cloth_friction=18
co=ob('h',X,T); g=co.vertex_groups.new(name='pin')
for r in range(9): g.add([r*NC+c for c in range(NC)],[1,1,1,.8,.5,.3,.15,.08,.04][r],'REPLACE')
m=co.modifiers.new('cloth','CLOTH'); s=m.settings; h=m.collision_settings; s.quality=8; s.mass=.16; s.air_damping=1.5; s.tension_stiffness=18; s.compression_stiffness=18; s.shear_stiffness=6; s.bending_stiffness=.35; s.tension_damping=8; s.compression_damping=8; s.bending_damping=.6
s.vertex_group_mass='pin'; s.pin_stiffness=1; h.collision_quality=4; h.distance_min=.003; h.use_self_collision=True; h.self_distance_min=.003; h.self_friction=3
FR=int(os.environ.get('FRAMES','150')); m.point_cache.frame_end=FR; sc.frame_end=FR
import time; t0=time.time()
for f in range(1,FR+1):
    sc.frame_set(f)
    if f%30==0: print(f,round(time.time()-t0),'s',flush=True)
ev=co.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; a=np.zeros(len(ev.vertices)*3,np.float32); ev.vertices.foreach_get('co',a); a=a.reshape(-1,3).astype(float); X=np.c_[a[:,0],a[:,2],-a[:,1]]
np.savez('/home/claude/work/stage/hijab-sim.npz',X=X,S=S)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'hijab_post.py')).read())
