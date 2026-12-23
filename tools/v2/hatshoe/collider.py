"""First deliverable: the light shoe shape for the pants/stage workers, plus SHOES.md numbers."""
from shoeplace import *; import bpy, json
SH='/home/claude/work/shared/'
def shoe_parts(fig,skip=('heelloop','patch','eyelet')):
    cfg=CFG[fig]; return [dict(c,P=to_fig(bend(c['V'],cfg,c['role']),cfg)) for c in comps() if c['role'] not in skip]
def hull(fig):
    P=[];F=[];n=0
    for c in shoe_parts(fig,('heelloop','patch','eyelet','lace','tape')): P.append(c['P']);F.append(c['F'][:,::-1]+n);n+=len(c['P'])
    # ankle/sock plug: body from the insole up to the collar + 2 mm, so cloth never drops into the opening
    r=makaglb.load_rig(fig); B,BF=r['V'],r['F'].astype(int); vn=trimesh.Trimesh(B,BF,process=False).vertex_normals; top=.17 if fig=='tall' else .15
    k=(B[:,1]<top)&(B[:,0]>0); f=BF[k[BF].all(1)]; q,ix=np.unique(f.ravel(),return_inverse=True); Q=B[q]+vn[q]*.002*ss(0,.06,B[q,1])[:,None]; ac=Q[abs(Q[:,1]-.12)<.02][:,[0,2]].mean(0); Q[:,[0,2]]=ac+(Q[:,[0,2]]-ac)*(.45+.55*ss(.03,.085,Q[:,1]))[:,None]; tf=ix.reshape(-1,3); e=np.sort(np.r_[tf[:,:2],tf[:,1:],tf[:,[2,0]]],1); u,c=np.unique(e,axis=0,return_counts=True); u=u[c==1]; E=np.r_[tf[:,:2],tf[:,1:],tf[:,[2,0]]]; bs=set(map(tuple,u)); cap=[(b,a,len(Q)) for a,b in E.tolist() if (min(a,b),max(a,b)) in bs]; Q=np.r_[Q,[Q[np.unique(u)].mean(0)]]; P.append(Q);F.append(np.r_[tf,np.array(cap)]+n)
    bpy.ops.wm.read_factory_settings(use_empty=True); me=bpy.data.meshes.new('a'); me.from_pydata(np.vstack(P).tolist(),[],np.vstack(F).tolist()); o=bpy.data.objects.new('a',me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active=o
    m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=.0035; s=o.modifiers.new('s','LAPLACIANSMOOTH'); s.iterations=2; s.lambda_factor=.5; d=o.modifiers.new('d','DECIMATE'); d.ratio=1
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); nf=len(ev.data.polygons)*2; d.ratio=2600/nf; dg=bpy.context.evaluated_depsgraph_get(); t=trimesh.Trimesh(*(lambda q:(np.array([v.co for v in q.vertices]),np.array([p for f in q.polygons for p in ([list(f.vertices)] if len(f.vertices)==3 else [[f.vertices[0],f.vertices[1],f.vertices[2]],[f.vertices[0],f.vertices[2],f.vertices[3]]])])))(o.evaluated_get(dg).data))
    c=max(t.split(only_watertight=False),key=lambda c:len(c.faces)); 
    if c.volume<0: c.invert()
    return c
if __name__=='__main__':
    for fig in CFG:
        h=hull(fig); V=np.asarray(h.vertices);F=np.asarray(h.faces); n=len(V); VV=np.r_[V,V*[-1,1,1]]; FF=np.r_[F,F[:,::-1]+n]
        np.savez(SH+f'shoe-{fig}.npz',V=VV.astype(np.float32),F=FF.astype(np.int32),lift=CFG[fig]['lift']); print(fig,VV.shape,FF.shape,'watertight',h.is_watertight,V.min(0).round(4),V.max(0).round(4))
        sh=[c for c in shoe_parts(fig) if c['role'] in('upper','tongue','tape','sole')]
        for c in sh: print('  ',c['role'],c['P'].min(0).round(4),c['P'].max(0).round(4))
