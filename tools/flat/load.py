import numpy as np,trimesh,json,base64
UP='/mnt/user-data/uploads/MAKA 3D Assets/'
def save(n,V,F,UV,M):
    V=np.asarray(V,float); print(n,V.shape,F.shape,V.min(0).round(3),V.max(0).round(3),'uv',UV.min(0).round(2),UV.max(0).round(2),'mats',np.unique(M))
    a=trimesh.Trimesh(V,F,process=False).area; t=UV[F]; e1,e2=t[:,1]-t[:,0],t[:,2]-t[:,0]; ua=np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]).sum()/2; print('   uv units per metre',round((ua/a)**.5,3)); np.savez('/tmp/cut/g/'+n,V=V,F=F,UV=UV,M=M)
d=np.load('/tmp/drape/over.npz'); K=[k[2:] for k in d.files if k[:2]=='F_']; P=[];n=0;PP=[];UU=[];FF=[];MM=[]
for k in K:
    f,t=d['F_'+k],d['T_'+k]; u,ix=np.unique(np.c_[f.ravel(),t.ravel()],axis=0,return_inverse=True); PP.append(d['V'][u[:,0]]*2.536);UU.append(d['VT'][u[:,1]]);FF.append(ix.reshape(-1,3)+n);n+=len(u);MM.append(np.full(len(f),1 if 'Ribana' in k else 0 if 'Jersey' in k else 2))
save('tee',np.vstack(PP),np.vstack(FF),np.vstack(UU),np.concatenate(MM))
for n_,s in(('tee-classic','Hi_T-shirt.obj'),('hoodie','Hoodie2/Hi_Hoodie.obj')):
    m=trimesh.load(UP+s,force='mesh',process=False); save(n_,m.vertices/1000,m.faces,np.array(m.visual.uv),np.zeros(len(m.faces),int))
for n_,u in(('denim',.01),('biker',1.)):
    m=trimesh.load(f'/tmp/new/{n_}.obj',force='mesh',process=False); save(n_,m.vertices*u,m.faces,np.array(m.visual.uv),np.zeros(len(m.faces),int))
g=json.load(open('/tmp/cut/pz/GLTF/GLTF Multiple Objects/DG100110.gltf')); B=base64.b64decode(g['buffers'][0]['uri'].split(',',1)[1])
T={5126:np.float32,5125:np.uint32,5123:np.uint16,5121:np.uint8}; C={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def acc(i):
    a=g['accessors'][i]; v=g['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); c=C[a['type']]; dt=T[a['componentType']]; st=v.get('byteStride'); 
    if st and st!=c*dt().itemsize: r=np.frombuffer(B,np.uint8,st*a['count'],o).reshape(a['count'],st)[:,:c*dt().itemsize].copy().view(dt)
    else: r=np.frombuffer(B,dt,c*a['count'],o)
    return r.reshape(a['count'],c) if c>1 else r
for i,b in enumerate(g['images']): open(f'/tmp/cut/g/pants-tex{i}.png','wb').write(base64.b64decode(b['uri'].split(',',1)[1]))
PP=[];UU=[];FF=[];MM=[];n=0
def walk(i,W):
    global n
    nd=g['nodes'][i]; L=np.eye(4)
    if 'matrix' in nd: L=np.array(nd['matrix']).reshape(4,4).T
    else:
        if 'rotation' in nd: L=trimesh.transformations.quaternion_matrix(np.roll(nd['rotation'],1))
        L[:3,:3]*=np.array(nd.get('scale',[1,1,1])); L[:3,3]=nd.get('translation',[0,0,0])
    W=W@L
    if 'mesh' in nd:
        for j,p in enumerate(g['meshes'][nd['mesh']]['primitives']):
            v=acc(p['attributes']['POSITION'])@W[:3,:3].T+W[:3,3]; PP.append(v);UU.append(acc(p['attributes']['TEXCOORD_0'])); f=acc(p['indices']).reshape(-1,3).astype(int); FF.append(f+n);n+=len(v); MM.append(np.full(len(f),p.get('material',0)))
    for c in nd.get('children',[]): walk(c,W)
for r in g['scenes'][0]['nodes']: walk(r,np.eye(4))
save('pants',np.vstack(PP),np.vstack(FF),np.vstack(UU),np.concatenate(MM))
s=trimesh.load('/tmp/cut/shoe/Models/MaterialsVariantsShoe/glTF-Binary/MaterialsVariantsShoe.glb',force='mesh',process=False); save('shoe',s.vertices,s.faces,np.array(s.visual.uv),np.zeros(len(s.faces),int))
