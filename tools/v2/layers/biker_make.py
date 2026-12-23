import sys; from finish import *
NAME='biker'; q0=np.load(W+'x-biker-tall.npz'); V0,FV,C=q0['V0'],q0['F'],q0['C']; d=np.load(W+'src-biker.npz'); T_,FT_,_=weld(np.c_[d['T'],np.zeros(len(d['T']))],d['FT'],1e-6); T_=T_[:,:2]; isl,cx,cv,ct=islands(FV,FT_); uv=T_[ct]; UV1=np.c_[uv[:,0],1-uv[:,1]]; UV0=uv/.675
SR='/home/claude/work/src/biker/2048/V1_Leather_Full_Grain_Leather_FRONT_3155.003_'; bc=cv2.imread(SR+'BaseColor.1001.png')[...,:3][...,::-1].astype(np.float32)/255; lin=np.where(bc<=.04045,bc/12.92,((bc+.055)/1.055)**2.4); R=bc.shape[0]
mask=np.full((R,R),-1,np.int32)
for i in range(isl.max()+1):
    m=np.zeros((R,R),np.uint8)
    for t in np.round(UV1[cx[isl==i]]*R*16-8).astype(np.int32): cv2.fillConvexPoly(m,t,1,lineType=cv2.LINE_8,shift=4)
    mask[m>0]=i
cls=np.zeros(isl.max()+1,int)   # 0 leather in the product colour, 1 contrast panel, 2 metal
for i in range(isl.max()+1):
    p=bc[mask==i]
    if len(p): c=np.median(p,0); cls[i]=0 if c[0]-c[2]>.12 else 1 if c.mean()>.45 else 2
ia=np.bincount(isl,tri_area(V0[FV]),len(cls)); wd=np.array([np.ptp(uv[np.unique(cx[isl==i])],0) for i in range(len(cls))])/.675
for i in range(len(cls)):   # 2 zips and studs, 3 dark ribs of hem and cuffs, 4 loose zip-pull cards (dropped)
    if (isl==i).sum()<=2: cls[i]=4
    elif cls[i]==2: cls[i]=3 if ia[i]>.0028 or wd[i].min()>.013 and wd[i].max()>.06 else 2
    elif cls[i]==1 and (ia[i]<.0018 or wd[i].min()<.010): cls[i]=2
for i in np.flatnonzero(np.isin(cls,(1,2,3))): print('  isl',i,'class',cls[i],'area %.4f'%ia[i],'size',wd[i].round(3),'at',V0[cv[cx[isl==i]].ravel()].mean(0).round(2))
print('islands',len(cls),'classes',np.bincount(cls))
def maps():
    D=np.ones((R,R),np.float32); mc=np.where(mask>=0,cls[np.maximum(mask,0)],-1)
    for k in(0,1,2,3):
        m=mc==k; g=lin[...,0] if k==0 else lin.mean(2)
        if m.any(): D[m]=np.clip((g[m]/np.percentile(g[m],97 if k==2 else 88))**(.75 if k==0 else .8),.02,1)
    Z=((mc>=0)&(mc<4)).astype(np.uint8); ix=cv2.distanceTransformWithLabels(1-Z,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; yy,xx=np.nonzero(Z); lut=np.zeros(ix.max()+1,int); lut[ix[yy,xx]]=np.arange(len(yy)); k=lut[ix]; D=D[yy[k],xx[k]]; N=cv2.imread(SR+'Normal.1001.png')[...,:3]; N=cv2.resize(N,(R,R),interpolation=cv2.INTER_AREA)[yy[k],xx[k]]; Ro=np.clip(cv2.imread(SR+'Roughness.1001.png',0).astype(np.float32)*.55+82,0,255).astype(np.uint8)[yy[k],xx[k]]; z_=cv2.GaussianBlur(N.astype(np.float32),(0,0),1.1)/127.5-1; z_[...,1:]*=.72; z_/=np.linalg.norm(z_,axis=2,keepdims=True); N=np.round((z_*.5+.5)*255).astype(np.uint8)
    cv2.imwrite(OUT+'biker-detail.webp',np.round(D*255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,78]); cv2.imwrite(OUT+'biker-nrm.webp',N,[cv2.IMWRITE_WEBP_QUALITY,76]); cv2.imwrite(OUT+'biker-rough.webp',cv2.resize(Ro,(1024,1024),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_WEBP_QUALITY,75]); print([os.path.getsize(OUT+f'biker-{x}.webp')//1024 for x in('detail','nrm','rough')],'rough mean',Ro[Z>0].mean()/255)
LP=[(l,c) for l,c in open_loops(V0,FV,minlen=.12)]
def build(fig,target=46000):
    qn=load(W+f'n-biker-{fig}.pkl'); net=qn['net']; x=np.load(W+f'x-biker-{fig}.npz'); V=x['P'].copy(); N=vnorm(V,FV); rig=load_rig(fig); w=bodyweights(net,x['x'],fig,x['w'],it=25); Wv=np.einsum('nk,nkj->nj',net.Kw,w[net.K]); G,o,h=sdf_raw(fig); dq=sdq(G,o,h,V); print('body gap mm: min %.1f, inside %d'%(dq.min()*1e3,(dq<0).sum()))
    m0=np.zeros(len(V0),bool)
    for l,c in LP:
        q=V0[l]; L=np.linalg.norm(np.diff(q,axis=0),axis=1).sum()
        if C[l[0]]==np.bincount(C).argmax() and L>.15: m0[l]=True
    BARE=m0[cv]; F2,_=simplify(V[cv],N[cv],cx,target,uv=UV1,lock=BARE); s2=cls[islc[F2[:,0]]]; parts=[]; body=(rig['V'].astype(float),rig['F'].astype(int)); OV=np.vstack([V,body[0]]); OF=np.vstack([FV,body[1]+len(V)])
    for k,n in enumerate(('cloth','panel','trim','rib')):
        if not (s2==k).any(): continue
        f,(p,nn,a,b,ww,br)=compact(F2[s2==k],V[cv],N[cv],UV0,UV1,Wv[cv],BARE); q=dict(name=n,V=p,N=nn,F=f,UV0=a,UV1=b,W=ww,bare=br); q=foldedges(q,.0024,.022,'bare') if br.any() else q; q['AO']=ao(q['V'],q['N'],OV,OF,64,.22); parts.append(q)
    mp=dict(detail='biker-detail.webp',nrm='biker-nrm.webp',rough='biker-rough.webp'); js=dict(parts=dict(cloth=dict(fabric='leather',tint=True,rough=.55,sheen=0,maps=mp),panel=dict(fabric='leather',tint=False,color='#d8d5ce',rough=.55,sheen=0,maps=mp),trim=dict(fabric='metal',tint=False,color='#c4c0b8',rough=.35,sheen=0,maps=dict(detail='biker-detail.webp',nrm='biker-nrm.webp')),rib=dict(fabric='jersey',tint=False,color='#1b1a1b',rough=.92,sheen=.05,maps=dict(detail='biker-detail.webp',nrm='biker-nrm.webp'))),covers=dict(body=['torso','arms']),notes='Zipped to the neck, worn alone. Leather grain is in the nrm map: no grain tile over it. "panel" = the original contrast panels; set tint:true on it for a one-colour jacket.')
    write(NAME,fig,parts,rig,js)
islc=np.zeros(len(cv),int); islc[cx.ravel()]=np.repeat(isl,3)
if __name__=='__main__':
    for f in sys.argv[1:]: maps() if f=='maps' else build(f)
