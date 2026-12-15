# Put the draped shape back on the full-detail garment (UVs kept) and skin it to the normal mannequin.
import sys, os; sys.path.insert(0,'/tmp/rig')
from gutil import *
from glbw import write_skinned
G=sys.argv[1]; FIG=os.environ.get('FIG','tall'); TAG=G if FIG=='tall' else f'{G}-{FIG}'; d=np.load(f'/tmp/drape/{TAG}.npz'); OW=np.load(f'/tmp/drape/{TAG}_out.npy')
D=OW-d['PW']
# keep the fit, drop the sim's small crumples: smooth the movement (not the garment), so its own folds stay
mw=trimesh.Trimesh(d['PW'],d['FW'],process=False); Aw=mw.edges_sparse.astype(float); dg=np.maximum(np.asarray(Aw.sum(1)).ravel(),1)
NS=int(os.environ.get('SMOOTH','40'))
for _ in range(NS): D=0.5*D+0.5*(Aw@D)/dg[:,None]
OW2=d['PW']+D
BBn=trimesh.Trimesh(d['body'],F,process=False).vertex_normals; tb=cKDTree(d['body'])
for _ in range(6):
    q,qi=tb.query(OW2); sd=np.einsum('ij,ij->i',OW2-d['body'][qi],BBn[qi]); push=np.clip(0.008-sd,0,None)*(q<0.06)
    push=np.where(push>0,push,0); pv=BBn[qi]*push[:,None]
    for _ in range(4): pv=np.maximum(pv*0+pv, 0*pv) if False else 0.5*pv+0.5*(Aw@pv)/dg[:,None]
    OW2=OW2+pv*1.6
D=OW2-d['PW']
P=d['P']+D[d['wmap']]; Fh=d['Fh']
# undo tiny folds: where a triangle got turned over, let its corners follow their neighbours
m0=trimesh.Trimesh(d['P'],Fh,process=False); FN0=m0.face_normals
Ar=m0.edges_sparse.astype(float); dr=np.maximum(np.asarray(Ar.sum(1)).ravel(),1)
DD=P-d['P']
for it in range(int(os.environ.get('UNFOLD','0'))):
    e1=P[Fh[:,1]]-P[Fh[:,0]]; e2=P[Fh[:,2]]-P[Fh[:,0]]; fn=np.cross(e1,e2); fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12)
    bad=np.einsum('ij,ij->i',fn,FN0)<0.3
    if it==0: print('folded triangles before', int(bad.sum()))
    if not bad.any(): break
    vb=np.zeros(len(P),bool); vb[Fh[bad].ravel()]=True
    vb=vb|(np.asarray(Ar@vb.astype(float)).ravel()>0)
    avg=(Ar@DD)/dr[:,None]; DD[vb]=avg[vb]; P=d['P']+DD
print('fold fix passes', os.environ.get('UNFOLD','0'))
BB=d['body']; bd,bi=cKDTree(BB).query(P); bn=trimesh.Trimesh(BB,F,process=False).vertex_normals
inside=np.einsum('ij,ij->i',P-BB[bi],bn[bi])<0
print('cloth points inside the body:', int(inside.sum()),'of',len(P), '| moved on avg', round(np.linalg.norm(OW-d['PW'],axis=1).mean()*100,1),'cm')
dd,ii=cKDTree(BB).query(P,k=8); wd=1/np.maximum(dd,1e-4)**2
Wb=np.zeros((len(P),len(names)))
for k in range(8):
    for j in range(4): np.add.at(Wb,(np.arange(len(P)),J[ii[:,k],j]), wd[:,k]*W[ii[:,k],j])
top=np.argsort(-Wb,1)[:,:4]; Wt=np.take_along_axis(Wb,top,1); Wt/=Wt.sum(1,keepdims=True)
# shading: start from the garment's own normals and turn them with the drape, so tiny folded triangles from the sim can't flip them
m0=trimesh.Trimesh(d['P'],Fh,process=False); m1=trimesh.Trimesh(P,Fh,process=False)
fl=np.einsum('ij,ij->i',m0.face_normals,m1.face_normals)<0.2; print('folded triangles', int(fl.sum()))
Am=m1.edges_sparse.astype(float); dm=np.maximum(np.asarray(Am.sum(1)).ravel(),1)
N0=m0.vertex_normals.copy(); N1=m1.vertex_normals.copy()
def sm(X,n):
    for _ in range(n): X=0.5*X+0.5*(Am@X)/dm[:,None]
    return X
dN=sm(N1,12)-sm(N0,12); NRM=N0+dN
if 'REST' in d.files or os.environ.get('NSELF')=='1': NRM=sm(N1,3)   # carried-over garments: shade from the settled shape itself
NRM/=np.maximum(np.linalg.norm(NRM,axis=1,keepdims=True),1e-6)
n=write_skinned(f'/home/claude/maka-repo/public/models/{G}-'+('made' if FIG=='tall' else FIG)+'.glb', P, Fh, top.astype(np.uint16), Wt.astype(np.float32), H, names, parents, UV=d['UV'] if d['UV'].ndim==2 else None, name=G, extra={'NORMAL':NRM.astype(np.float32), **{k[1:]:(d[k][:,None] if d[k].ndim==1 else d[k]) for k in d.files if k.startswith('X_')}}, ibm=d['IBM'])
print('saved', n//1024,'KB')
