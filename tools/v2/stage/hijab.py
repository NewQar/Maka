"""The woman's tudung (hijab) as real cloth: snug round the face, gathered and pinned under the chin, soft folds.
  python3 hijab.py drape out.glb tee.glb ...   over tees: falls on the upper chest and lies flat on the upper back
  python3 hijab.py tuck  out.glb               for hoodies and collars: wrapped at the neck, ends inside the garment
The shape and its folds are laid out by hand (profile + folds that fan out from the pin), so it looks the same every time.
SETTLE=1 adds a cloth settle in Blender (off: it stretched the light cloth). Needs bpy, scipy, the shared rig."""
import sys,os,json,numpy as np; sys.path.insert(0,'/home/claude/work/shared')
from makaglb import load_rig,write,read
import bpy; from mathutils.bvhtree import BVHTree; from mathutils import Vector; from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter,maximum_filter,map_coordinates as mc
MODE,OUT=sys.argv[1:3]; TOPS=sys.argv[3:]; DR=MODE=='drape'; rig=load_rig('petite'); V=rig['V'].astype(float); F=rig['F'].astype(int); cz=.02; NC,NR=240,88
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); unit=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
# outline of what it lies on: radius by angle (0 = front) and height
YS=np.arange(1.56,1.12,-.008); NA=120; pts=[V[(V[:,1]>1.1)&(V[:,1]<1.57)&(abs(V[:,0])<.25)]]+[d['POSITION'][d['POSITION'][:,1]>1.1].astype(float) for t in TOPS for d in read(t)]
def outline(p):
    p=p[abs(p[:,0])<.26]; ai=((np.arctan2(p[:,0],p[:,2]-cz)/(2*np.pi)%1)*NA).astype(int)%NA; E=np.zeros((len(YS),NA)); h=np.round((1.56-p[:,1])/.008).astype(int); k=(h>=0)&(h<len(YS)); np.maximum.at(E,(h[k],ai[k]),np.hypot(p[:,0],p[:,2]-cz)[k]); return maximum_filter(E,(3,5),mode=('nearest','wrap'))
