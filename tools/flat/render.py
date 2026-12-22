# usage: render.py name out  [samples] -- studio cut-out of one garment, straight from the front, 1 px = 1/PXM m
import bpy,sys,numpy as np,json,os
from mathutils import Vector
name,out,sm=sys.argv[1],sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 48
C=json.load(open('/tmp/cut/s/conf.json'))[name]; PXM=float(os.environ.get('PXM',C.get('pxm',1100)))
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
d=np.load('/tmp/cut/g/k-'+C.get('src',name)+'.npz'); V=d['V']*C.get('s',1); F=d['F']; UV=d['UV']; M=d['M']
rx,ry,rz=[np.radians(a) for a in C.get('rot',[0,0,0])]
def R(ax,a):
    c,s=np.cos(a),np.sin(a); m=np.eye(3); i,j=[(1,2),(2,0),(0,1)][ax]; m[i,i]=c;m[j,j]=c;m[i,j]=-s;m[j,i]=s; return m
V=V@(R(0,rx)@R(1,ry)@R(2,rz)).T
copies=[(V,F,UV,M)]
if C.get('mirror'):
    dx=C['mirror']; a=V+[dx,0,0]; b=V*[-1,1,1]-[dx,0,0]; copies=[(a,F,UV,M),(b,F[:,::-1],UV,M)]
def img(p,cs='Non-Color'):
    i=bpy.data.images.load(p); i.colorspace_settings.name=cs; return i
def mat(kind,c):
    m=bpy.data.materials.new(kind); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']; b.inputs['Roughness'].default_value=c.get('rough',.85)
    if PASS=='a': b.inputs['Base Color'].default_value=(.8,.8,.8,1); b.inputs['Specular IOR Level'].default_value=0
    else: b.inputs['Base Color'].default_value=(0,0,0,1); b.inputs['Specular IOR Level'].default_value=c.get('spec',.35); b.inputs['Sheen Weight'].default_value=c.get('sheen',.25); b.inputs['Sheen Roughness'].default_value=.5
    if PASS=='m':
        e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=(0,0,0,1) if c.get('fix') else (1,1,1,1); l.new(e.outputs[0],n['Material Output'].inputs[0])
        if c.get('msk'):
            t=n.new('ShaderNodeTexImage'); t.image=img(c['msk']); u=n.new('ShaderNodeUVMap'); u.uv_map='uv'; l.new(u.outputs[0],t.inputs[0]); l.new(t.outputs[0],e.inputs[0])
        return m
    if c.get('fix') and PASS=='a': b.inputs['Base Color'].default_value=(c['fix'],)*3+(1,)
    if c.get('nrm'):
        t=n.new('ShaderNodeTexImage'); t.image=img(c['nrm']); mp=n.new('ShaderNodeMapping'); u=n.new('ShaderNodeUVMap'); u.uv_map='uv'; k=c.get('tile',1); mp.inputs['Scale'].default_value=(k,k,k); nm=n.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=c.get('ns',.6); nm.uv_map='uv'
        l.new(u.outputs[0],mp.inputs[0]); l.new(mp.outputs[0],t.inputs[0]); l.new(t.outputs[0],nm.inputs['Color']); l.new(nm.outputs[0],b.inputs['Normal'])
    if c.get('bmp'):
        t=n.new('ShaderNodeTexImage'); t.image=img(c['bmp']); u=n.new('ShaderNodeUVMap'); u.uv_map='uv'; mp=n.new('ShaderNodeMapping'); k=c.get('tile',1); mp.inputs['Scale'].default_value=(k,k,k); bm=n.new('ShaderNodeBump'); bm.inputs['Strength'].default_value=c.get('bs',.4); bm.inputs['Distance'].default_value=.001; l.new(u.outputs[0],mp.inputs[0]); l.new(mp.outputs[0],t.inputs[0]); l.new(t.outputs[0],bm.inputs['Height']); l.new(bm.outputs[0],b.inputs['Normal'])
    if c.get('alb') and PASS=='a':
        t=n.new('ShaderNodeTexImage'); t.image=img(c['alb'],'sRGB'); u=n.new('ShaderNodeUVMap'); u.uv_map='uv'; l.new(u.outputs[0],t.inputs[0]); l.new(t.outputs[0],b.inputs['Base Color'])
    return m
