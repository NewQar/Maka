import sys; from finish import *
NAME='hoodie'; BODY=(2,3); SLV=(1,13); HOOD=(8,10); POCK=(7,); HEM=(4,5); CUFF=(0,14); HFAC=(9,11); PFAC=(6,12)
d=np.load(W+'src-hoodie.npz'); m=d['G']!=1; P,F,FT,T=d['P'],d['F'][m],d['FT'][m],d['T']; u,F=np.unique(F,return_inverse=True); V0,FV,_=weld(P[u],F.reshape(-1,3)); T_,FT_,_=weld(np.c_[T,np.zeros(len(T))],FT,1e-3)
sh=Sheet(V0,FV,FT_,T_[:,:2]); B=borderinfo(sh,V0,seam=.007); I,O,X=B['I'],B['O'],B['P']; isin=np.isin
def maps():
    p=Paint(sh,2048); S=lambda a,b:isin(I,a)&isin(O,b); al=np.ones(len(I),bool)
    p.noise(.00006,.0035,1); p.noise(.00012,.018,2,.012)
    arm=S(BODY,SLV)|S(SLV,BODY); p.seam(B,arm,.0012,.0016,.30,roll=.0005,rollw=.009,pucker=.0003,pw=.012,period=.013); 
    for a in(.0028,.0085): p.stitch(B,S(BODY,SLV),a,w=.0009,h=.0005)
    side=(S(BODY,BODY)|S(SLV,SLV)|S(SLV,()))&~arm; p.seam(B,side,.0010,.0014,.26,roll=.0003,rollw=.006,pucker=.00025,pw=.009,period=.012,seed=2)
    sho=S(BODY,BODY)&(X[:,1]>1.48); p.stitch(B,sho,.003,w=.0008)
    rib=S(BODY,HEM)|S(SLV,CUFF)|S(POCK,HEM)|S(POCK,BODY)&(X[:,1]<1.03); p.seam(B,rib,.0014,.0018,.34,roll=.0007,rollw=.008,pucker=.0009,pw=.020,period=.012,seed=3)
    for a in(.0028,.0080): p.stitch(B,S(BODY,HEM)|S(SLV,CUFF),a,w=.0009,h=.0005)
    p.seam(B,S(HEM,BODY)|S(CUFF,SLV)|S(HEM,POCK),.0012,.0015,.34); p.seam(B,S(HEM,HEM)|S(CUFF,CUFF),.0006,.0012,.2)
    top=isin(I,POCK)&(X[:,1]>1.195); op=S(POCK,PFAC); p.seam(B,top,.0010,.0016,.28,pucker=.00022,pw=.012,period=.013,seed=4); p.seam(B,op,.0004,.0015,.15,roll=.0004,rollw=.02)
    for a in(.0022,.0082): p.stitch(B,top,a,w=.0009,h=.0005)
    for a in(.0030,.0190): p.stitch(B,op,a,w=.0009,h=.0005)
    neck=S(HOOD,BODY)|S(BODY,HOOD); p.seam(B,neck,.0012,.0016,.30,roll=.0004,rollw=.007,pucker=.0003,pw=.010,period=.012,seed=5); p.stitch(B,S(BODY,HOOD),.0032,w=.0008)
    mid=S(HOOD,HOOD); p.seam(B,mid,.0011,.0015,.28,roll=.0003,rollw=.006,pucker=.0002,pw=.008,period=.012,seed=6); p.stitch(B,mid,.0030,w=.0008)
    p.stitch(B,S(HOOD,HFAC),.0250,w=.0009,h=.0004); p.seam(B,S(HOOD,HFAC),.0002,.002,.08,roll=.0006,rollw=.024)
    for i in HEM+CUFF: p.ribs(i,0,.0056,.00042,.17)
    p.save(NAME,1.); return p
if __name__=='__main__' and 'maps' in sys.argv: maps(); sys.exit()
def eyelets():
    """a point on the front of each hood half that can be seen from the front, 15 mm in from the opening"""
    from embreex import rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
    V=np.load(W+'x-hoodie-tall.npz')['P']; N=vnorm(V,FV); sc=rs.EmbreeScene(); TriangleMesh(sc,V[FV].astype(np.float32)); R=[]
    for h_ in HOOD:
        bp=np.array(B['P'][isin(I,(h_,))&isin(O,HFAC)]); vi=np.unique(FV[sh.isl==h_]); free=np.ones(len(vi),bool)
        for dr in((0,.1,1.),(0,.6,1.),(.25,.2,1.),(-.25,.2,1.)): dr=np.array(dr)/np.linalg.norm(dr); free&=sc.run((V[vi]+N[vi]*.001).astype(np.float32),np.tile(dr,(len(vi),1)).astype(np.float32),query='DISTANCE')>1e8
        free&=N[vi][:,2]>.25; vi=vi[free]; dd,_=cKDTree(bp).query(V0[vi]); seam=np.array(B['P'][isin(I,(h_,))&isin(O,BODY)]); ds,_=cKDTree(seam).query(V0[vi]); ok=(ds>.010)&(dd>.008); vi=vi[ok]; k=np.argmin(abs(dd[ok]-.015)+.6*abs(abs(V[vi][:,0])-.052)); print('eyelet',V[vi[k]].round(3),'from opening',dd[ok][k].round(3),'from neck seam',ds[ok][k].round(3)); R.append((vi[k],h_))
    return R
