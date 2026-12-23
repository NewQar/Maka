"""Distance field of figure (+shoes, body cut away where the shoe covers it) -> /home/claude/work/pants/sdf-<fig>-<shoe>.npz"""
import sys,numpy as np; sys.path.insert(0,'/home/claude/work/shared')
from makaglb import load_rig
import trimesh
from scipy.spatial import cKDTree
W='/home/claude/work/pants/'
def field(V,F,G):
    m=trimesh.Trimesh(V,F,process=False); 
    while m.edges_unique_length.max()>.006 and len(m.faces)<400000:
        lo=m.edges_unique_length.max(); m=m.subdivide_to_size(.006); break
    c=m.triangles_center; n=m.face_normals; P=np.vstack([c,m.vertices]); N=np.vstack([n,m.vertex_normals]); d,i=cKDTree(P).query(G,workers=2,distance_upper_bound=.09); ok=np.isfinite(d); o=np.full(len(G),.09); q=G[ok]-P[i[ok]]; o[ok]=d[ok]*np.where((q*N[i[ok]]).sum(1)>=0,1,-1); return o
if __name__=='__main__':
    for fig in('tall','petite'):
        r=load_rig(fig); V,F=r['V'],r['F'].astype(int); h=.005; o=np.array([-.33,-.045,-.22]); hi=np.array([.33,1.20,.25]); n=((hi-o)/h).astype(int)+1
        G=np.stack(np.meshgrid(*[o[i]+h*np.arange(n[i]) for i in range(3)],indexing='ij'),-1).reshape(-1,3)
        arm=(abs(V[:,0])>.2)&(V[:,1]>.6)|(V[:,1]>1.27); keep=~arm[F].any(1); b=field(V,F[keep],G)
        s=np.load(f'/home/claude/work/shared/shoe-{fig}.npz'); sh=field(s['V'],s['F'].astype(int),G)
        yt=s['V'][:,1].max(); b2=np.where(G[:,1]<yt-.03,.09,b); t=np.clip((G[:,1]-(yt-.03))/.02,0,1); D=np.minimum(sh,b2)
        D=D.reshape(n).astype(np.float32); from scipy.ndimage import gaussian_filter; D=gaussian_filter(D,.7)
        np.savez(W+f'sdf-{fig}.npz',D=D,o=o.astype(np.float32),h=np.float32(h),n=n.astype(np.int32)); print(fig,n,D.min())
