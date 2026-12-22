import numpy as np,trimesh,subprocess
d=np.load('/tmp/drape/over.npz'); V=d['V']*2.536-[0,.048,0]; VT=d['VT']; K={int(k.split('#')[1]):k[2:] for k in d.files if k[:2]=='F_'}
r=lambda i:np.linalg.norm(V[np.unique(d['F_'+K[i]])][:,[0,2]]-[0,.01],axis=1).mean()
def build(pairs,name,si):
    PP=[];UU=[];FF=[];n=0
    for a,b in pairs:
        i=a if r(a)>=r(b) else b; f=d['F_'+K[i]]; t=d['T_'+K[i]]; u,ix=np.unique(np.c_[f.ravel(),t.ravel()],axis=0,return_inverse=True); PP.append(V[u[:,0]]);UU.append(VT[u[:,1]]);FF.append(ix.reshape(-1,3)+n);n+=len(u); print(i,V[f].reshape(-1,3).min(0).round(2),V[f].reshape(-1,3).max(0).round(2))
    trimesh.Trimesh(np.vstack(PP),np.vstack(FF),visual=trimesh.visual.TextureVisuals(uv=np.vstack(UU)),process=False).export('/tmp/rig/ov_in.obj')
    for a in (['npx','obj2gltf','-i','/tmp/rig/ov_in.obj','-o','/tmp/rig/ov_raw.glb'],['npx','gltfpack','-i','/tmp/rig/ov_raw.glb','-o',name,'-si',si,'-slb','-noq','-kv']): print(subprocess.run(a,capture_output=True,text=True,cwd='/tmp/m3d').stderr[-200:])
    m=trimesh.load(name,force='mesh',process=False); print(len(m.vertices),len(m.faces)); return m
a=build([(0,1),(3,4),(6,7),(9,10)],'/tmp/rig/ov_body.glb','0.27'); b=build([(12,13),(15,16),(18,19),(21,22)],'/tmp/rig/ov_rib.glb','1')
trimesh.Scene({'body':a,'rib':b}).export('/tmp/rig/tee-clo_s.glb')