BARE=bare(V0,FV,sh.cv,lambda q:len(q)>30 and (q[:,1].mean()<.95 or abs(q[:,0].mean())>.5))
def build(fig,target=40500):
    q=load(W+f'n-hoodie-{fig}.pkl'); net,g=q['net'],q['g']; x=np.load(W+f'x-hoodie-{fig}.npz'); V=x['P']; assert np.array_equal(x['F'],FV); rig=load_rig(fig); N=vnorm(V,FV)
    ys=V0[net.S][:,1]; hood=net.lap((isin(np.arange(len(V0)),np.unique(FV[isin(sh.isl,HOOD+HFAC)]))[net.S]).astype(float),6)
    w=bodyweights(net,x['x'],fig,x['w'],it=25,chest=hood*.75); Wv=np.einsum('nk,nkj->nj',net.Kw,w[net.K])
    # corner vertices
    cv,cx=sh.cv,sh.cx; P=V[cv]; Nn=N[cv]; uv0=sh.U0; uv1=sh.UV1; isl=sh.isl
    G,o,h=sdf_raw(fig); print('body gap mm: min %.1f, 1%% %.1f'%(sdq(G,o,h,V).min()*1e3,np.percentile(sdq(G,o,h,V),1)*1e3))
    F2,err=simplify(P,Nn,cx,target,uv=uv1,lock=BARE); print('simplify',len(cx),'->',len(F2),'err',err); isv=sh.ci[F2[:,0]]
    parts=[]; occ=[V]; occF=[FV]; off=len(V); body=(rig['V'].astype(float),rig['F'].astype(int)); occ.append(body[0]); occF.append(body[1]+off)
    pr={'cloth':BODY+SLV+HOOD+POCK+HFAC+PFAC,'rib':HEM+CUFF}
    for n,s in pr.items():
        f,(p,nn,a,b,ww,br)=compact(F2[isin(isv,s)],P,Nn,uv0,uv1,Wv[cv],BARE) 
        parts.append(dict(name=n,V=p,N=nn,F=f,UV0=a,UV1=b,W=ww,bare=br))
    parts[1]=foldedges(parts[1],.0032,.026,'bare')
    # cords
    CP=[];TR=[]
    vt=cKDTree(V)
    for k,(vi,hh) in enumerate(eyelets()):
        nn=N[vtnb(V,FV,vi)].mean(0); nn/=np.linalg.norm(nn); e=V[vi]; sd=np.sign(e[0]) or 1
        nn=nn if (nn@(np.array([0,.3,1.]))>0) else -nn
        L=(.215 if fig=='tall' else .195)+(.014 if k else 0); r=.0027; c=hang(e,nn,L,V,N,r+.0012,side=sd*.10); 
        from scipy.interpolate import CubicSpline
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; cs=CubicSpline(s,c); body_=cs(np.linspace(0,s[-1]-.024,70)); tip=cs(np.linspace(s[-1]-.026,s[-1],8))
        CP.append((tube(body_,r,10),e)); t=tube(tip,np.r_[.0024,.0033,.0033,.0032,.0032,.0033,.0033,.0026],14); TR.append((t,e)); TR.append((ring(e+nn*.0006,nn,.0052,.0014),e))
    wa=Wv
    for name,L in(('cord',CP),('trim',TR)):
        o=0;A=[[],[],[],[],[]]
        for (p,n_,f,u_),e in L: j=vt.query(e)[1]; A[0].append(p);A[1].append(n_);A[2].append(f+o);A[3].append(u_);_,jj=vt.query(p); A[4].append(wa[jj] if False else np.tile(wa[j],(len(p),1))); o+=len(p)
        p,n_,f,u_,ww=map(np.vstack,A); parts.append(dict(name=name,V=p,N=n_,F=f,UV0=u_,W=ww)); occ.append(p); occF.append(f+sum(map(len,occ[:-1])))
    OV=np.vstack(occ); OF=np.vstack(occF)
    for p in parts: p['AO']=ao(p['V'],p['N'],OV,OF,64,.22)
    js=dict(parts=dict(cloth=dict(fabric='fleece',tint=True,rough=.94,sheen=.12,maps=dict(detail='hoodie-detail.webp',nrm='hoodie-nrm.webp')),rib=dict(fabric='jersey',tint=True,rough=.95,sheen=.12,maps=dict(detail='hoodie-detail.webp',nrm='hoodie-nrm.webp')),
        cord=dict(fabric='jersey',tint=True,rough=.9,sheen=.2,maps={}),trim=dict(fabric='metal',tint=False,color='#a9a49a',rough=.32,sheen=0,maps={})),covers=dict(body=['torso','arms']),notes='Worn alone. Ribs are baked into nrm/detail, so lay only a fine jersey/fleece grain on UV0, not a rib tile. Hood lies down on the back.')
    write(NAME,fig,parts,rig,js); return parts
def vtnb(V,F,i): return np.unique(F[(F==i).any(1)])
def weldmap(p,f): v,fw,_=weld(p,f,1e-6); return v,fw
if __name__=='__main__':
    for f in sys.argv[1:]: build(f)
