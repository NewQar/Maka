# Build one garment + its matching posed mannequin.
import sys, os, subprocess, json; sys.path.insert(0,'/tmp/sim')
import numpy as np, trimesh
from scipy.spatial import cKDTree
from pose import pose_arms
from fit2 import body_field, fit, tuck_body
name, kind = sys.argv[1], sys.argv[2]
OUT='/home/claude/maka-repo/public/models'; W='/tmp/m3d/build'; os.makedirs(W,exist_ok=True)
mv=np.load('/tmp/m3d/mv.npy'); mf=np.load('/tmp/m3d/mf.npy')
def run(*a): subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd='/tmp/m3d')
if kind=='tee':
    ANG=35
    lines=open('/tmp/m3d/shirt/obj.obj').read().split('\n')
    keep={'Knit_Cotton_Jersey_FRONT_2708','Ribana_FRONT_2701'}
    V=np.array([[float(x) for x in l.split()[1:4]] for l in lines if l.startswith('v ')])
    V=V*2.75; V[:,1]+=1.645-0.665*2.75; V[:,2]-=0.02
    cur=None; fl=[]
    for l in lines:
        if l.startswith('usemtl'): cur=l.split()[1]
        elif l.startswith('f ') and cur in keep: fl.append((cur,l))
    with open(f'{W}/{name}.obj','w') as f:
        f.write('mtllib /tmp/m3d/shirt_fit.mtl\n')
        for p in V: f.write('v %.5f %.5f %.5f\n'%tuple(p))
        f.write('\n'.join(l for l in lines if l.startswith('vt ') or l.startswith('vn '))+'\n'); last=None
        for m_,l in fl:
            if m_!=last: f.write('usemtl %s\n'%m_); last=m_
            f.write(l+'\n')
    SI='0.2'
else:
    ANG=45
    src='/mnt/user-data/uploads/MAKA 3D Assets/Hoodie/%s.obj'%('HOOD+DOWN' if kind=='down' else 'HOOD+UP')
    m=trimesh.load(src, force='mesh', process=False)
    parts=m.split(only_watertight=False); ctr=np.array([m.vertices[:,0].mean(),0,m.vertices[:,2].mean()])
    out=lambda p: np.linalg.norm((p.vertices-ctr)[:,[0,2]],axis=1).mean()
    used=set(); keep=[]
    for i,p in enumerate(parts):
        if i in used: continue
        tw=next((j for j in range(i+1,len(parts)) if j not in used and len(parts[j].faces)==len(p.faces) and np.linalg.norm(parts[j].bounds.mean(0)-p.bounds.mean(0))<15),None)
        used.add(i)
        if tw is None: keep.append(p)
        else: used.add(tw); keep.append(p if out(p)>=out(parts[tw]) else parts[tw])
    m=trimesh.util.concatenate(keep)
    v=m.vertices/1000.; v[:,0]+=1.912; v[:,2]+=2.550; v[:,1]+=0.03
    m.vertices=v; m.visual.material.image=None
    m.export(f'{W}/{name}.obj')
    SI='0.5' if kind=='down' else '0.8'
# simplify first (borders locked so seams don't crack), then fit the final mesh
run('npx','obj2gltf','-i',f'{W}/{name}.obj','-o',f'{W}/{name}_raw.glb')
run('npx','gltfpack','-i',f'{W}/{name}_raw.glb','-o',f'{W}/{name}_s.glb','-si',SI,'-slb','-noq','-kv')
body=pose_arms(mv, ANG)
field=body_field(body, mf)
sc=trimesh.load(f'{W}/{name}_s.glb', process=False)
geoms=list(sc.geometry.items())
allv=np.vstack([g.vertices for _,g in geoms]); offs=np.cumsum([0]+[len(g.vertices) for _,g in geoms])
allf=np.vstack([g.faces+offs[k] for k,(_,g) in enumerate(geoms)])
w=trimesh.Trimesh(allv,allf,process=False); w.merge_vertices(digits_vertex=4)
_,mapi=cKDTree(w.vertices).query(allv)
Wv=w.vertices.copy(); pin=pinw=None
rib=[k for k,(n,g) in enumerate(geoms) if 'Ribana' in str(getattr(g.visual.material,'name',''))]
if rib:
    rv=np.unique(mapi[offs[rib[0]]:offs[rib[0]+1]]); dn=cKDTree(Wv[rv]).query(Wv)[0]
    pin=np.where(dn<0.06)[0]; pinw=np.clip(1-(dn[pin]-0.015)/0.045,0,1)*0.85
X=fit(Wv, w.faces, field, pin=pin, pinw=pinw, seam=0.0025 if kind=='tee' else 0.006)
newv=X[mapi]
# smooth shading across seams: normals from the welded (stitched) surface
wn=trimesh.Trimesh(X, w.faces, process=False).vertex_normals[mapi]
for k,(n,g) in enumerate(geoms):
    g.vertices=newv[offs[k]:offs[k+1]]
    if kind!='tee': g.vertex_normals=wn[offs[k]:offs[k+1]]   # the tee's panels face mixed ways, so the browser shades it instead
sc.export(f'{OUT}/{name}.glb', include_normals=(kind!='tee'))
body2=tuck_body(body, mf, X)
trimesh.Trimesh(body2, mf, process=False).export(f'{W}/{name}_man.obj')
run('npx','obj2gltf','-i',f'{W}/{name}_man.obj','-o',f'{W}/{name}_man_raw.glb')
run('npx','gltfpack','-i',f'{W}/{name}_man_raw.glb','-o',f'{OUT}/{name}-mannequin.glb','-si','0.4','-noq')
print('built', name)
