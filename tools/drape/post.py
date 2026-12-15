# Put the draped shape back on the full-detail garment (UVs kept) and skin it to the normal mannequin.
import sys, os; sys.path.insert(0,'/tmp/rig')
from gutil import *
from glbw import write_skinned
G=sys.argv[1]; d=np.load(f'/tmp/drape/{G}.npz'); OW=np.load(f'/tmp/drape/{G}_out.npy')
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
BB=d['body']; bd,bi=cKDTree(BB).query(P); bn=trimesh.Trimesh(BB,F,process=False).vertex_normals
inside=np.einsum('ij,ij->i',P-BB[bi],bn[bi])<0
print('cloth points inside the body:', int(inside.sum()),'of',len(P), '| moved on avg', round(np.linalg.norm(OW-d['PW'],axis=1).mean()*100,1),'cm')
dd,ii=cKDTree(BB).query(P,k=8); wd=1/np.maximum(dd,1e-4)**2
Wb=np.zeros((len(P),len(names)))
for k in range(8):
    for j in range(4): np.add.at(Wb,(np.arange(len(P)),J[ii[:,k],j]), wd[:,k]*W[ii[:,k],j])
top=np.argsort(-Wb,1)[:,:4]; Wt=np.take_along_axis(Wb,top,1); Wt/=Wt.sum(1,keepdims=True)
NRM=trimesh.Trimesh(P,Fh,process=False).vertex_normals
n=write_skinned(f'/home/claude/maka-repo/public/models/{G}-made.glb', P, Fh, top.astype(np.uint16), Wt.astype(np.float32), H, names, parents, UV=d['UV'], name=G, extra={'NORMAL':NRM.astype(np.float32)}, ibm=d['IBM'])
print('saved', n//1024,'KB')
