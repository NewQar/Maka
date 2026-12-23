"""check: which way every connected sheet faces (front side = outside)"""
from common import *; from scipy.sparse.csgraph import connected_components; from scipy.sparse import coo_matrix
for f in sys.argv[1:]:
    for p in makaglb.read(OUT+f+'.glb'):
        V,F,N=p['POSITION'].astype(float),p['F'],p['NORMAL']; fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); agree=((fn*N[F[:,0]]).sum(1)>0).mean(); print(f,p['name'],'winding agrees with normals',agree.round(3),'mean normal y',N[:,1].mean().round(2))
