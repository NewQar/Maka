"""Collision field per figure: smoothed body (hollows closed so abs, chest groove and shoulder blades never print through), hips padded for trousers. -> work/tees/sdf-<fig>.npz"""
import numpy as np,sys; from scipy.spatial import cKDTree; from scipy import ndimage as nd
W='/home/claude/work/tees/'; H=.006
def build(fig):
    d=np.load(f'/home/claude/work/shared/rig-{fig}.npz',allow_pickle=True); V,F=d['V'].astype(float),d['F'].astype(int); nm=[str(x) for x in d['names']]
    N=np.zeros_like(V); n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
    for i in range(3): np.add.at(N,F[:,i],n)
    ln=np.linalg.norm(N,axis=1); ok=ln>1e-12; N/=np.maximum(ln,1e-12)[:,None]
    arm=np.isin(np.array(nm)[d['J']],[a+s for a in('upper','fore','hand') for s in'LR']); aw=(d['W']*arm).sum(1)
    hy=d['H'][nm.index('hips')][1]; lo=np.array([-.44,hy-.32,-.30]); hi=np.array([.44,d['H'][nm.index('neck')][1]+.13,.32]); S=np.ceil((hi-lo)/H).astype(int)
    g=np.stack(np.meshgrid(*[lo[i]+np.arange(S[i])*H for i in range(3)],indexing='ij'),-1).reshape(-1,3)
    lo=lo+1.37e-5; import ctypes; L=ctypes.CDLL('/tmp/ras.so'); O=np.zeros(S.prod(),np.uint8); q=lambda a,t:np.ascontiguousarray(a,t).ctypes.data_as(ctypes.c_void_p); L.parity(len(F),q(F,np.int32),q(V,np.float64),q(lo,np.float64),ctypes.c_double(H),*[int(x) for x in S],O.ctypes.data_as(ctypes.c_void_p)); O=O.astype(bool)
    P=np.vstack([V]+[(V[F[:,a]]+V[F[:,b]])/2 for a,b in((0,1),(1,2),(2,0))]); aa=np.r_[aw,(aw[F[:,0]]+aw[F[:,1]])/2,(aw[F[:,1]]+aw[F[:,2]])/2,(aw[F[:,2]]+aw[F[:,0]])/2]; tT=aa<.85; tA=aa>.15
    near,i=cKDTree(P).query(g,distance_upper_bound=.17); far=i>=len(P); i[far]=0; isT=tT[i]; isA=tA[i]
    def sd(sel,mine):
        D,_=cKDTree(P[sel]).query(g,distance_upper_bound=.17); D=np.minimum(D,.17); return np.where(O&mine,-near,D).reshape(S)
    T=sd(tT,isT); A=sd(tA,isA); tS=aa<.4; Ts=sd(tS,tS[i])
    ax=np.abs(lo[0]+np.arange(S[0])*H)[:,None,None]; mid=np.clip((.135-ax)/.02,0,1)   # hollows are only closed on the front and back, never in the armpit
    def close(D,r): E=nd.distance_transform_edt(D<r)*H-H/2; return np.where(D<r,r-E,D)
    y=lo[1]+np.arange(S[1])*H; C=close(Ts,.06); C=C*mid+T*(1-mid); C2=close(Ts,.16); w=np.clip((hy+.10-y)/.08,0,1)[None,:,None]; C=np.minimum(C,np.where(w>0,C*(1-w)+C2*w,C)); C=nd.gaussian_filter(C,1.6); pad=.016*np.clip((hy+.14-y)/.10,0,1)[None,:,None]   # room for a waistband and denim
    full=np.where(O,-near,np.minimum(near,.17)).reshape(S).astype(np.float32); jy=d['H'][nm.index('upperR')][1]
    # armpit relief: where arm and ribs nearly touch there is no room for four layers of cloth (flesh would give), so both surfaces step back a little
    rel=.014*np.clip((.022-np.maximum(T,A))/.016,0,1)*np.clip((jy-.02-y)/.05,0,1)[None,:,None]
    TD=nd.gaussian_filter(np.minimum(C,T)-pad,.9).astype(np.float32); AD=nd.gaussian_filter(A,.9).astype(np.float32)
    np.savez(W+f'sdf-{fig}.npz',T=TD,A=AD,rel=(rel/.014).astype(np.float32),full=full,lo=lo,h=H,jR=d['H'][nm.index('upperR')],jL=d['H'][nm.index('upperL')]); print(fig,S)
    for yy in(1.45,1.4,1.35,1.3,1.25,1.15,1.05,.95,.9): # girth of closed torso
        j=int((yy-lo[1])/H); m=(C[:,j]<0); import cv2; c,_=cv2.findContours(m.astype(np.uint8),0,1); c=max(c,key=len); h=cv2.convexHull(c); print('  y%.2f girth %.3f width %.3f depth %.3f'%(yy,cv2.arcLength(h,True)*H,np.ptp(np.where(m.any(1))[0])*H,np.ptp(np.where(m.any(0))[0])*H))
for f in sys.argv[1:] or('tall','petite'): build(f)
