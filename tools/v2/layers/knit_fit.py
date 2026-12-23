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
s=net.S; x_=abs(V[s,0]); y=V[s,1]; line=np.interp(y,[1.25,1.33,1.42,1.50],[.12,.150,.150,.150]); raw=np.where(isin(C[s],SL),smooth(-.035,.04,x_-line),0); w=net.lap(raw,10); w=np.where(isin(C[s],SL)&(y<1.2),1,w); w=net.lap(w,2)
c=dict(FIT['knit',fig],src=SRC['knit'],tgt=ARM[fig]); g,p=grade_pose(V[s],c,fig,w); wv=(net.Kw*w[net.K]).sum(1); Vg,_=grade_pose(V,c,fig,wv)
co=isin(C[s],CO+AG); off=np.where(co,.016,.009); p=unpen(net,p,fig,off); np.savez(W+f'p-knit-{fig}.npz',P=net.carry(Vg,g,p),F=Fw); save(net,W+f'n-knit-{fig}.pkl',g=g,p=p,Vg=Vg,w=w)
kt=.02-.016*net.lap(w,4); kt[co]=.004; x=settle(net,g,p,fig,off=np.where(co,.012,.008),rad=np.where(co,.004,.006),steps=steps,kt=kt)
Vs=net.carry(Vg,g,x); np.savez(W+f'x-knit-{fig}.npz',P=Vs,F=Fw,C=C[Fw[:,0]],x=x,g=g,p=p,S=s,w=w); G,o,h=sdf_raw(fig); q=sdq(G,o,h,Vs); print('min body dist mm',(q.min()*1e3).round(1),'inside',(q<0).sum())
