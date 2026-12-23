"""numbers: python3 check.py asset fig ... : distance to body (mm), open edges, UV1 range, sizes"""
import sys,os,numpy as np,json; sys.path.insert(0,'/home/claude/work/shared'); from makaglb import read,load_rig
import trimesh
from scipy.spatial import cKDTree
O='/home/claude/maka/public/models/v2/'
for a in sys.argv[1:]:
    for fig in('tall','petite'):
        r=load_rig(fig); b=trimesh.Trimesh(r['V'],r['F'],process=False); c,fi=trimesh.sample.sample_surface(b,400000,seed=1); t=cKDTree(c); f=O+f'{a}-{fig}.glb'; P=read(f); V=np.vstack([p['POSITION'] for p in P]); tag=[]
        d,i=t.query(V,workers=2); s=((V-c[i])*b.face_normals[fi[i]]).sum(1); ok=V[:,1]>.17; s=np.where(s>=0,d,-d)[ok]*1000
        # body points outside the cloth: cast from skin outward below the waist
        q=P[0]; key=np.unique((q['POSITION']*1e5).round().astype(int),axis=0,return_inverse=True)[1].ravel(); F=key[q['F']]; F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])]; e=np.sort(np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); u,n=np.unique(e,axis=0,return_counts=True); m=trimesh.Trimesh(np.vstack([p['POSITION'] for p in P]),np.vstack([p['F']+k for p,k in zip(P,np.cumsum([0]+[len(p['POSITION']) for p in P]))]),process=False)
        lo=q['POSITION'][:,1].min(); skin=(r['V'][:,1]>max(lo+.03,.17))&(r['V'][:,1]<(1.05 if fig=='tall' else 1.0))&(abs(r['V'][:,0])<.215); arm=np.isin(r['J'][:,0],[k for k,n_ in enumerate(r['names']) if any(z in str(n_) for z in('hand','fore','upper'))]); skin&=~arm; sv=r['V'][skin]; sn=b.vertex_normals[skin]; h=m.ray.intersects_first(sv+sn*1e-5,sn); 
        print(f'{a}-{fig}: clearance mm min {s.min():.1f} p1 {np.percentile(s,1):.1f} median {np.median(s):.0f} | skin points not covered {(h<0).sum()}/{skin.sum()} | edges used once {(n==1).sum()} | tris {sum(len(p["F"]) for p in P)} | {os.path.getsize(f)/1e6:.2f} MB | hem y {lo:.3f} top {V[:,1].max():.3f}')
