# Give the mannequin a skeleton and skin weights, saved as a glTF the site can animate.
import numpy as np, trimesh, json, struct
import scipy.sparse as sp
src=trimesh.load('/tmp/m3d/mannequin.glb', force='mesh', process=False)
V=src.vertices.astype(np.float32); F=src.faces.astype(np.uint32)
# display-mannequin groin: smooth it over (like a shop mannequin) so trousers lie flat at the fly
gx,gy,gz=V[:,0],V[:,1],V[:,2]
ring=(np.abs(gx)<0.13)&(gy>0.74)&(gy<1.0)&(gz>0.0)&~((np.abs(gx)<0.085)&(gy>0.78)&(gy<0.96))
A_=np.c_[np.ones(ring.sum()),gx[ring]**2,gy[ring],gy[ring]**2,gx[ring]**2*gy[ring]]
coef=np.linalg.lstsq(A_,gz[ring],rcond=None)[0]
zin=lambda X_,Y_: coef[0]+coef[1]*X_**2+coef[2]*Y_+coef[3]*Y_**2+coef[4]*X_**2*Y_
reg=(np.abs(gx)<0.1)&(gy>0.76)&(gy<0.98)&(gz>0.0)
wgt=np.clip(1-np.maximum(np.abs(gx)/0.1,np.abs(gy-0.87)/0.11),0,1)**0.6
tgt=zin(gx,gy)
V=V.copy(); sel=reg&(gz>tgt); V[sel,2]=(gz+(tgt-gz)*wgt)[sel]
print('groin smoothed', int(sel.sum()))
m=trimesh.Trimesh(V.astype(np.float32),F,process=False); N=m.vertex_normals.astype(np.float32)
# bones: name, parent, head position (world). right side is +x, left is -x (mirrored)
B=[('hips',None,(0,0.98,-0.01)),('spine','hips',(0,1.12,-0.01)),('chest','spine',(0,1.32,-0.01)),('neck','chest',(0,1.56,-0.03)),('head','neck',(0,1.67,0.0))]
for s,n in ((1,'R'),(-1,'L')):
    B+=[(f'clav{n}','chest',(s*0.04,1.50,-0.02)),(f'upper{n}',f'clav{n}',(s*0.19,1.46,-0.035)),(f'fore{n}',f'upper{n}',(s*0.26,1.17,-0.07)),(f'hand{n}',f'fore{n}',(s*0.29,0.985,-0.012)),
        (f'thigh{n}','hips',(s*0.095,0.93,-0.01)),(f'shin{n}',f'thigh{n}',(s*0.11,0.50,-0.02)),(f'foot{n}',f'shin{n}',(s*0.14,0.10,-0.04))]
TIP={'head':(0,1.9,0.0),'handR':(0.29,0.80,0.01),'handL':(-0.29,0.80,0.01),'footR':(0.15,0.02,0.11),'footL':(-0.15,0.02,0.11)}
names=[b[0] for b in B]; idx={n:i for i,n in enumerate(names)}
H=np.array([b[2] for b in B],float)
child={}
for n,p,_ in B:
    if p and p not in child: child[p]=n
T=np.array([TIP.get(n, H[idx[child[n]]] if n in child else H[idx[n]]+[0,0.05,0]) for n in names])
# clavicle tip = shoulder head, hips tip = spine
def segdist(P,a,b):
    ab=b-a; t=np.clip(((P-a)@ab)/(ab@ab+1e-9),0,1); return np.linalg.norm(P-(a+t[:,None]*ab),axis=1)
D=np.stack([segdist(V,H[i],T[i]) for i in range(len(B))],1)
x,y=V[:,0],V[:,1]
side=np.where(x>=0,'R','L')
arm=((y<1.36)&(y>0.7)&(np.abs(x)>0.205))|((y>=1.36)&(np.abs(x)>0.17))
leg=(~arm)&(y<0.97)
allow=np.zeros_like(D,bool)
for i,n in enumerate(names):
    s=n[-1] if n[-1] in 'RL' and n not in ('head',) else None
    if n in ('hips','spine','chest','neck','head'): allow[:,i]=~arm|(n=='chest')
    elif n.startswith(('clav','upper','fore','hand')): allow[:,i]=(side==s)&(arm|((y>1.3)&(n.startswith(('clav','upper')))))
    else: allow[:,i]=(side==s)&(leg|(y<1.05))
