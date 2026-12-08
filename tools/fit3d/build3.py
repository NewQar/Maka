# Light fit (keeps the garment's own creases): place it, push it out of the body, a short relax, then tuck the hidden body.
import sys, os, subprocess; sys.path.insert(0,'/tmp/sim')
import numpy as np, trimesh
from scipy.spatial import cKDTree
from pose import pose_arms
from fit2 import body_field, fit, tuck_body
name=sys.argv[1]; OUT='/home/claude/maka-repo/public/models'; W='/tmp/m3d/b3'; os.makedirs(W,exist_ok=True)
mv=np.load('/tmp/m3d/mv.npy'); mf=np.load('/tmp/m3d/mf.npy')
def run(*a): subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd='/tmp/m3d')
if name.startswith('hoodie2'):
    m=trimesh.load('/mnt/user-data/uploads/MAKA 3D Assets/Hoodie2/Hi_Hoodie.obj', force='mesh', process=False)
    parts=m.split(only_watertight=False)
    def is_hood_down(p): b=p.bounds/1000; return len(p.faces)>9000 and b[1,1]<1.7 and b[0,2]<-0.18
    def is_hood_up(p): b=p.bounds/1000; return len(p.faces)>9000 and b[1,1]>1.85
    up = name.endswith('up')
    keep=[p for p in parts if not (is_hood_down(p) if up else is_hood_up(p))]
    print('panels', len(parts), '->', len(keep))
    m=trimesh.util.concatenate(keep)
    v=m.vertices/1000.; c=np.array([0,1.40,-0.018]); v=(v-c)*1.06+c; v[:,2]+=0.03; v[:,1]+=0.01
    m.vertices=v; ANG=34; SI='0.35'
    body=pose_arms(mv, ANG, fwd_deg=-12)
else:  # pants
    sc0=trimesh.load('/tmp/pants/raw.glb', process=False); g=sc0.geometry['GLTF']
    parts=g.split(only_watertight=False)
    # each panel comes as 3 stacked copies (outside, inside, edge): keep the biggest of each set
    keep=[]; used=set()
    for i,p in enumerate(parts):
        if i in used: continue
        grp=[j for j in range(len(parts)) if j not in used and len(parts[j].faces)==len(p.faces) and np.linalg.norm(parts[j].bounds.mean(0)-p.bounds.mean(0))<1.0]
        used.update(grp); keep.append(max((parts[j] for j in grp), key=lambda q:q.area))
    print('panels', len(parts), '->', len(keep))
    m=trimesh.util.concatenate(keep)
    v=m.vertices/100.   # cm -> m (made for a child's body: stretch to this mannequin)
    v[:,0]*=1.33; v[:,2]*=1.33; v[:,1]=(v[:,1]-0.063)*1.245+0.07
    v[:,2]+=-0.006-((-0.16+0.072)/2*1.33)
    m.vertices=v; ANG=0; SI='0.45'
    body=mv.copy()
m.export(f'{W}/{name}.obj')
run('npx','obj2gltf','-i',f'{W}/{name}.obj','-o',f'{W}/{name}_raw.glb')
run('npx','gltfpack','-i',f'{W}/{name}_raw.glb','-o',f'{W}/{name}_s.glb','-si',SI,'-slb','-noq','-kv')
field=body_field(body, mf)
sc=trimesh.load(f'{W}/{name}_s.glb', process=False); geoms=list(sc.geometry.items())
allv=np.vstack([g.vertices for _,g in geoms]); offs=np.cumsum([0]+[len(g.vertices) for _,g in geoms])
allf=np.vstack([g.faces+offs[k] for k,(_,g) in enumerate(geoms)])
w=trimesh.Trimesh(allv,allf,process=False); w.merge_vertices(digits_vertex=4); _,mapi=cKDTree(w.vertices).query(allv)
X=fit(w.vertices.copy(), w.faces, field, iters=int(os.environ.get('IT','20')), thick=0.007, grav=0.0, seam=0.004)
newv=X[mapi]; wn=trimesh.Trimesh(X,w.faces,process=False).vertex_normals[mapi]
for k,(n,g) in enumerate(geoms): g.vertices=newv[offs[k]:offs[k+1]]
sc.export(f'{OUT}/{name}.glb')
np.save(f'{W}/{name}_X.npy', X)
if ANG:
    b2=tuck_body(body, mf, X)
    trimesh.Trimesh(b2, mf, process=False).export(f'{W}/{name}_man.obj')
    run('npx','obj2gltf','-i',f'{W}/{name}_man.obj','-o',f'{W}/{name}_man_raw.glb')
    run('npx','gltfpack','-i',f'{W}/{name}_man_raw.glb','-o',f'{OUT}/{name}-mannequin.glb','-si','0.4','-noq')
print('built', name)
