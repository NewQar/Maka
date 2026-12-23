"""Smallest uniform scale + shift that puts each hat over the hijab without the hijab showing through. Writes `hijab` into the petite JSON."""
from hatlib import *; from trimesh.ray.ray_pyembree import RayMeshIntersector
from scipy.optimize import minimize
new=OUT+'hijab-petite.glb'
if os.path.exists(new): q=[p for p in makaglb.read(new)]; o=np.cumsum([0]+[len(p['POSITION']) for p in q]); V=np.vstack([p['POSITION'] for p in q]).astype(float); F=np.vstack([p['F']+o[i] for i,p in enumerate(q)]); print('new hijab file')
else: z=np.load(W+'hijab-petite.npz'); V,F=z['V'],z['F']; print('old drawn hijab')
k=V[:,1]>1.45; f=F[k[F].all(1)]
for hat in ('cap','fitted','bucket'):
    P=[p for p in makaglb.read(OUT+f'{hat}-petite.glb') if p['name'] in('lining','sweatband')]; X=np.vstack([p['POSITION'] for p in P]).astype(float)
    top=1.752; piv=np.array([0,top-.11,.0565]); O=np.array([0,1.665,.052]); R=RayMeshIntersector(trimesh.Trimesh(V,f,process=False))
    th=np.linspace(-np.pi,np.pi,181); el=np.linspace(-.9,np.pi/2,90); T,E=np.meshgrid(th,el,indexing='ij'); D=np.stack([np.cos(E)*np.sin(T),np.sin(E),np.cos(E)*np.cos(T)],-1).reshape(-1,3)
    l,i,_=R.intersects_location(np.tile(O,(len(D),1)),D,multiple_hits=True); r=np.zeros(len(D)); np.maximum.at(r,i,np.linalg.norm(l-O,axis=1)); rh=RegularGridInterpolator((th,el),r.reshape(T.shape),bounds_error=False,fill_value=None)
    def clr(q):
        Y=piv+(X-piv)*[q[0],q[0]*q[3] if len(q)>3 else q[0],q[0]]+[0,q[1],q[2]]; d=Y-O; n=np.linalg.norm(d,axis=1); return n-rh(np.stack([np.arctan2(d[:,0],d[:,2]),np.arcsin(np.clip(d[:,1]/n,-1,1))],-1))
    c0=clr([1.09,.006,0]); print(hat,'stage now (1.09): min mm',(c0.min()*1000).round(1),'share under 0:',(c0<0).mean().round(3))
    best=min((minimize(lambda q:9e9 if not(1<=q[0]<=1.3 and abs(q[1])<.03 and abs(q[2])<.02) else (q[0]-1)*1.0+abs(q[1])*2+abs(q[2])*2+np.mean(np.maximum(.002-clr(q),0)**2)**.5*400,[s0,y0,0],method='Nelder-Mead',options=dict(maxiter=500)) for s0 in(1.1,1.2) for y0 in(.005,.03)),key=lambda r:r.fun); c=clr(best.x); print('   best scale,dy,dz',best.x.round(4),'min mm',(c.min()*1000).round(1),'share<0',(c<0).mean().round(4))
    print('   JSON hijab =',dict(scale=round(float(best.x[0]),4),dy=round(float(best.x[1]),4),dz=round(float(best.x[2]),4)))
    if os.path.exists(new):
        for jf in [f'{hat}-petite.json']+(['cap-tumpal-petite.json'] if hat=='cap' else []): j=json.load(open(OUT+jf)); j['hijab']=dict(scale=round(float(best.x[0]),4),dy=round(float(best.x[1]),4),dz=round(float(best.x[2]),4)); json.dump(j,open(OUT+jf,'w'),indent=1)