EN=outline(np.vstack(pts)); EN=np.maximum(EN,gaussian_filter(EN,(1.5,2),mode=('nearest','wrap'))); a_=np.arange(NA)/NA*2*np.pi
# the neck: cloth hangs from chin and nape instead of sinking into the neck
ch=np.cos(a_); nk=np.interp(YS[::-1],[1.12,1.40,1.46,1.50,1.56],[0,0,1,1,1])[::-1][:,None]*np.where(ch>0,.070+.022*ch,.070-.004*ch); EN=np.maximum(EN,nk); EN=gaussian_filter(EN,(2.2,2.5),mode=('nearest','wrap'))
env=lambda t,y:mc(EN,[np.clip((1.56-y)/.008,0,len(YS)-1),(t/(2*np.pi)%1)*NA],order=1,mode='grid-wrap')
# face opening, on the figure's own face
ph=np.linspace(0,2*np.pi,NC,endpoint=False); C=np.array([0,1.645,.052]); A=np.array([.083,.117,.104]); bv=BVHTree.FromPolygons(V.tolist(),F.tolist()); x0=.054*np.sin(ph)*(1-.10*np.cos(ph)); y0=1.631+.093*np.cos(ph); z0=[]
for x,y in zip(x0,y0): h=bv.ray_cast(Vector((x,y,.6)),Vector((0,0,-1)))[0]; z0.append(max(h.z if h else 0,.075,.116*float(np.cos(ph[len(z0)])<-.80)))
k=np.ones(11)/11; z0=np.convolve(np.r_[z0[-5:],z0,z0[:5]],k,'valid')+.004; p0=np.c_[x0,y0,z0]; u0=unit((p0-C)/A)
f=ph/np.pi; f=np.where(f<=1,f,2-f); sg=np.where(ph<=np.pi,1,-1); th=np.pi*(1-f)**.95; ta=th*sg                     # 0 = front (chin), pi = back
el0=np.arcsin(np.clip(u0[:,1],-1,1)); el=np.minimum(-.62,el0-.10); uE=np.c_[np.sin(ta)*np.cos(el),np.sin(el),np.cos(ta)*np.cos(el)]; uM=unit(u0*.7+uE*.7+np.c_[0*f,1.5*np.maximum(0,np.cos(ph)),0*f])
def sl(a,b,t): w=np.arccos(np.clip((a*b).sum(-1,keepdims=True),-1,1)); s=np.maximum(np.sin(w),1e-6); return (np.sin((1-t)*w)*a+np.sin(t*w)*b)/s
P=[p0]
for t in np.linspace(0,1,48)[1:]: q=unit(sl(sl(u0,uM,t),sl(uM,uE,t),t)); g=min(1,t*6); P.append((C+q*A)*g+(p0+(q-u0)*A)*(1-g))
P=np.array(P); e=P[-1]; re=np.hypot(e[:,0],e[:,2]-cz); te=np.arctan2(e[:,0],e[:,2]-cz); c_=np.cos(ta); s_=np.abs(np.sin(ta))
hem=(np.where(c_>0,1.268+.178*s_**2.6,1.300+.146*s_**2.6)+.010*np.sin(ta+.6)) if DR else np.full(NC,1.432)+.022*s_    # front and back low, short on the shoulders
L=[]
if DR:   # over a tee: follow the tee itself (seen from a point inside the chest, so shoulders, chest and back are all covered evenly)
    VV=[V[V[:,1]<1.50]]; idx=np.full(len(V),-1); idx[V[:,1]<1.50]=np.arange((V[:,1]<1.50).sum()); FF=[idx[F][(idx[F]>=0).all(1)]]; o=len(VV[0])
    for t in TOPS:
        for d in read(t): VV.append(d['POSITION'].astype(float)); FF.append(d['F'].astype(int)+o); o+=len(VV[-1])
    tb=BVHTree.FromPolygons(np.vstack(VV).tolist(),np.vstack(FF).tolist()); O=np.array([0,1.36,cz]); BE=np.radians(np.linspace(-48,62,56)); RH=np.zeros((56,NA))
    for i,b in enumerate(BE):
        for j,t in enumerate(a_): q=np.array([np.sin(t)*np.cos(b),np.sin(b),np.cos(t)*np.cos(b)]); h=tb.ray_cast(Vector((O+q*.7).tolist()),Vector((-q).tolist()))[0]; RH[i,j]=np.linalg.norm(np.array(h)-O) if h is not None else .1
    RH=np.maximum(gaussian_filter(RH,(1.2,1.6),mode=('nearest','wrap')),RH*.995); RH=gaussian_filter(RH,(.8,1.2),mode=('nearest','wrap')); rho=lambda t,b:mc(RH,[np.clip((b-BE[0])/(BE[1]-BE[0]),0,55),(t/(2*np.pi)%1)*NA],order=1,mode='grid-wrap')
    yn=1.484; rn=env(te,np.full(NC,yn))+.004; bn=np.arctan2(yn-O[1],rn)
    # where it ends: a soft rounded front to the upper chest, a shallower one on the back, never out over the arms
    bg=np.linspace(0,1,160)[:,None]*(np.radians(-46)-bn)+bn; tt=np.repeat(te[None],160,0); rr=rho(tt,bg); px=np.abs(rr*np.cos(bg)*np.sin(tt)); py=O[1]+rr*np.sin(bg); fr=np.cos(te)>0; dep=np.where(fr,.205+.012*np.sin(te*1.3+.5),.165); far=(px/np.where(fr,.150,.142))**2.4+np.maximum((1.475-py)/dep,0)**2.4
    bh=bg[np.where((far>1).any(0),(far>1).argmax(0),159),np.arange(NC)]; bh=gaussian_filter(bh,5,mode='wrap')
