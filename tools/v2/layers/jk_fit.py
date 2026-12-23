"""denim / biker: jk_fit.py <denim|biker> <tall|petite>. The denim source hangs open by 2.5 cm: it is buttoned here, wearer's left over right, collar open at the top button."""
import sys; from conf import *
from scipy.ndimage import gaussian_filter1d
name,fig=sys.argv[1:3]; steps=120
d=np.load(W+f'src-{name}.npz'); V,Fw,ix=weld(d['P'],d['F']); from scipy.sparse.csgraph import connected_components as cc
E=edges(Fw); _,C=cc(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),(len(V),)*2),False); lay=np.zeros(len(V))
if name=='denim':
    V=V-[.0125,0,0]; V=V*[-1,1,1]; Fw=Fw[:,::-1]   # mirrored: the panel with the buttons becomes the wearer's left and lies on top, as in menswear
    y=V[:,1]; fr=smooth(0,.05,V[:,2]); cl=1-smooth(.505,.66,y); f=np.clip(1-abs(V[:,0])/.19,0,1); s_=np.sign(V[:,0]); rg=(abs(V[:,0])<.075)&(V[:,2]>.04)&(V[:,1]<.665); e_=edges(Fw); e_=e_[rg[e_].all(1)]; _,lb=cc(coo_matrix((np.ones(len(e_)),(e_[:,0],e_[:,1])),(len(V),)*2),False)   # which front panel a point belongs to, by the cloth itself and not by its x
    mx=np.bincount(lb,V[:,0])/np.bincount(lb); s_=np.where(rg&(np.bincount(lb)[lb]>20),np.sign(mx[lb]),s_)
    V[:,0]-=s_*.0245*f*cl*fr
    n0=vnorm(V,Fw); yb=np.linspace(0,.66,34); ze={}
    for sd in(-1,1):
        m=(s_==sd)&(abs(V[:,0]-0)<.040)&(V[:,2]>.05)&(n0[:,2]>.6); zz=np.array([np.median(V[m&(abs(y-q)<.03),2]) if (m&(abs(y-q)<.03)).any() else np.nan for q in yb]); k_=np.isfinite(zz); zz=np.interp(yb,yb[k_],zz[k_]); ze[sd]=np.interp(y,yb,gaussian_filter1d(zz,1.5,mode='nearest'))
    z0=(ze[1]+ze[-1])/2; wide=smooth(.13,.03,abs(V[:,0]))*fr*cl; nr=smooth(.060,.034,abs(V[:,0]))*fr*np.sqrt(cl); lay=s_*nr; V[:,2]+=wide*np.where(s_>0,z0-ze[1],z0-ze[-1])+np.where(s_>0,.0036,-.0036)*nr
    print('placket levels',np.nanmax(abs(ze[1]-ze[-1])))
if name=='denim':   # button the cuffs: turn the open slit shut round the sleeve axis
    cs=Curve(SRC['denim'])
    for sd in(1,-1):
        m=np.flatnonzero((V[:,0]*sd>.33)&(V[:,1]<.42)); X=V[m]*[sd,1,1]; a,n,b,_=cs.param(X); t=a/cs.L; k=t>.60; m,a,n,b,t=m[k],a[k],n[k],b[k],t[k]; cc0=C[m]; big=np.bincount(cc0[t>.93]).argmax(); cf=(t>.93)&(cc0==big); c0=np.array([(n[cf].min()+n[cf].max())/2,(b[cf].min()+b[cf].max())/2]); n1,b1=n-c0[0],b-c0[1]; ph=np.arctan2(b1,n1); q=np.sort(ph[cf]); gp=np.diff(np.r_[q,q[0]+2*np.pi]); j=gp.argmax(); g=gp[j]; mid=q[j]+g/2; r=np.hypot(n1,b1); u=(ph-mid)%(2*np.pi)-np.pi
        full=(np.pi+.07)/(np.pi-g/2); rp=smooth(.62,.90,t); rq=smooth(.85,.93,t); kk=1+(full-1)*rp; u2=u*kk; ph2=mid+np.pi+u2; bn=np.linspace(-np.pi,np.pi,25); ub=u*full
        def med(sel,z):
            v_=np.array([np.median(r[sel&(abs(ub-q_)<.25)]) if (sel&(abs(ub-q_)<.25)).any() else np.nan for q_ in bn]); k_=np.isfinite(v_); return np.interp(z,bn,gaussian_filter1d(np.interp(bn,bn[k_],v_[k_]),1.2,mode='nearest'))
        rm=med(cf,ub); R0=np.median(rm); rnew=R0*.98+np.where(cc0==big,np.clip(r-rm,-.006,.006),np.where(np.bincount(cc0)[cc0]>300,np.clip(r-rm,-.003,.0005)-.0032,np.clip(r-rm,.001,.008)))+.0034*ub/np.pi; r2=(r/kk)*(1-rq)+rnew*rq; print('cuff slit',sd,'%.0f deg'%np.degrees(g)); p_,T_,B_,N_=cs.at(a); Y=p_+(c0[0]+r2*np.cos(ph2))[:,None]*N_+(c0[1]+r2*np.sin(ph2))[:,None]*B_; V[m]=Y*[sd,1,1]
V0=V.copy(); net=Net(V,Fw,C,h=.013 if name=='denim' else .011,seam=.0045,tmax=.005,pairs=(lambda V,C,i,j:~((lay[i]*lay[j]<0)|((C[i]!=C[j])&(np.sign(V[i,0])!=np.sign(V[j,0]))&(name=='denim')&(abs(V[i,0])<.02)&(V[i,2]>.05)))) )
s=net.S; w=net.lap(sleevew(V[s],LINE[name],.05 if name=='denim' else .04),5); c=dict(FIT[name,fig],src=SRC[name],tgt=[tuple(q) for q in np.array(ARM2[fig])+np.array([[0,.02 if name=='denim' else .008,0],[.004,0,0],[0,0,0]])])
g,p=grade_pose(V[s],c,fig,w); wv=(net.Kw*w[net.K]).sum(1); Vg,_=grade_pose(V,c,fig,wv)
off=np.where(lay[s]<0,.007,np.where(lay[s]>0,.012,.009)); p=unpen(net,p,fig,off,sleeve=w); np.savez(W+f'p-{name}-{fig}.npz',P=net.carry(Vg,g,p),F=Fw); save(net,W+f'n-{name}-{fig}.pkl',w=w,g=g)
x=settle(net,g,p,fig,off=off-.002,rad=np.where(abs(lay[s])>.2,.0022,.0055),steps=steps,kt=.02-.012*net.lap(w,4),sleeve=w)
Vs=net.carry(Vg,g,x); np.savez(W+f'x-{name}-{fig}.npz',P=Vs,F=Fw,x=x,g=g,p=p,S=s,w=w,lay=lay,V0=V0,C=C); G,o,h=sdf_raw(fig); q=sdq(G,o,h,Vs); print(name,fig,'min body dist mm',(q.min()*1e3).round(1),'inside',(q<0).sum())
