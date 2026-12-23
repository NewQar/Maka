"""clay.py out.jpg in.npz[...] --views 0,90,180 [--focus x,y,z,h] : raw look at V/F npz files (keys P|V,F, optional C = colour id per tri). --body fig adds the figure."""
import bpy,sys,argparse,numpy as np,cv2,os
sys.path.insert(0,'/home/claude/work/shared'); from makaglb import load_rig
from mathutils import Vector
ap=argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('inp',nargs='+'); ap.add_argument('--views',default='0,35,90,180'); ap.add_argument('--focus'); ap.add_argument('--px',type=int,default=500); ap.add_argument('--s',type=int,default=12); ap.add_argument('--body'); ap.add_argument('--asp',type=float,default=.8); a=ap.parse_args()
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; al=[]
PAL=[(.55,.55,.55),(.8,.25,.2),(.2,.5,.8),(.25,.7,.3),(.85,.7,.2),(.6,.3,.7),(.2,.7,.7),(.9,.5,.2),(.4,.25,.1),(.9,.5,.7)]
def add(V,F,C=None,col=None):
    m=bpy.data.meshes.new('m'); m.from_pydata(np.c_[V[:,0],-V[:,2],V[:,1]].tolist(),[],F.tolist()); m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool))
    for c in ([col] if col else PAL):
        t=bpy.data.materials.new('x'); t.use_nodes=True; b=t.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=.85; m.materials.append(t)
    if C is not None and not col: m.polygons.foreach_set('material_index',(C%len(PAL)).astype(np.int32))
    sc.collection.objects.link(bpy.data.objects.new('m',m))
if a.body: r=load_rig(a.body); add(r['V'],r['F'].astype(int),col=(.62,.36,.22))
for p in a.inp:
    d=np.load(p,allow_pickle=True); V=d['P'] if 'P' in d.files else d['V']; add(V,d['F'],d['C'] if 'C' in d.files else None); al.append(V)
A=np.vstack(al)
if a.focus: fx,fy,fz,h=map(float,a.focus.split(','))
else: c=(A.min(0)+A.max(0))/2; fx,fy,fz=c; e=A.max(0)-A.min(0); h=max(e[1],max(e[0],e[2])/a.asp)*1.08
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=.5
E_=bpy.data.objects.new('p',None); sc.collection.objects.link(E_); E_.location=(fx,-fz,fy)
for loc,sz,e in(((-2.2,-2.4,1.9),1.2,110),((2.6,-2,.6),2.2,25),((.6,2.6,1.6),1.2,40)):
    L=bpy.data.lights.new('l','AREA'); L.size=sz; L.energy=e; o=bpy.data.objects.new('l',L); o.location=loc; o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.parent=E_; sc.collection.objects.link(o)
cam=bpy.data.cameras.new('c'); cam.lens=85; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
R=sc.render; R.engine='CYCLES'; sc.cycles.samples=a.s; sc.cycles.use_denoising=True; sc.cycles.max_bounces=3; R.resolution_y=a.px; R.resolution_x=int(a.px*a.asp); cam.sensor_fit='VERTICAL'; cam.sensor_height=24; sc.view_settings.view_transform='AgX'
T=[]
for v in a.views.split(','):
    if ':' in v: v,el=map(float,v.split(':'))
    else: v,el=float(v),2.
    t=np.radians(v); el=np.radians(el); D=h*cam.lens/24; tg=Vector((fx,-fz,fy)); co.location=tg+Vector((np.sin(t)*np.cos(el),-np.cos(t)*np.cos(el),np.sin(el)))*D; co.rotation_euler=(tg-co.location).to_track_quat('-Z','Y').to_euler(); E_.rotation_euler=(0,0,t); R.filepath=f'/tmp/clay-{os.getpid()}.png'; bpy.ops.render.render(write_still=True); T.append(cv2.imread(R.filepath)); os.remove(R.filepath)
cv2.imwrite(a.out,np.hstack(T),[1,92])
