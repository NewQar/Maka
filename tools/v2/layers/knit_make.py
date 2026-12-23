import sys; from finish import *
NAME='hoodie-knit'; isin=np.isin; d=np.load(W+'src-knit.npz'); P,F,FT,T,Gt=d['P'],d['F'],d['FT'],d['T'],d['G']; V0,FV,_=weld(P,F)
AG=(11,17,18,22); CO=(3,14,6,10); HD=(7,9,13,19,2,23)
def layer():
    """outer cloth plus the parts of the inner layer that can be seen (hood, first 3 cm inside hem, cuffs and pocket mouth)"""
    ua=uv_area(T[FT]); c=V0[FV].mean(1); keep=np.ones(len(F),bool); nrm=np.cross(V0[FV[:,1]]-V0[FV[:,0]],V0[FV[:,2]]-V0[FV[:,0]]); nl=np.linalg.norm(nrm,axis=1,keepdims=True); nrm=nrm/np.maximum(nl,1e-12)
    for g in np.unique(Gt):
        m=Gt==g
        if g in HD+CO+AG+(8,20): continue
        cen=c[m].mean(0); ax=cen.copy()
        if g in(16,4,0,12): ax=np.array([0,0,.02])
        r=c[m]-ax; r[:,1]=0
        if g in(1,21,5,15): cs=Curve(SRC_['knit']); X=c[m]*[1 if cen[0]>0 else -1,1,1]; a,n,b,_t=cs.param(X); p,t,B,N=cs.at(a); r=X-p; r[:,0]*=(1 if cen[0]>0 else -1)
        o=(r*nrm[m]).sum(1); s=np.sign(ua[m]); sg=1 if o[s>0].mean()>o[s<0].mean() else -1; inner=(s==-sg)&(o<0)
        y=c[m][:,1]
        if g in(0,5,15): inner&=y>y.min()+.032
        if g==12: inner&=abs(c[m][:,0]-.01)<np.interp(y,[.96,1.15],[.125,.055])
        k=np.flatnonzero(m); keep[k[inner]]=False
    return keep
