# Real cloth simulation in Blender (headless): the body grows from the shrunk start shape to the normal mannequin
# while the garment falls and settles on it with gravity and collisions.
import sys, time, numpy as np, bpy
import os; G=sys.argv[1]; G=G if os.environ.get('FIG','tall')=='tall' else G+'-'+os.environ['FIG']; GROW=int(sys.argv[2]) if len(sys.argv)>2 else 24; END=GROW+int(sys.argv[3]) if len(sys.argv)>3 else GROW+20
d=np.load(f'/tmp/drape/{G}.npz')
toB=lambda a: np.c_[a[:,0],-a[:,2],a[:,1]]; fromB=lambda a: np.c_[a[:,0],a[:,2],-a[:,1]]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=END
def mk(name,V,F):
    me=bpy.data.meshes.new(name); me.from_pydata(toB(V).tolist(),[],F.tolist()); me.update()
    ob=bpy.data.objects.new(name,me); sc.collection.objects.link(ob); return ob
body=mk('body',d['body'],d['bodyF'])
body.shape_key_add(name='Basis'); k=body.shape_key_add(name='start')
k.data.foreach_set('co',toB(d['start']).ravel().astype(np.float32))
k.value=1.0; k.keyframe_insert('value',frame=1); k.value=0.0; k.keyframe_insert('value',frame=GROW)
col=body.modifiers.new('col','COLLISION'); body.collision.thickness_outer=0.006; body.collision.thickness_inner=0.002; body.collision.cloth_friction=2
cl=mk('cloth',d['PW'],d['FW'])
if 'REST' in d.files:   # natural shape the cloth wants to return to
    cl.shape_key_add(name='Basis'); rk=cl.shape_key_add(name='rest'); rk.data.foreach_set('co',toB(d['REST']).ravel().astype(np.float32))
PIN=float(os.environ.get('PIN_TOP','0'))
if PIN:   # hold the waistband where it is (an elastic waist), so the garment can't slide down
    vg=cl.vertex_groups.new(name='pin'); top=d['PW'][:,1].max(); idxs=np.where(d['PW'][:,1]>top-PIN)[0].tolist(); vg.add(idxs,1.0,'REPLACE')
m=cl.modifiers.new('cloth','CLOTH'); s=m.settings; c=m.collision_settings
s.quality=6
if PIN: s.vertex_group_mass='pin'
if 'REST' in d.files: s.rest_shape_key=cl.data.shape_keys.key_blocks['rest']
s.mass=0.25; s.air_damping=2.0
s.tension_stiffness=12; s.compression_stiffness=12; s.shear_stiffness=4; s.bending_stiffness=1.0
s.tension_damping=5; s.compression_damping=5; s.shear_damping=5
c.collision_quality=6; c.distance_min=0.004; c.use_self_collision=False
ew=s.effector_weights; ew.gravity=0.0; ew.keyframe_insert('gravity',frame=1); ew.gravity=1.0; ew.keyframe_insert('gravity',frame=GROW)
m.point_cache.frame_start=1; m.point_cache.frame_end=END
t=time.time()
for f in range(1,END+1):
    sc.frame_set(f)
    if f%5==0: print('frame',f,round(time.time()-t),'s',flush=True)
dg=bpy.context.evaluated_depsgraph_get(); ev=cl.evaluated_get(dg).data
out=np.zeros(len(ev.vertices)*3,np.float32); ev.vertices.foreach_get('co',out)
np.save(f'/tmp/drape/{G}_out.npy', fromB(out.reshape(-1,3)))
print('done', round(time.time()-t),'s')
