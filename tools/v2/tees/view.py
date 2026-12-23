"""Fast soft-lit preview (no Blender). snap(out, [(V,F,color[,N])...], views=(0,35,90,180), focus=(x,y,z,h), px=600)"""
import numpy as np,ctypes,cv2
L=ctypes.CDLL('/tmp/ras.so'); fp=np.ctypeslib.ndpointer(np.float32); ip=np.ctypeslib.ndpointer(np.int32)
L.rast.argtypes=[ctypes.c_int,ip,fp,ctypes.c_int,ctypes.c_int,fp,ip,fp]
def ras(F,P,W,H):
    Z=np.full(W*H,-1e9,np.float32);T=np.full(W*H,-1,np.int32);B=np.zeros(W*H*2,np.float32); L.rast(len(F),np.ascontiguousarray(F,np.int32).ravel(),np.ascontiguousarray(P,np.float32).ravel(),W,H,Z,T,B); return Z.reshape(H,W),T.reshape(H,W),B.reshape(H,W,2)
def vnorm(V,F):
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N=np.zeros_like(V)
    for i in range(3): N[:,0]+=np.bincount(F[:,i],n[:,0],len(V)); N[:,1]+=np.bincount(F[:,i],n[:,1],len(V)); N[:,2]+=np.bincount(F[:,i],n[:,2],len(V))
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-20)
def snap(out,meshes,views=(0,35,90,180),focus=None,px=600,asp=None,ss=2):
    Vs=[];Fs=[];Ns=[];Cs=[];n=0
    for m in meshes:
        V,F,c=np.asarray(m[0],float),np.asarray(m[1]),m[2]; N=m[3] if len(m)>3 and m[3] is not None else vnorm(V,F); Vs.append(V);Ns.append(N);Fs.append(F+n);n+=len(V); Cs.append(np.broadcast_to(np.asarray(c,float),(len(V),3)))
    V=np.vstack(Vs);N=np.vstack(Ns);F=np.vstack(Fs);C=np.vstack(Cs)
    if focus is None: lo,hi=V.min(0),V.max(0); focus=((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,(lo[2]+hi[2])/2,(hi[1]-lo[1])*1.06); asp=asp or .75
    asp=asp or 1; S=[]
    for a in views:
        t=np.radians(a); R=np.array([[np.cos(t),0,-np.sin(t)],[0,1,0],[np.sin(t),0,np.cos(t)]]); H=px*ss;W=int(px*asp)*ss
        p=(V-np.array(focus[:3]))@R.T; q=N@R.T; k=H/focus[3]; P=np.c_[p[:,0]*k+W/2,H/2-p[:,1]*k,p[:,2]]
        Z,T,B=ras(F,P,W,H); m=T>=0; f=F[T[m]]; b=B[m]; w=np.c_[1-b.sum(1),b]; nn=(q[f]*w[...,None]).sum(1); cc=(C[f]*w[...,None]).sum(1); pp=(p[f]*w[...,None]).sum(1)
        g=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]); g*=np.sign(g[:,2:]); nn*=np.where((nn*g).sum(1)<0,-1,1)[:,None]; nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-9)
        l=np.array([-.55,.62,.62]); l/=np.linalg.norm(l); u=np.cross(l,[0,1,0]);u/=np.linalg.norm(u); v=np.cross(u,l); sh=np.zeros(len(pp)); SW=1400; sk=SW/ (focus[3]*2.4)
        PS=np.c_[p@u*sk+SW/2,p@v*sk+SW/2,p@l]; ZS=ras(F,PS,SW,SW)[0]; x=pp@u*sk+SW/2;y=pp@v*sk+SW/2;z=pp@l
        for dx in(-2.5,0,2.5):
            for dy in(-2.5,0,2.5): sh+=ZS[np.clip((y+dy).astype(int),0,SW-1),np.clip((x+dx).astype(int),0,SW-1)]<z+.004
        sh/=9; key=np.clip(nn@l,0,1)*sh; amb=.5+.28*nn[:,1]+.22*nn[:,2]; rim=np.clip(nn@np.array([.8,.2,.3]),0,1); s=.34*amb+.72*key+.12*rim
        I=np.full((H,W,3),.62); I[m]=np.clip(cc*s[:,None],0,1)
        # screen-space occlusion
        zz=np.where(m,Z,-10); d=np.zeros((H,W));
        for r in(4*ss,12*ss,30*ss):
            for an in range(8): M=np.float32([[1,0,r*np.cos(an*.785)],[0,1,r*np.sin(an*.785)]]); q2=cv2.warpAffine(zz.astype(np.float32),M,(W,H),borderValue=-10); d+=np.clip((q2-zz)/(r/k)-.15,0,1)*(q2-zz<r/k*3)
        I*=np.where(m,1-.75*np.clip(d/24*1.6,0,1),1)[...,None]
        S.append(cv2.resize((np.clip(I,0,1)**(1/2.0)*255).astype(np.uint8),(W//ss,H//ss),interpolation=cv2.INTER_AREA)[...,::-1])
    cv2.imwrite(out,np.hstack(S),[1,92])
def body(fig): d=np.load(f'/home/claude/work/shared/rig-{fig}.npz',allow_pickle=True); return d['V'].astype(float),d['F'].astype(int)
SKIN=(.72,.5,.38)
