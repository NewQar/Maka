import sys; from conf import *
fig=sys.argv[1]; steps=int(sys.argv[2]) if len(sys.argv)>2 else 120
d=np.load(W+'src-knit.npz'); P,F,Gt=d['P'],d['F'],d['G']; V,Fw,ix=weld(P,F); C=np.zeros(len(V),int); C[Fw.ravel()]=np.repeat(Gt,3)
VV=np.zeros(len(V)); VV[Fw.ravel()]=d['T'][d['FT'].ravel(),1]
SL=(1,21,5,15); TOR=(16,4,0,12,8,20); HD=(7,9,13,19); CO=(3,14,6,10); AG=(11,17,18,22); isin=np.isin
def pairs(V,C,i,j):
    a,b=C[i],C[j]; y=np.minimum(V[i,1],V[j,1]); z=np.maximum(V[i,2],V[j,2]); f=lambda A,B:(isin(a,A)&isin(b,B))|(isin(a,B)&isin(b,A)); ok=np.ones(len(i),bool)
    sv=np.where(isin(a,(1,21)),VV[i],np.where(isin(b,(1,21)),VV[j],0)); bv=np.where(isin(a,(4,16)),VV[i],np.where(isin(b,(4,16)),VV[j],0)); ok[f(SL,TOR)&~((sv>.258)&(bv>.645))]=False; ok[f(HD,TOR+SL)&~((y>1.475)|((z>.03)&(y>1.44)))]=False; ok[f(CO,HD+TOR+SL+(2,23))&(y<1.505)]=False; ok[f(CO,CO)&(y<1.51)]=False; ok[f(AG,HD+TOR+SL+AG)]=False; ok[f((16,4),(16,4))&(V[i,1]<.9)]=False; return ok
net=Net(V,Fw,C,h=.012,seam=.0045,tmax=.0055,pairs=pairs)
import collections; print(collections.Counter(tuple(sorted(x)) for x in C[net.L[net.Ls]].tolist()).most_common(60))
s=net.S
# the drawstring casing in the file is gathered; press the hood's edge into one even curve
hm=isin(C,(7,9,13,19)); ed=V[isin(C,(13,19))]; te=cKDTree(ed); sub=ed[::6]; nb=te.query_ball_point(sub,.035); Te=np.array([np.linalg.svd(ed[q]-ed[q].mean(0),full_matrices=False)[2][0] for q in nb]); dd,jj=cKDTree(sub).query(V); mk=np.where(hm,1-smooth(.04,.085,dd),0)
X=V[s]; X2=along(net,X,mk[s],Te[jj[s]],45); V1=net.carry(V,X,X2)
ee=np.vstack([edges(Fw),net.L[net.Ls]]); ee=ee[hm[ee].all(1)]; i,j=ee.T; dg=np.bincount(i,None,len(V))+np.bincount(j,None,len(V))+1e-9; m2=np.where(hm,1-smooth(.02,.05,dd),0)[:,None]
for _ in range(10): V1=V1+.5*m2*(np.stack([np.bincount(i,V1[j,k],len(V))+np.bincount(j,V1[i,k],len(V)) for k in range(3)],1)/dg[:,None]-V1)
N0=vnorm(V1,Fw)
for _ in range(4): N0=N0+.5*(np.stack([np.bincount(i,N0[j,k],len(V))+np.bincount(j,N0[i,k],len(V)) for k in range(3)],1)/dg[:,None]-N0)
N0/=np.maximum(np.linalg.norm(N0,axis=1,keepdims=True),1e-9); V1=V1+N0*m2*.0014
print('hood edge moved: mean %.1f max %.1f mm'%(np.linalg.norm(V1-V,axis=1)[mk>.5].mean()*1e3,np.linalg.norm(V1-V,axis=1).max()*1e3)); V=V1; X2=V[s]
le=net.L[net.Ls]; q=(isin(C[le[:,0]],SL)&isin(C[le[:,1]],TOR))|(isin(C[le[:,1]],SL)&isin(C[le[:,0]],TOR)); sp=V[np.unique(le[q])]; print('armhole seam lowest y',sp[:,1].min().round(3)); ds=cKDTree(sp).query(X2)[0]
sl=isin(C[s],SL); w=np.where(sl,.5+.5*smooth(0,.12,ds),.5*(1-smooth(0,.10,ds)))*smooth(.05,.17,abs(X2[:,0])+np.where(sl&(X2[:,1]<1.3),1,0)); w=net.lap(w,4)
c=dict(FIT['knit',fig],src=SRC['knit'],tgt=ARM2[fig]); g,p=grade_pose(X2,c,fig,w); wv=(net.Kw*w[net.K]).sum(1); Vg,_=grade_pose(V,c,fig,wv)
co=isin(C[s],CO+AG); off=np.where(co,.016,.009); p=unpen(net,p,fig,off,sleeve=w); np.savez(W+f'p-knit-{fig}.npz',P=net.carry(Vg,g,p),F=Fw); save(net,W+f'n-knit-{fig}.pkl',g=g,p=p,Vg=Vg,w=w)
kt=.02-.010*net.lap(w,4); kt[co]=.004; x=settle(net,g,p,fig,off=np.where(co,.012,.008),rad=np.where(co,.004,.006),steps=steps,kt=kt,sleeve=w)
Vs=net.carry(Vg,g,x); np.savez(W+f'x-knit-{fig}.npz',P=Vs,F=Fw,C=C[Fw[:,0]],x=x,g=g,p=p,S=s,w=w); G,o,h=sdf_raw(fig); q=sdq(G,o,h,Vs); print('min body dist mm',(q.min()*1e3).round(1),'inside',(q<0).sum())
