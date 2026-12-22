# Turns Awi's garment files into light, single-layer meshes for drape2.py (/tmp/rig/<name>_s.glb).
# The overshirt and the coach jacket are cut from the hoodie file: its body, sleeves and cuffs, without hood, pocket and waistband.
import trimesh,subprocess,numpy as np,sys
from scipy.spatial import cKDTree
UP='/mnt/user-data/uploads/MAKA 3D Assets/'
def panels(src,drop=None):      # the file holds every panel twice (outside and inside): keep the outside
    m=trimesh.load(src,force='mesh',process=False); parts=[q for q in m.split(only_watertight=False) if not (drop and drop(q.bounds/1000))]
    r=lambda q:np.linalg.norm(q.vertices[:,[0,2]]/1000-[0,.01],axis=1).mean(); used=set(); out=[]
    for a,q in enumerate(parts):
        if a in used: continue
        tw=next((b for b in range(a+1,len(parts)) if b not in used and len(parts[b].faces)==len(q.faces) and np.linalg.norm(parts[b].bounds.mean(0)-q.bounds.mean(0))<15 and np.median(cKDTree(parts[b].vertices).query(q.vertices[::7])[0])<4),None); used.add(a)
        if tw is None: out.append(q)
        else: used.add(tw); out.append(q if r(q)>=r(parts[tw]) else parts[tw])
    return out
def save(ps,name,faces):
    m=trimesh.util.concatenate(ps); trimesh.Trimesh(m.vertices/1000,m.faces,visual=trimesh.visual.TextureVisuals(uv=m.visual.uv),process=False).export('/tmp/rig/s_in.obj')
    for a in (['npx','obj2gltf','-i','/tmp/rig/s_in.obj','-o','/tmp/rig/s_raw.glb'],['npx','gltfpack','-i','/tmp/rig/s_raw.glb','-o',f'/tmp/rig/{name}_s.glb','-si',str(min(1,faces/len(m.faces))),'-slb','-noq','-kv']): subprocess.run(a,capture_output=True,cwd='/tmp/m3d',check=True)
    print(name,len(ps),'panels')
save(panels(UP+'Hi_T-shirt.obj'),'tee-classic',10**9)
h=panels(UP+'Hoodie2/Hi_Hoodie.obj',lambda b:b[1,1]>1.8); save(h,'hoodie-clo-down',44000)
def kind(q):
    b=q.bounds/1000; w=b[1]-b[0]
    if b[1,1]>1.64: return 'hood'
    if b[0,1]>1.4 or (len(q.faces)<1000): return 'trim'
    if abs(b.mean(0)[0])>.2: return 'cuff' if w[1]<.2 else 'sleeve'
    return 'band' if w[1]<.12 else 'pocket' if w[1]<.3 else 'body'
print([kind(q) for q in h]); save([q for q in h if kind(q) in('sleeve','cuff','body')],'shirt',40000)
