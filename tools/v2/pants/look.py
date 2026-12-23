"""quick look by ray casting (embree), no Blender: python3 look.py out.jpg fig file(.npz V,F | .glb) [views] [px] [cx,cy,h] [--maps]   shows shape + soft shadow; with --maps the UV1 maps from the json next to the glb"""
import sys,os,json,numpy as np,cv2; sys.path.insert(0,'/home/claude/work/shared')
from makaglb import load_rig,read
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector
nz=lambda a:a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-12)
def vn(V,F):
    n=np.zeros_like(V); fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
    for k in range(3): np.add.at(n,F[:,k],fn)
    return nz(n)
def samp(im,uv):
    n=len(uv); m=int(np.ceil(n/8000))*8000; u=np.zeros((m,2),np.float32); u[:n]=uv; return cv2.remap(im,(u[:,0]*im.shape[1]-.5).reshape(-1,8000),(u[:,1]*im.shape[0]-.5).reshape(-1,8000),cv2.INTER_LINEAR).reshape(m,3)[:n].astype(float)
def main():
    a=[x for x in sys.argv[1:] if x!='--maps']; maps='--maps' in sys.argv; out,fig,f=a[:3]; views=[float(v) for v in (a[3] if len(a)>3 else '0,35,90,180').split(',')]; px=int(a[4]) if len(a)>4 else 800; cx,cy,h=[float(v) for v in a[5].split(',')] if len(a)>5 else (0,.55,1.25)
    r=load_rig(fig); s=np.load(f'/home/claude/work/shared/shoe-{fig}.npz'); it=[(r['V'],r['F'].astype(int),None,(150,170,215),None,None),(s['V'].astype(float),s['F'].astype(int),None,(235,235,235),None,None)]
    if f.endswith('.npz'): d=np.load(f); it.append((d['V'].astype(float),d['F'].astype(int),None,(205,190,175),None,None))
    else:
        js=json.load(open(f[:-4]+'.json')) if maps else {}
        for p in read(f):
            P=js.get('parts',{}).get(p['name'],{}); m={k:cv2.imread(os.path.join(os.path.dirname(f),v)) for k,v in P.get('maps',{}).items()}; c=P.get('color','#b87a4f' if p['name']=='trim' else '#aebecd'); c=tuple(int(c[i:i+2],16) for i in(5,3,1)); it.append((p['POSITION'].astype(float),p['F'],p['NORMAL'].astype(float),c,p.get('TEXCOORD_1'),m))
    V=np.vstack([i[0] for i in it]); o=np.cumsum([0]+[len(i[0]) for i in it]); F=np.vstack([i[1]+k for i,k in zip(it,o)]); N=np.vstack([i[2] if i[2] is not None else vn(i[0],i[1]) for i in it]); own=np.repeat(np.arange(len(it)),[len(i[1]) for i in it]); ri=RayMeshIntersector(trimesh.Trimesh(V,F,process=False)); UV=np.vstack([i[4] if i[4] is not None else np.zeros((len(i[0]),2)) for i in it]); T=[]
    W=int(px*(.62 if h>.7 else 1)); y,x=np.mgrid[0:px,0:W]; 
    for v in views:
        t=np.radians(v); rt=np.array([np.cos(t),0,-np.sin(t)]); fw=np.array([-np.sin(t),0,-np.cos(t)]); X=((x+.5-W/2)/px*h).ravel(); Y=((px/2-y-.5)/px*h).ravel(); O=rt*(cx if abs(np.cos(t))<.5 or np.cos(t)>0 else cx)+np.array([0,cy,0])+X[:,None]*rt+Y[:,None]*[0,1.,0]-fw*3
        tri=ri.intersects_first(O,np.broadcast_to(fw,O.shape)); ok=np.where(tri>=0)[0]; tr=tri[ok]; A,B_,C=V[F[tr,0]],V[F[tr,1]],V[F[tr,2]]; n=np.cross(B_-A,C-A); den=(n*fw).sum(1); den=np.where(abs(den)<1e-12,1e-12,den); tt=((A-O[ok])*n).sum(1)/den; P=O[ok]+fw*tt[:,None]; nn=(n*n).sum(1)
        w1=(np.cross(P-A,C-A)*n).sum(1)/nn; w2=(np.cross(B_-A,P-A)*n).sum(1)/nn; w=np.clip(np.c_[1-w1-w2,w1,w2],0,1); Ns=nz((N[F[tr]]*w[...,None]).sum(1)); flip=(n*fw).sum(1)>0; back=flip; 
        uv=(UV[F[tr]]*w[...,None]).sum(1); col=np.array([i[3] for i in it],float)[own[tr]]; geo=nz(n); 
        if maps:
            for k,i in enumerate(it):
                if not i[5]: continue
                q=own[tr]==k; g=lambda im:samp(im,uv[q])
                if 'color' in i[5]: col[q]=g(i[5]['color'])
                if 'detail' in i[5]: col[q]*=g(i[5]['detail'])/255
                if 'nrm' in i[5]:
                    tx=g(i[5]['nrm'])[:,::-1]/127.5-1; e1,e2=(B_-A)[q],(C-A)[q]; u=UV[F[tr[q]]]; d1,d2=u[:,1]-u[:,0],u[:,2]-u[:,0]; de=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]; sg=np.where(de<0,-1,1)[:,None]; Tn=(e1*d2[:,1:]-e2*d1[:,1:])*sg; Bt=-(e2*d1[:,:1]-e1*d2[:,:1])*sg; M=Ns[q]; Tn=nz(Tn-M*(Tn*M).sum(1,keepdims=True)); Bt=nz(Bt-M*(Bt*M).sum(1,keepdims=True)); Ns[q]=nz(Tn*tx[:,:1]+Bt*tx[:,1:2]+M*tx[:,2:])
        Ns=np.where(back[:,None],-Ns,Ns); geo=np.where(back[:,None],-geo,geo); up=np.array([0,1.,0]); vis=np.zeros(len(P)); S=np.zeros(len(P)); st=P+geo*.0012
        L=[(nz(-.62*rt+.62*up-.55*fw),.78),(nz(.75*rt+.15*up-.5*fw),.20)]
        for l,e in L: S+=e*np.clip((Ns*l).sum(1),0,1)*(ri.intersects_first(st,np.broadcast_to(l,P.shape))<0)
        rng=np.random.default_rng(1); D=nz(rng.normal(size=(20,3)))
        for l in D: l=np.where((geo@l)[:,None]<0,-l,l); vis+=(ri.intersects_first(st+l*.001,l)<0)
        S+=.42*(vis/len(D))*(.75+.25*Ns[:,1]); S*=np.where(back,.7,1); I=np.full((px*W,3),200.); I[ok]=255*(np.clip((col/255)**2.2*S[:,None]*1.25,0,1)**(1/2.2)); T.append(I.reshape(px,W,3).astype(np.uint8))
    cv2.imwrite(out,np.hstack(T),[1,93])
main()