for t in np.linspace(0,1,64)[1:]:
    if DR:
        if t<.22: u=t/.22; y=e[:,1]*(1-u)+yn*u; r=re*(1-sm(0,1,u))+rn*sm(0,1,u); L.append(np.c_[r*np.sin(te),y,cz+r*np.cos(te)])
        else: u=(t-.22)/.78; b=bn*(1-u)+bh*u; r=(rho(te,b)+.005)*sm(0,.30,u)+np.hypot(rn,yn-O[1])*(1-sm(0,.30,u)); L.append(np.c_[r*np.cos(b)*np.sin(te),O[1]+r*np.sin(b),cz+r*np.cos(b)*np.cos(te)])
        continue
    y=e[:,1]*(1-t)+hem*t; a=te+(ta-te)*sm(0,.4,t)*0+0; r=env(te,y)+(.004+.004*sm(1.44,1.36,y) if DR else .003); m=sm(0,.055,e[:,1]-y); L.append(np.c_[(re*(1-m)+r*m)*np.sin(te),y,cz+(re*(1-m)+r*m)*np.cos(te)])
P=np.concatenate([P,np.array(L)]); Q=np.zeros((NR,NC,3)); S=np.zeros((NR,NC))
for c in range(NC): l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,c],axis=0),axis=1))]; s=np.linspace(0,l[-1],NR); S[:,c]=s; Q[:,c]=np.stack([np.interp(s,l,P[:,c,k]) for k in range(3)],1)
for _ in range(16 if DR else 6): H=Q.copy(); H[1:-1]=(Q[:-2]+Q[2:]+np.roll(Q,1,1)[1:-1]+np.roll(Q,-1,1)[1:-1])/4; Q[3:-1]=H[3:-1]
# folds. Each one starts at the pin under the chin (front) or at the nape (back) and opens on the way down.
T=np.arctan2(Q[...,0],Q[...,2]-cz); Y=Q[...,1]; bump=lambda d,w:np.exp(-np.abs(d/w)**1.7); wrap=lambda a:np.arctan2(np.sin(a),np.cos(a)); D=np.zeros((NR,NC)); down=sm(1.515,1.33,Y)
for a0,a1,w,h in [(-.10,-1.02,.105,.011),(-.05,-.62,.10,.015),(-.02,-.27,.085,.013),(.03,.10,.095,.017),(.07,.47,.10,.013),(.10,.86,.11,.015),(.16,1.25,.11,.009)]: D+=h*bump(wrap(T-(a0+(a1-a0)*down**.75)),w*(.45+.75*down))*sm(1.535,1.45,Y)*(.85 if DR else .75)
for a1,w,h in [(2.35,.13,.006),(2.85,.12,.008),(-2.95,.13,.007),(-2.45,.13,.006)]: D+=h*bump(wrap(T-a1),w)*sm(1.53,1.38,Y)
# soft swags: the cloth pulled from cheek to cheek under the chin
for yc,dp,h in [(1.535,.030,.0045),(1.512,.040,.0055),(1.484,.048,.0055)]: yy=yc-dp*np.maximum(0,np.cos(T*.95))**1.4+.022*np.sin(T)*.6; D+=h*np.exp(-((Y-yy)/.0075)**2)*sm(1.75,.9,np.abs(T))
# gentle pulls from the temples back over the head
hd=sm(1.56,1.60,Y); D+=hd*.0016*np.sin(Y*95+np.cos(T)*5)*sm(.6,1.4,np.abs(T))*sm(3.1,2.2,np.abs(T))
# the free end laid across the front: one clear diagonal edge
if DR: ed=wrap(T-(.06+.80*sm(1.52,1.27,Y)**.85)); D+=.0055*sm(-.012,.012,-ed)*np.exp(-np.maximum(-ed,0)/.55)*sm(1.525,1.49,Y)*(np.abs(T)<1.6)
# never inside the skin: chin, jaw and neck keep a few millimetres of air
VN=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); BN=np.zeros_like(V); [np.add.at(BN,F[:,k],VN) for k in range(3)]; BN=unit(BN); BN*=np.sign((BN*(V-V.mean(0))).sum(1).mean()); kd=cKDTree(V)
def clear(G,m=.005):
    for _ in range(4): X=G.reshape(-1,3); d,i=kd.query(X); s=((X-V[i])*BN[i]).sum(1); p=np.where((X[:,1]>1.40)&(d<.04),np.maximum(m-s,0),0).reshape(G.shape[:2]); p=np.maximum(p,gaussian_filter(p,2,mode=('nearest','wrap'))); G=G+BN[i].reshape(G.shape)*p[...,None]
    return G
