# Put the CLO oversized tee (real sewing-sim folds) on the rigged mannequin: lower it onto the shoulders,
# push it smoothly off the body and the pants, and give it the body's skin weights so it moves with him.
import sys; sys.path.insert(0,'/tmp/rig')
from gutil import *
from glbw import write_skinned
DY=float(sys.argv[1]) if len(sys.argv)>1 else -0.012
sc=trimesh.load('/home/claude/maka-repo/public/models/tee-oversized.glb', process=False)
parts=list(sc.geometry.values())
P=np.vstack([g.vertices for g in parts]); NRM=np.vstack([g.vertex_normals for g in parts]); UV=np.vstack([g.visual.uv if (getattr(g.visual,"uv",None) is not None and np.ndim(g.visual.uv)==2) else np.zeros((len(g.vertices),2)) for g in parts])
offs=np.cumsum([0]+[len(g.vertices) for g in parts]); Fall=np.vstack([g.faces+offs[k] for k,g in enumerate(parts)])
RIB=np.zeros(len(P),np.float32); RIB[offs[1]:offs[2]]=1
P=P+[0,DY,0]
# weld seams for smoothing the push (so it moves as one cloth)
w=trimesh.Trimesh(P,Fall,process=False); w.merge_vertices(digits_vertex=4); _,mp=cKDTree(w.vertices).query(P)
X=w.vertices.copy(); A=w.edges_sparse.astype(float); deg=np.maximum(np.asarray(A.sum(1)).ravel(),1)
tree,pts,nrm=field()
lay=trimesh.load('/home/claude/maka-repo/public/models/pants-made.glb', force='mesh', process=False)
ps,fi=trimesh.sample.sample_surface(lay,200000); pn=lay.face_normals[fi]; d_,i_=tree.query(ps); pn[np.einsum('ij,ij->i',pn,nrm[i_])<0]*=-1
k_=ps[:,1]>0.88; tp=cKDTree(np.vstack([pts,ps[k_]])); TP=np.vstack([pts,ps[k_]]); TN=np.vstack([nrm,pn[k_]])
for it in range(6):
    d,i=tp.query(X); sd=np.einsum('ij,ij->i',X-TP[i],TN[i]); need=np.where((d<0.08)&(sd<0.005),0.005-sd,0.0)
    if it==0: print('points too close/inside before:', int((need>0).sum()))
    vec=TN[i]*need[:,None]
    for _ in range(10): vec=np.where(need[:,None]>0, vec, 0.0)+(A@vec)/deg[:,None]*0.9*(need[:,None]<=0)
    for _ in range(4): vec=0.5*vec+0.5*(A@vec)/deg[:,None]
    X+=vec
d,i=tp.query(X); sd=np.einsum('ij,ij->i',X-TP[i],TN[i]); print('inside after:', int(((d<0.08)&(sd<0.0)).sum()))
P=X[mp]
# skin weights: blend the 8 nearest body points
d,i=cKDTree(V).query(P,k=8); wd=1/np.maximum(d,1e-4)**2
nb=len(names); Wb=np.zeros((len(P),nb))
for k in range(8):
    for j in range(4): np.add.at(Wb,(np.arange(len(P)),J[i[:,k],j]), wd[:,k]*W[i[:,k],j])
top=np.argsort(-Wb,1)[:,:4]; Wt=np.take_along_axis(Wb,top,1); Wt/=Wt.sum(1,keepdims=True)
n=write_skinned('/home/claude/maka-repo/public/models/tee-clo-made.glb', P, Fall, top.astype(np.uint16), Wt.astype(np.float32), H, names, parents,
                UV=UV, name='tee_clo', extra={'NORMAL':NRM.astype(np.float32),'_RIB':RIB[:,None]})
print('saved', n//1024, 'KB', len(P))
