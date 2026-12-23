"""lighter copy of the raw shoe (keeps UVs): shoe-lite.npz with a role per triangle"""
from shoeplace import *; import bpy, bmesh
import shoeplace
def deci(c,ratio):
    bpy.ops.wm.read_factory_settings(use_empty=True); me=bpy.data.meshes.new('a'); V=c['V'];F=c['F']
    u,inv=np.unique(V.round(6),axis=0,return_inverse=True); inv=inv.ravel(); G=inv[F]; ok=(G[:,0]!=G[:,1])&(G[:,1]!=G[:,2])&(G[:,0]!=G[:,2]); G=G[ok];F=F[ok]
    me.from_pydata(u.tolist(),[],G.tolist()); l=me.uv_layers.new(name='u'); l.data.foreach_set('uv',c['UV'][F].reshape(-1).astype(np.float32)); o=bpy.data.objects.new('a',me); bpy.context.scene.collection.objects.link(o)
    d=o.modifiers.new('d','DECIMATE'); d.ratio=ratio; d.use_collapse_triangulate=True; m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    P=np.array([v.co for v in m.vertices]); T=np.array([list(p.vertices) for p in m.polygons]); q=np.zeros(len(m.loops)*2,np.float32); m.uv_layers[0].data.foreach_get('uv',q); q=q.reshape(-1,2); T0=T.ravel(); k=np.c_[T0,(q*20000).round()]; uq,ix,iv=np.unique(k,axis=0,return_index=True,return_inverse=True)
    v=P[T0[ix]]; f=iv.ravel().reshape(-1,3); from scipy.spatial import cKDTree
    t=cKDTree(np.c_[c['V'],c['UV']*.3]); _,j=t.query(np.c_[v,q[ix]*.3]); return dict(V=v,F=f,UV=q[ix].astype(float),N=c['N'][j],role=c['role'])
if __name__=='__main__':
    R=dict(eyelet=.28,tape=.8,lace=.75,upper=.72,sole=.8,tongue=.7,heelpatch=1.0); V=[];F=[];U=[];N=[];L=[];n=0
    for c in comps():
        if c['role'] not in R: continue
        d=deci(c,R[c['role']]); V.append(d['V']);U.append(d['UV']);N.append(d['N']);F.append(d['F']+n);n+=len(d['V']);L+=[c['role']]*len(d['F']); print(c['role'],len(c['F']),'->',len(d['F']))
    np.savez('/home/claude/work/hatshoe/shoe-lite.npz',V=np.vstack(V),F=np.vstack(F),UV=np.vstack(U),N=np.vstack(N),role=np.array(L))