def build():
    for o in list(bpy.data.objects):
        if o.type=='MESH': bpy.data.objects.remove(o)
    ms=[mat('m%d'%i,c) for i,c in enumerate(C['mats'])]
    for (v,f,uv,mm) in copies:
        keep=np.isin(mm,C['hide'],invert=True) if 'hide' in C else np.ones(len(f),bool); f2,m2=f[keep],mm[keep]
        me=bpy.data.meshes.new('g'); v2=np.c_[v[:,0],-v[:,2],v[:,1]]; me.vertices.add(len(v2)); me.vertices.foreach_set('co',v2.ravel().astype(np.float32)); me.loops.add(len(f2)*3); me.loops.foreach_set('vertex_index',f2.ravel().astype(np.int32)); me.polygons.add(len(f2)); me.polygons.foreach_set('loop_start',np.arange(0,len(f2)*3,3,dtype=np.int32)); 
        for m in ms: me.materials.append(m)
        me.polygons.foreach_set('material_index',np.minimum(m2,len(ms)-1).astype(np.int32)); me.update(calc_edges=True); l=me.uv_layers.new(name='uv'); l.data.foreach_set('uv',uv[f2.ravel()].ravel().astype(np.float32)); me.validate(); me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool)); me.update()
        o=bpy.data.objects.new('g',me); sc.collection.objects.link(o)
        if C.get('weld',1):
            w=o.modifiers.new('w','WELD'); w.merge_threshold=1e-5
A=np.vstack([c[0] for c in copies]); lo,hi=A.min(0),A.max(0); pad=.02; x0=max(-lo[0],hi[0])+pad; W=2*x0; H=hi[1]-lo[1]+2*pad; cy=(lo[1]+hi[1])/2
sc.render.engine='CYCLES'; cy_=sc.cycles; cy_.device='CPU'; cy_.samples=sm; cy_.use_adaptive_sampling=True; cy_.adaptive_threshold=.02; cy_.max_bounces=5; cy_.diffuse_bounces=4; sc.render.film_transparent=True
try: cy_.use_denoising=True; cy_.denoiser='OPENIMAGEDENOISE'
except Exception as e: print('denoise',e)
sc.render.resolution_x=round(W*PXM); sc.render.resolution_y=round(H*PXM); sc.view_settings.view_transform='Raw'; sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_depth='16'; sc.render.image_settings.color_mode='RGBA'
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=max(W,H); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); co.location=(0,-6,cy); co.rotation_euler=(np.pi/2,0,0); sc.camera=co
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.42
def light(loc,size,e):
    L=bpy.data.lights.new('l','AREA'); L.size=size; L.energy=e; o=bpy.data.objects.new('l',L); o.location=loc; o.rotation_euler=(Vector((0,0,cy))-Vector(loc)).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
light((-1.9,-1.9,cy+1.7),.9,62); light((2.2,-2.0,cy+.5),2.0,13); light((0,1.2,cy+2.2),1.2,18)
HASM=any(c.get('msk') or c.get('fix') for c in C['mats'])
for PASS in ('abm' if HASM else 'ab'):
    build(); cy_.samples=16 if PASS=='m' else sm; sc.render.filepath=f'/tmp/cut/r/{out}-{PASS}.exr'; bpy.ops.render.render(write_still=True)
json.dump(dict(m=HASM,w=sc.render.resolution_x,h=sc.render.resolution_y,pxm=PXM,x0=-W/2,y1=cy+H/2),open(f'/tmp/cut/r/{out}.json','w'))