from conf import SRC as SRC_
K=layer(); FV=FV[K]; FT=FT[K]; Gt=Gt[K]; print('kept tris',K.sum(),'of',len(K))
key=FV.astype(np.int64)*len(T)+FT; u,cx=np.unique(key,return_inverse=True); cx=cx.reshape(-1,3); cv=(u//len(T)).astype(int); ct=(u%len(T)).astype(int); uvs=T[ct]; UV1=np.c_[uvs[:,0],1-uvs[:,1]]; UV0=uvs/.5625
def maps():
    s='/home/claude/work/src/knit/'; a=cv2.imread(s+'uniformDiffuse.png',-1); m=(a[...,3]>10); g=a[...,:3].astype(np.float32).mean(2)/255; r=a[...,:3].astype(np.float32); brass=(r[...,2]-r[...,0])>70
    lab=g.copy(); base=np.percentile(g[m&~brass],80); D=np.where(m,np.clip(g/base*.97,0,1),.95); D[brass]=np.clip(g[brass]/max(np.percentile(g[brass],80),.01)*.95,0,1); D=(D*255).astype(np.uint8); D=cv2.inpaint(D,((~m)&(cv2.dilate(m.astype(np.uint8),np.ones((9,9)))>0)).astype(np.uint8),3,cv2.INPAINT_TELEA) if False else D
    cv2.imwrite(OUT+NAME+'-detail.webp',cv2.resize(D,(2048,2048),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_WEBP_QUALITY,78]); n=cv2.imread(s+'uniformNormal.png')[...,:3]; n=cv2.resize(n,(2048,2048),interpolation=cv2.INTER_AREA).astype(np.float32); z=n/127.5-1; z[...,1:]*=1.35; z[...,0]=np.maximum(z[...,0],.2); z/=np.linalg.norm(z,axis=2,keepdims=True); n=np.round((z*.5+.5)*255).astype(np.uint8)
    cv2.imwrite(OUT+NAME+'-nrm.webp',n,[cv2.IMWRITE_WEBP_QUALITY,72]); print('base',base,[os.path.getsize(OUT+NAME+x)//1024 for x in('-detail.webp','-nrm.webp')])
def build(fig,target=39000):
    q=load(W+f'n-knit-{fig}.pkl'); net=q['net']; x=np.load(W+f'x-knit-{fig}.npz'); V=x['P']; rig=load_rig(fig); N=vnorm(V,x['F']); G,o,h=sdf_raw(fig); vis=np.unique(FV); dd=sdq(G,o,h,V[vis]); print('body gap mm: min %.1f, 1%% %.1f'%(dd.min()*1e3,np.percentile(dd,1)*1e3))
    C=np.zeros(len(V0),int); C[FV.ravel()]=np.repeat(Gt,3); V=V+N*(isin(C,HD+(0,5,15))*.0007)[:,None]; hood=net.lap(isin(C[net.S],HD).astype(float),6); w=bodyweights(net,x['x'],fig,x['w'],it=25,chest=hood*.75)
    co=isin(C[net.S],CO+AG); rg={str(n):i for i,n in enumerate(rig['names'])}; w[co]=0; w[co,rg['chest']]=1; Wv=np.einsum('nk,nkj->nj',net.Kw,w[net.K])
    P=V[cv]; Nn=N[cv]; F2,_=simplify(P,Nn,cx,target,uv=UV1); print('simplify',len(cx),'->',len(F2)); g2=C[cv[F2[:,0]]]
    parts=[]; body=(rig['V'].astype(float),rig['F'].astype(int)); OV=np.vstack([V,body[0]]); OF=np.vstack([FV[~isin(Gt,CO+AG)],body[1]+len(V)])
    for n,s in dict(cloth=None,rib=(0,5,15)).items():
        m=isin(g2,s) if s else ~isin(g2,(0,5,15)+CO+AG); f,(p,nn,a,b,ww)=compact(F2[m],P,Nn,UV0,UV1,Wv[cv]); parts.append(dict(name=n,V=p,N=nn,F=f,UV0=a,UV1=b,W=ww,AO=ao(p,nn,OV,OF,64,.22)))
    CP=[];TR=[]; vt=cKDTree(V[vis]); cc_=C[vis]; clo=vis[~isin(cc_,CO+AG)]; ct_=cKDTree(V[clo]); hd=x['p']
    from scipy.interpolate import CubicSpline
    for k,(g_,ln,sd) in enumerate(((3,.345,.012),(10,.262,-.010),(14,.360,-.012),(6,.258,.010))):
        q=np.flatnonzero(C==g_); top=q[V0[q,1]>V0[q,1].max()-.012]; e=V[top].mean(0); j=ct_.query(e)[1]; e=V[clo[j]]; nn=N[clo[j]]*[.3,.3,1]; nn=np.array([0,0,1.]) if nn[2]<.1 else nn/np.linalg.norm(nn); e=e+np.array([sd*.25,0,0]); r=.0026; L=ln*(1.0 if fig=='tall' else .93)
        c=hang(e,nn,L,V[clo],N[clo],r+.0010,side=sd*8*.35); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; cs=CubicSpline(u,c); CP.append(tube(cs(np.linspace(0,u[-1]-.020,90)),r,10)); TR.append(tube(cs(np.linspace(u[-1]-.022,u[-1],8)),np.r_[.0024,.0034,.0034,.0032,.0032,.0034,.0034,.0026],14)); dd_=ct_.query(c[4:])[0]; print('  cord',g_,'gap to cloth max %.1f mm'%(dd_.max()*1e3))
    for n,L in(('cord',CP),('trim',TR)):
        o_=0;A=[[],[],[],[]]
        for p,nn,f,u in L: A[0].append(p);A[1].append(nn);A[2].append(f+o_);A[3].append(u);o_+=len(p)
        p,nn,f,u=map(np.vstack,A); parts.append(dict(name=n,V=p,N=nn,F=f,UV0=u,W=Wv[clo[ct_.query(p)[1]]],AO=ao(p,nn,OV,OF,64,.22)))
    mp=dict(detail=NAME+'-detail.webp',nrm=NAME+'-nrm.webp'); js=dict(parts=dict(cloth=dict(fabric='knit',tint=True,rough=.96,sheen=.15,maps=mp),rib=dict(fabric='knit',tint=True,rough=.96,sheen=.15,maps=mp),cord=dict(fabric='jersey',tint=True,rough=.92,sheen=.1,maps={}),trim=dict(fabric='metal',tint=False,color='#b98a3c',rough=.3,sheen=0,maps={})),covers=dict(body=['torso','arms']),
        notes='Worn alone. The knit and rib stitches are already in the nrm map at true size: do not lay a weave tile over it.')
    write(NAME,fig,parts,rig,js)
if __name__=='__main__':
    for f in sys.argv[1:]: maps() if f=='maps' else build(f)
