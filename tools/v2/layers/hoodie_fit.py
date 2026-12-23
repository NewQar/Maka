import sys; from conf import *
fig=sys.argv[1]; steps=int(sys.argv[2]) if len(sys.argv)>2 else 220
d=np.load(W+'src-hoodie.npz'); m=d['G']!=1; P,F=d['P'],d['F'][m]; u,F=np.unique(F,return_inverse=True); F=F.reshape(-1,3); V,Fw,ix=weld(P[u],F)
from scipy.sparse.csgraph import connected_components as cc
E=edges(Fw); nc,C=cc(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),(len(V),)*2),False); print('comps',nc,np.bincount(C))
net=Net(V,Fw,C,h=.011,seam=.006)
w=net.lap(sleevew(V[net.S],LINE['hoodie']),6); c=dict(FIT['hoodie',fig],src=SRC['hoodie'],tgt=ARM[fig]); g,p=grade_pose(V[net.S],c,fig,w)
wv=(net.Kw*w[net.K]).sum(1); Vg,Vp=grade_pose(V,c,fig,wv)
np.savez(W+f'p-hoodie-{fig}.npz',P=Vp,F=Fw); np.savez(W+f'g-hoodie-{fig}.npz',P=Vg,F=Fw)
p0=p; p=unpen(net,p,fig,.009)
np.savez(W+f'p-hoodie-{fig}.npz',P=net.carry(Vg,g,p),F=Fw)
save(net,W+f'n-hoodie-{fig}.pkl',g=g,p=p,Vg=Vg,w=w)
kt=.02-.016*net.lap(w,4)
x=settle(net,g,p,fig,off=.007,rad=.0058,steps=steps,kt=kt)
Vs=net.carry(Vg,g,x); np.savez(W+f'x-hoodie-{fig}.npz',P=Vs,F=Fw,x=x,g=g,p=p,S=net.S,w=w); G,o,h=sdf(fig); q=sdq(G,o,h,Vs); G,o,h=sdf_raw(fig); q=sdq(G,o,h,Vs); print('min body dist mm',(q.min()*1e3).round(1),'inside',(q<0).sum())
