"""Truth render in Blender Cycles: python3 cyc.py out.jpg --fig tall|petite --glb a.glb[:#hex][:nobody] ... [--views 0,35,90,180] [--focus x,y,z,height] [--px 700] [--s 40] [--nobody] [--clay]
Uses the maps named in <asset>.json next to a v2 glb if there is one. Angles are degrees round the figure, 0 = front. Views are tiled side by side."""
import bpy,sys,os,json,argparse,numpy as np; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from makaglb import read,load_rig
from mathutils import Vector
ap=argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--fig',default='tall'); ap.add_argument('--glb',nargs='*',default=[]); ap.add_argument('--views',default='0,35,90,180'); ap.add_argument('--focus'); ap.add_argument('--px',type=int,default=700); ap.add_argument('--s',type=int,default=40); ap.add_argument('--nobody',action='store_true'); ap.add_argument('--clay',action='store_true'); a=ap.parse_args()
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
lin=lambda h:[((c/12.92) if c<=.04045 else ((c+.055)/1.055)**2.4) for c in (int(h[i:i+2],16)/255 for i in(1,3,5))]
def mesh(n,V,F,mat,N=None,uvs={},ao=None):
    m=bpy.data.meshes.new(n); m.from_pydata(np.c_[V[:,0],-V[:,2],V[:,1]].tolist(),[],F.tolist()); L=F.ravel()
    for k,u in uvs.items(): l=m.uv_layers.new(name=k); l.data.foreach_set('uv',np.c_[u[L][:,0],1-u[L][:,1]].ravel().astype(np.float32))
    if N is not None: m.normals_split_custom_set_from_vertices(np.c_[N[:,0],-N[:,2],N[:,1]].tolist())
    else: m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool))
    m.materials.append(mat); o=bpy.data.objects.new(n,m); sc.collection.objects.link(o); return o
def mat(n,col,rough=.9,sheen=.3,maps={},base='',tile=None):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Sheen Weight'].default_value=sheen; b.inputs['Specular IOR Level'].default_value=.25
    if a.clay: b.inputs['Base Color'].default_value=(.6,.6,.6,1); return m
    def tex(f,uv,cs): t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(os.path.abspath(os.path.join(base,f)),check_existing=True); t.image.colorspace_settings.name=cs; u=nt.nodes.new('ShaderNodeUVMap'); u.uv_map=uv; nt.links.new(u.outputs[0],t.inputs[0]); return t
    c=None
    if maps.get('color'): c=tex(maps['color'],'uv1','sRGB').outputs[0]
    if maps.get('detail'):
        d=tex(maps['detail'],'uv1','Non-Color').outputs[0]; mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; mx.inputs[6].default_value=(*col,1)
        if c: nt.links.new(c,mx.inputs[6])
        nt.links.new(d,mx.inputs[7]); c=mx.outputs[2]
    if c: nt.links.new(c,b.inputs['Base Color'])
    if maps.get('rough'): nt.links.new(tex(maps['rough'],'uv1','Non-Color').outputs[0],b.inputs['Roughness'])
    if maps.get('alpha'): nt.links.new(tex(maps['alpha'],'uv1','Non-Color').outputs[0],b.inputs['Alpha'])
    if maps.get('nrm'): nm=nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map='uv1'; nt.links.new(tex(maps['nrm'],'uv1','Non-Color').outputs[0],nm.inputs['Color']); nt.links.new(nm.outputs[0],b.inputs['Normal'])
    return m
rig=load_rig(a.fig); allV=[]
if not a.nobody: mesh('body',rig['V'],rig['F'].astype(int),mat('skin',(.62,.36,.22),.55,0)); allV.append(rig['V'])
for g in a.glb:
    p,*o=g.split(':'); col=lin(next((x for x in o if x[0]=='#'),'#8a8a88')); js={}; q=os.path.splitext(p)[0]
    if os.path.exists(q+'.json'): js=json.load(open(q+'.json'))
    for d in read(p):
        P=js.get('parts',{}).get(d['name'],{}); uv={'uv0':d['TEXCOORD_0']} if 'TEXCOORD_0' in d else {}
        if 'TEXCOORD_1' in d: uv['uv1']=d['TEXCOORD_1']
        cc=col if P.get('tint',True) else lin(P.get('color','#ffffff')); mesh(d['name'],d['POSITION'],d['F'],mat(d['name'],cc,P.get('rough',.9),P.get('sheen',.3),P.get('maps',{}),os.path.dirname(p)),d.get('NORMAL'),uv); allV.append(d['POSITION'])
A=np.vstack(allV); 
if a.focus: fx,fy,fz,h=map(float,a.focus.split(','))
else: fx=fz=0; fy=(A[:,1].min()+A[:,1].max())/2; h=(A[:,1].max()-A[:,1].min())*1.06
fl=bpy.data.meshes.new('f'); fl.from_pydata([(-9,-9,0),(9,-9,0),(9,9,0),(-9,9,0)],[],[(0,1,2,3)]); fm=mat('fl',(.8,.78,.74),1,0); fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.8,.78,.74,1); fl.materials.append(fm); sc.collection.objects.link(bpy.data.objects.new('f',fl))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,.985,.96,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55
E_=bpy.data.objects.new('piv',None); sc.collection.objects.link(E_)
def light(loc,size,e):
    L=bpy.data.lights.new('l','AREA'); L.size=size; L.energy=e; o=bpy.data.objects.new('l',L); o.location=loc; o.rotation_euler=(Vector((0,0,1))-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.parent=E_; sc.collection.objects.link(o)
light((-2.2,-2.4,2.9),1.2,95); light((2.6,-2,1.6),2.2,28); light((.6,2.6,2.6),1.2,45)
cam=bpy.data.cameras.new('c'); cam.lens=85; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; asp=.62 if not a.focus else 1
R=sc.render; R.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=a.s; c.use_denoising=True; c.max_bounces=5; c.use_adaptive_sampling=True; R.resolution_y=a.px; R.resolution_x=int(a.px*asp); cam.sensor_fit='VERTICAL'; cam.sensor_height=24; sc.view_settings.view_transform='AgX'; R.image_settings.file_format='PNG'; R.threads_mode='AUTO'
import cv2; T=[]
for v in a.views.split(','):
    t=np.radians(float(v)); D=h*cam.lens/24; tgt=Vector((fx,-fz,fy)); co.location=tgt+Vector((np.sin(t)*D,-np.cos(t)*D,D*.03)); co.rotation_euler=(tgt-co.location).to_track_quat('-Z','Y').to_euler(); E_.rotation_euler=(0,0,t); R.filepath=f'/tmp/cyc-{os.getpid()}.png'; bpy.ops.render.render(write_still=True); T.append(cv2.imread(R.filepath)); os.remove(R.filepath)
cv2.imwrite(a.out,np.hstack(T),[1,92])
