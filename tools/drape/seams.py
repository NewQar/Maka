import numpy as np, trimesh, scipy.sparse as sp
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
def seam_pairs(PW,FW,maxd):
    m=trimesh.Trimesh(PW,FW,process=False)
    be=m.edges[trimesh.grouping.group_rows(m.edges_sorted,require_count=1)]; bv=np.unique(be)
    E=m.edges_unique; L=np.linalg.norm(PW[E[:,0]]-PW[E[:,1]],axis=1)
    Gr=sp.coo_matrix((np.r_[L,L],(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(len(PW),)*2).tocsr()
    t=cKDTree(PW[bv]); pairs=t.query_pairs(maxd,output_type='ndarray')
    if len(pairs)==0: return np.zeros((0,2),int)
    a=bv[pairs[:,0]]; b=bv[pairs[:,1]]
    A=(Gr>0).astype(np.int32); A2=A+A@A   # 1- and 2-ring neighbours
    near=np.asarray(A2[a,b]).ravel()>0
    return np.c_[a,b][~near]
if __name__=='__main__':
    d=np.load('hoodie-knit.npz')
    for md in (0.006,0.01,0.015,0.02):
        p=seam_pairs(d['PW'],d['FW'],md); print(md, len(p), len(np.unique(p)))