def grid_n(G): du=np.roll(G,-1,1)-np.roll(G,1,1); dv=np.gradient(G,axis=0); return unit(np.cross(du,dv))
Q=clear(Q); N=grid_n(Q); N*=np.sign(((Q-Q.mean((0,1)))*N).sum(2).mean()); G=clear(Q+N*D[...,None],.004 if DR else .003)
if DR:   # and never inside the tee: 4 mm of air everywhere, eased in so nothing shows
    for _ in range(3):
        X=G.reshape(-1,3); q=unit(X-O); p=np.zeros(len(X))
        for i in np.where(X[:,1]<1.475)[0]:
            h=tb.ray_cast(Vector((O+q[i]*.7).tolist()),Vector((-q[i]).tolist()))[0]
            if h is not None: p[i]=max(0,np.linalg.norm(np.array(h)-O)+.004-np.linalg.norm(X[i]-O))
        p=p.reshape(NR,NC); p=np.maximum(p,gaussian_filter(p,3,mode=('nearest','wrap'))); G=G+q.reshape(G.shape)*p[...,None]
if os.environ.get('SETTLE','0')=='1' and DR:
    import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; z=lambda a:np.c_[a[:,0],-a[:,2],a[:,1]].tolist(); g=G[::2,::3]; nr,nc=g.shape[:2]
    def ob(n,V,F): m=bpy.data.meshes.new(n); m.from_pydata(z(V),[],F.tolist()); o=bpy.data.objects.new(n,m); sc.collection.objects.link(o); return o
    def quads(r,c): i=(np.arange(r-1)[:,None]*c+np.arange(c)).ravel(); j=(np.arange(r-1)[:,None]*c+(np.arange(c)+1)%c).ravel(); return np.c_[i,j,j+c,i+c]
    B=np.stack([EN*np.sin(a_),np.repeat(YS[:,None],NA,1),cz+EN*np.cos(a_)],2); en=ob('e',B.reshape(-1,3),quads(len(YS),NA)); en.modifiers.new('c','COLLISION'); en.collision.thickness_outer=.002; en.collision.cloth_friction=25
    co=ob('h',g.reshape(-1,3),quads(nr,nc)); vg=co.vertex_groups.new(name='pin'); gy=g[...,1].ravel(); w=np.clip(sm(1.46,1.53,gy)+.02,0,1); [vg.add([i],float(w[i]),'REPLACE') for i in range(len(w))]
    m=co.modifiers.new('cloth','CLOTH'); s=m.settings; h=m.collision_settings; s.quality=5; s.mass=.12; s.air_damping=3; s.tension_stiffness=s.compression_stiffness=12; s.shear_stiffness=3; s.bending_stiffness=.05; s.bending_damping=.5; s.vertex_group_mass='pin'; h.distance_min=.002; h.use_self_collision=False; sc.frame_end=22; m.point_cache.frame_end=22
    for f_ in range(1,23): sc.frame_set(f_)
    ev=co.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; a=np.zeros(len(ev.vertices)*3,np.float32); ev.vertices.foreach_get('co',a); a=a.reshape(-1,3); X=np.c_[a[:,0],a[:,2],-a[:,1]].reshape(nr,nc,3); d=X-g; print('settled: mean %.1f mm, most %.1f mm'%(np.linalg.norm(d,axis=2).mean()*1e3,np.linalg.norm(d,axis=2).max()*1e3))
    ii,jj=np.meshgrid(np.arange(NR)/2,np.arange(NC)/3,indexing='ij'); G=G+np.stack([mc(gaussian_filter(d[...,k],1,mode=('nearest','wrap')),[np.clip(ii,0,nr-1),jj],order=1,mode='grid-wrap') for k in range(3)],2)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'hijab_post.py')).read())