allow[:,idx['hips']]|=leg
D=np.where(allow,D,9.0)
W=1.0/np.maximum(D,0.004)**4
# keep the 4 strongest
top=np.argsort(-W,1)[:,:4]; Wt=np.take_along_axis(W,top,1); Wt/=Wt.sum(1,keepdims=True)
Wfull=np.zeros_like(W); np.put_along_axis(Wfull,top,Wt,1)
# smooth weights over the surface so joints bend softly
A=m.edges_sparse.astype(float); deg=np.asarray(A.sum(1)).ravel(); deg[deg==0]=1; Ad=sp.diags(1/deg)@A
for _ in range(4): Wfull=0.5*Wfull+0.5*(Ad@Wfull)
top=np.argsort(-Wfull,1)[:,:4]; Wt=np.take_along_axis(Wfull,top,1); Wt/=Wt.sum(1,keepdims=True)
J=top.astype(np.uint16); Wt=Wt.astype(np.float32)
np.savez('/tmp/rig/rig.npz', V=V, F=F, J=J, W=Wt, H=H, T=T, names=np.array(names), parents=np.array([b[1] or '' for b in B]))
print('verts',len(V),'bones',len(B))
# ---- write glb ----
bin=bytearray(); views=[]; acc=[]
def add(arr, target=None, comp=None, typ=None, minmax=False):
    off=len(bin); b=arr.tobytes(); bin.extend(b); 
    while len(bin)%4: bin.append(0)
    v={'buffer':0,'byteOffset':off,'byteLength':len(b)}
    if target: v['target']=target
    views.append(v); a={'bufferView':len(views)-1,'componentType':comp,'count':len(arr),'type':typ}
    if minmax: a['min']=arr.min(0).tolist(); a['max']=arr.max(0).tolist()
    acc.append(a); return len(acc)-1
pos=add(V,34962,5126,'VEC3',True); nor=add(N,34962,5126,'VEC3'); jnt=add(J,34962,5123,'VEC4'); wgt=add(Wt,34962,5126,'VEC4')
ind=add(F.reshape(-1),34963,5125,'SCALAR')
IBM=np.zeros((len(B),16),np.float32)
for i in range(len(B)):
    M=np.eye(4); M[:3,3]=-H[i]; IBM[i]=M.T.reshape(-1)   # column-major
ibm=add(IBM,None,5126,'MAT4')
nodes=[{'name':'mannequin','mesh':0,'skin':0}]
off=1
for i,(n,p,h) in enumerate(B):
    rel=H[i]-(H[idx[p]] if p else 0)
    nodes.append({'name':n,'translation':list(map(float,rel))})
for i,(n,p,h) in enumerate(B):
    kids=[1+j for j,(n2,p2,_) in enumerate(B) if p2==n]
    if kids: nodes[1+i]['children']=kids
g={'asset':{'version':'2.0','generator':'MAKA rig'},'scene':0,'scenes':[{'nodes':[0,1]}],'nodes':nodes,
   'meshes':[{'primitives':[{'attributes':{'POSITION':pos,'NORMAL':nor,'JOINTS_0':jnt,'WEIGHTS_0':wgt},'indices':ind,'material':0}]}],
   'materials':[{'name':'mannequin','pbrMetallicRoughness':{'baseColorFactor':[0.95,0.94,0.92,1],'roughnessFactor':0.4,'metallicFactor':0}}],
   'skins':[{'joints':list(range(1,1+len(B))),'inverseBindMatrices':ibm,'skeleton':1}],
   'accessors':acc,'bufferViews':views,'buffers':[{'byteLength':len(bin)}]}
js=json.dumps(g).encode(); 
while len(js)%4: js+=b' '
out=b'glTF'+struct.pack('<II',2,12+8+len(js)+8+len(bin))+struct.pack('<I',len(js))+b'JSON'+js+struct.pack('<I',len(bin))+b'BIN\x00'+bytes(bin)
open('/home/claude/maka-repo/public/models/mannequin-rigged.glb','wb').write(out); print('saved',len(out)//1024,'KB')
