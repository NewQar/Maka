import sys; from finish import *; import collar as K, innertee as INN
NAME='jacket'; isin=np.isin; q0=np.load(W+'x-denim-tall.npz'); V0,FV,C=q0['V0'],q0['F'],q0['C']; d=np.load(W+'src-denim.npz'); T_,FT_,_=weld(np.c_[d['T'],np.zeros(len(d['T']))],d['FT'],1e-6); FT_=FT_[:,::-1]; T_=T_[:,:2]
cs=[V0[C==i] for i in range(C.max()+1)]; COL=[i for i,q in enumerate(cs) if len(q)>100 and .04<np.ptp(q[:,1])<.12 and np.ptp(q[:,0])>.19 and q[:,1].min()>.59][0]; CUF=sorted([i for i,q in enumerate(cs) if len(q)>400 and np.ptp(q[:,1])<.15 and abs(q[:,0].mean())>.44],key=lambda i:cs[i][:,0].mean()); BTN=[i for i,q in enumerate(cs) if np.ptp(q,0).max()<.026 and len(q)>40]; LS=[i for i,q in enumerate(cs) if q[:,0].mean()>.24 and i not in BTN]; RS=[i for i,q in enumerate(cs) if q[:,0].mean()<-.24 and i not in BTN]; MAIN=np.bincount(C).argmax(); BARS=list(q0['bars']); BAR2=[i for i,q in enumerate(cs) if i not in BTN and i not in BARS and len(q)<140 and abs(q[:,1].mean()-.477)<.02 and q[:,0].min()>-.2 and q[:,0].max()<.21]; DROP=BARS+BAR2; BACK=[i for i,q in enumerate(cs) if 250<len(q)<420 and np.ptp(q[:,0])>.24 and np.ptp(q[:,1])>.243 and abs(q[:,1].max()-.519)<.012]; print('dropped bars',DROP,'backing',BACK); tc=C[FV[:,0]]; print('cuffs',CUF,'collar',COL,'buttons',[(i,cs[i].mean(0).round(2).tolist()) for i in BTN])
n0=vnorm(V0,FV); ctr=V0[FV].mean(1); ax=ctr*[0,1,0]; ax[:,2]=0; cu=Curve(__import__('conf').SRC['denim']); far=abs(ctr[:,0])>.24; r_=ctr-ax; r_[:,1]=np.where(ctr[:,1]>.55,.06,0); tt_=np.zeros(len(ctr))
for sd in(1,-1):
    m=(ctr[:,0]*sd>.24); X=ctr[m]*[sd,1,1]; a,n_,b_,_=cu.param(X); p_,T1,B1,N1=cu.at(a); r_[m]=(n_[:,None]*N1+b_[:,None]*B1)*[sd,1,1]; tt_[m]=a/cu.L
fn=np.cross(V0[FV[:,1]]-V0[FV[:,0]],V0[FV[:,2]]-V0[FV[:,0]]); fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12); r_/=np.linalg.norm(r_,axis=1,keepdims=True); ua=np.sign(uv_area(T_[FT_])); il,_a,_b,_c=islands(FV,FT_); ar=tri_area(V0[FV]); vt_=np.bincount(il,ar*ua*np.sign((fn*r_).sum(1)),il.max()+1); inner=(ua*np.sign(vt_[il]))<0; y_=ctr[:,1]; x_=abs(ctr[:,0]); f_=ctr[:,2]>.03
HID=inner&(tc==MAIN)&(y_>.05)&~((y_>.56)&(x_<.17))&~(f_&(x_<.10)&(y_>.38))&(tt_<.8)&~((x_>.16)&(x_<.29)&(y_>.36)); HID|=inner&(tc!=MAIN)&(tt_>.02)&(tt_<.75); print('hidden inner tris dropped',HID.sum())
Vs_=weld(d['P'],d['F'])[0]*[-1,1,1]; el=lambda V:np.stack([np.linalg.norm(V[FV[:,a]]-V[FV[:,b]],axis=1) for a,b in((0,1),(1,2),(2,0))],1); STR=((el(V0)/np.maximum(el(Vs_),.002)).max(1)>1.8)&(abs(V0[FV][:,:,0]).max(1)<.09)&(V0[FV][:,:,2].min(1)>.02); print('stretched scraps dropped',STR.sum()); HID|=STR
ARMH=np.setdiff1d(np.unique(FV[inner&(x_>.15)&(x_<.30)&(y_>.35)]),np.unique(FV[~inner]))
# neckline: where the old collar met the body, front end to front end
b=np.flatnonzero(C==MAIN); dd,j=cKDTree(V0[b]).query(V0[C==COL]); nk=np.unique(b[j[dd<.004]]); a=np.arctan2(V0[nk,0],V0[nk,2]+.02); a=np.where(a<0,a+2*np.pi,a); bins=np.round(a/np.radians(4)).astype(int); NK=[nk[bins==k] for k in np.unique(bins)]
def fill():
    '''close the little slits the file has in its hem (short closed border loops)'''
    A=[];B_=[]; uvof=np.zeros(len(V0),int); uvof[FV.ravel()]=FT_.ravel()
    for l,cl in open_loops(V0,FV[tc!=COL],minlen=.004):
        L=np.linalg.norm(np.diff(V0[np.r_[l,l[0]]],axis=0),axis=1).sum()
        if cl and L<.10 and V0[l][:,1].max()<.075 and np.ptp(V0[l][:,1])<.02: A.append(np.c_[np.full(len(l)-2,l[0]),l[2:],l[1:-1]])
    A=np.vstack(A) if A else np.zeros((0,3),int); print('slits closed with',len(A),'tris'); return A,uvof[A]
UVc,Fc=K.flat(); FA,FTA=fill(); keep=(tc!=COL); FVb,FTb=FV[keep],FT_[keep]; HIDb=np.r_[HID[keep],np.zeros(len(Fc),bool)]
Vx=np.vstack([V0,np.c_[UVc[:,0],UVc[:,1]+3,np.zeros(len(UVc))]]); Fx=np.vstack([FVb,Fc+len(V0)]); sc=.743; Tx=np.vstack([T_,UVc*sc+[3,0]]); FTx=np.vstack([FTb,Fc+len(T_)]); sh=Sheet(Vx,Fx,FTx,Tx); CI=sh.isl[-1]; cid={(a,b):i for i,(a,b) in enumerate(zip(sh.cv,sh.ct))}; CF=np.array([[cid.get((a,b),-1) for a,b in zip(x,y)] for x,y in zip(FA,FTA)]).reshape(-1,3); CF=CF[(CF>=0).all(1)]
def maps():
    p=Paint(sh,2048); B=borderinfo(sh,Vx,seam=.004); I,X=B['I'],B['P']; big=np.flatnonzero(sh.area>.018); sz=(sh.hi-sh.lo); narrow=[i for i in range(sh.n) if sh.area[i]>.004 and i not in big and min(sz[i])>.009]
    p.noise(.00008,.004,1); p.noise(.00015,.02,2,.016); sb=isin(I,[i for i in big if i!=CI]); p.seam(B,sb,.0011,.0015,.34,roll=.0005,rollw=.006,pucker=.00042,pw=.011,period=.010,seed=1)
    for at in(.0024,.0082): p.stitch(B,sb&isin(I,[i for i in big if min(sz[i])>.045]),at,length=.0034,w=.0009,h=.0005,shade=.34)
    p.stitch(B,sb&isin(I,[i for i in big if min(sz[i])<=.045]),.0030,length=.0034,w=.0009,h=.0005,shade=.34)
    nb=isin(I,narrow); p.seam(B,nb,.0005,.0012,.22); p.stitch(B,nb&isin(I,[i for i in narrow if min(sz[i])>.016]),.0028,length=.0034,w=.0009,h=.0005,shade=.32)
    co=I==CI; lo=X[:,1]<3.002; p.seam(B,co&lo,.0008,.0016,.3); p.seam(B,co&~lo,.0003,.0015,.16,roll=.0004,rollw=.007,pucker=.00016,pw=.008,period=.011,seed=4); p.stitch(B,co&~lo,.0060,length=.0034,w=.0009,h=.0005,shade=.36)
    p.save(NAME,1.)
def build(fig,target=44000):
    qn=load(W+f'n-denim-{fig}.pkl'); net=qn['net']; x=np.load(W+f'x-denim-{fig}.npz'); V=x['P'].copy(); N=vnorm(V,FV); rig=load_rig(fig); G_,o0,h0=sdf_raw(fig); oo=np.flatnonzero((C==MAIN)&((vnorm(V0,FV)*np.c_[V0[:,0],0*V0[:,0]+.03,V0[:,2]]).sum(1)>0)); _,jb=cKDTree(V0[oo]).query(V0); vb=isin(C,DROP); V[vb]-=N[oo[jb[vb]]]*np.where((V0[vb,0]<-.21),.0085,.0040)[:,None]   # the loose bars become the seam allowance behind the seam
    m_=np.flatnonzero((V[:,1]>(1.30 if fig=='tall' else 1.19))&(abs(V[:,0])<.20)&(C!=COL)); tv=cKDTree(V[m_]); nb_=tv.query_ball_point(V[m_],.020); g_=grad(G_,o0,h0,V[m_])   # lift cloth that sits too near the skin, every layer by the same amount
    am=np.clip(.0060-sdq(G_,o0,h0,V[m_]),0,.012); am=np.array([am[q_].max() for q_ in nb_]); am=np.array([am[q_].mean() for q_ in nb_]); g_=np.array([g_[q_].mean(0) for q_ in nb_]); V[m_]+=g_/np.linalg.norm(g_,axis=1,keepdims=True)*am[:,None]
    N=vnorm(V,FV); w=bodyweights(net,x['x'],fig,x['w'],it=25); Wv=np.einsum('nk,nkj->nj',net.Kw,w[net.K]); G,o,h=sdf_raw(fig)
    use=np.unique(FVb); dq=sdq(G,o,h,V); print('body gap mm: min %.1f, points inside %d'%(dq[use].min()*1e3,(dq[use]<0).sum()))
    up_=(N*grad(G,o,h,V)).sum(1); outer=use[isin(C[use],[MAIN])&(up_[use]>.35)]; nkp=np.array([V[k].mean(0) for k in NK]); gr=K.build(nkp,V[outer],N[outer]); cp,cn,cf,ci=K.solid(gr); dn=sdq(G,o,h,cp); print('  collar to neck: min %.1f mm'%(dn.min()*1e3))
    cv,cx=sh.cv,sh.cx; nb=len(V0); isb=cx[:,0]; bodyT=sh.cv[cx[:,0]]<nb; g2c={}
    for i in np.flatnonzero(cv>=nb): g2c[cv[i]-nb]=i
    ids=np.array([g2c[i] for i in range(len(UVc))]); Pc=np.where((cv<nb)[:,None],V[np.minimum(cv,nb-1)],0); Nc=np.where((cv<nb)[:,None],N[np.minimum(cv,nb-1)],[0,0,1.])
    # a plain band just inside the hem, so the small slits in the file show cloth and not the dark inside
    hv=use[(V0[use][:,1]<.10)&(C[use]==MAIN)&(up_[use]>.35)]; ah=np.arctan2(V0[hv,0],V0[hv,2]); HB=[]; ths=np.linspace(-np.pi+.12,np.pi-.12,150)+np.pi; ths=(ths+np.pi)%(2*np.pi)-np.pi
    th_=np.linspace(.17,2*np.pi-.17,170); lv=np.linspace(.014,.085,6); tr=cKDTree(np.c_[np.cos(ah)*.16,np.sin(ah)*.16,V0[hv,1]]); 
    for y0 in lv: dd_,jj=tr.query(np.c_[np.cos(th_)*.16,np.sin(th_)*.16,np.full(len(th_),y0)],k=5); ww_=1/np.maximum(dd_,.002)**2; ww_/=ww_.sum(1,keepdims=True); n_=(N[hv[jj]]*ww_[...,None]).sum(1); n_/=np.linalg.norm(n_,axis=1,keepdims=True); HB.append(((V[hv[jj]]*ww_[...,None]).sum(1)-n_*.0030,n_,hv[jj[:,0]]))
    hp,hn=[np.vstack([q[k] for q in HB]) for k in(0,1)]; hi_=np.concatenate([q[2] for q in HB]); I_=np.arange(len(hp)).reshape(6,-1); a_,b1,c1,d1=I_[:-1,:-1].ravel(),I_[:-1,1:].ravel(),I_[1:,:-1].ravel(),I_[1:,1:].ravel(); hf=np.vstack([np.c_[a_,b1,d1],np.c_[a_,d1,c1]]); hf=hf if np.einsum('ij,ij->i',np.cross(hp[hf[:,1]]-hp[hf[:,0]],hp[hf[:,2]]-hp[hf[:,0]]),hn[hf[:,0]]).sum()>0 else hf[:,::-1]; first_=np.zeros(nb,int); first_[cv[cv<nb]]=np.flatnonzero(cv<nb); hc=first_[hi_]
    tt=C[np.minimum(cv[cx[:,0]],nb-1)]; isbtn=isin(tt,BTN)&bodyT; parts=[]; body=(rig['V'].astype(float),rig['F'].astype(int)); V[ARMH]+=N[ARMH]*.0050; OV=np.vstack([V,cp,body[0]]); OF=np.vstack([FVb[~HIDb[:len(FVb)]],cf+len(V),body[1]+len(V)+len(cp)]); Wc=np.zeros((len(cv),19)); Wc[cv<nb]=Wv[cv[cv<nb]]
    for n,m in(('cloth',bodyT&~isbtn&~HIDb&~isin(tt,[i for i in RS if i not in DROP])),('trim',isbtn)):
        f,(p,nn,a,b_,ww,bk)=compact(np.vstack([cx[m],CF]) if n=='cloth' else cx[m],Pc,Nc,sh.U0,sh.UV1,Wc,(cv<nb)&isin(cv,np.r_[ARMH,np.flatnonzero(isin(C,DROP))])); parts.append(dict(name=n,V=p,N=nn,F=f,UV0=a,UV1=b_,W=ww,bk=bk))
    j=cKDTree(V[outer]).query(gr[0])[1]; wn=gaussian_filter_(Wv[outer[j]]); wc=wn[ci%K.NU]; q=parts[0]; o_=len(q['V']); q['V']=np.vstack([q['V'],cp]); q['N']=np.vstack([q['N'],cn]); q['F']=np.vstack([q['F'],cf+o_]); q['UV0']=np.vstack([q['UV0'],sh.U0[ids[ci]]]); q['UV1']=np.vstack([q['UV1'],sh.UV1[ids[ci]]]); q['W']=np.vstack([q['W'],wc])
    o_=len(q['V']); q['V']=np.vstack([q['V'],hp]); q['N']=np.vstack([q['N'],hn]); q['F']=np.vstack([q['F'],hf+o_]); q['UV0']=np.vstack([q['UV0'],np.c_[np.tile(th_*.18,6),np.repeat(lv,170)]]); q['UV1']=np.vstack([q['UV1'],np.tile(sh.UV1[first_[hv[np.argmax(V0[hv,1])]]],(len(hp),1))]); q['W']=np.vstack([q['W'],Wv[hi_]])
    # the wearer's right lower sleeve is the cleaner left one, mirrored, and led on to the right armhole seam
    LS2=[i for i in LS if i not in DROP]; M3=np.array([-1,1,1.]); bl,br=[i for i in DROP if len(cs[i])>470]; bl,br=(bl,br) if cs[bl][:,0].mean()>0 else (br,bl)
    def rng_(bar,mir): return V[C==bar]*(M3 if mir else 1)
    A_,B_=rng_(br,False),rng_(bl,True); cb_=B_.mean(0); ax_=np.linalg.svd(B_-cb_,full_matrices=False)[2][2]; ez=np.array([0,0,1.])-ax_*ax_[2]; ez/=np.linalg.norm(ez); ey=np.cross(ax_,ez); ang=lambda X,c:np.arctan2((X-c)@ey,(X-c)@ez); ca_=A_.mean(0); aa,ab=ang(A_,ca_),ang(B_,cb_); gr_=np.linspace(-np.pi,np.pi,25)[:-1]; wr=lambda x:(x+np.pi)%(2*np.pi)-np.pi
    fld=np.array([np.average(A_,axis=0,weights=np.exp(-(wr(aa-g_)/.3)**2)+1e-9)-np.average(B_,axis=0,weights=np.exp(-(wr(ab-g_)/.3)**2)+1e-9) for g_ in gr_]); print('  right sleeve led by mm: mean',(fld.mean(0)*1e3).round(1),'max %.1f'%(np.linalg.norm(fld,axis=1).max()*1e3))
    def lead(X): u_=ang(X,cb_); f_=np.stack([np.interp(u_,np.r_[gr_,np.pi],np.r_[fld[:,k],fld[0,k]]) for k in range(3)],1); dn=np.linalg.norm(X-cb_,axis=1)*0+abs((X-cb_)@ax_); return X+f_*(1-smooth(.02,.30,dn))[:,None]
    f,(p,nn,a,b_,ww)=compact(cx[bodyT&isin(tt,LS2)&~HIDb],Pc,Nc,sh.U0,sh.UV1,Wc); dn_=abs((p*M3-cb_)@ax_); p=lead(p*M3)*M3-nn*(.0034*(1-smooth(.004,.060,dn_)))[:,None]; rn={str(n):i for i,n in enumerate(rig['names'])}; perm=np.array([rn[n[:-1]+{'R':'L','L':'R'}[n[-1]]] if n[-1] in 'RL' and n[:-1]+'R' in rn else i for n,i in rn.items()]); o_=len(q['V']); mx_=M3
    for k_,v_ in (('V',p*mx_),('N',nn*mx_),('F',f[:,::-1]+o_),('UV0',a),('UV1',b_),('W',ww[:,perm])): q[k_]=np.vstack([q[k_],v_])
    BP=[]; ou=cKDTree(V[use[(~isin(C[use],BTN))]]); oi=use[~isin(C[use],BTN)]   # round buttons in place of the file's eight-sided ones
    for i in [i for i in BTN if cs[i][:,0].mean()>-.4]:
        bv=V[C==i]; c=(bv.min(0)+bv.max(0))/2; ax_=np.linalg.svd(bv-bv.mean(0),full_matrices=False)[2][2]; k_=oi[ou.query(c,k=12)[1]]; no=N[k_][(up_[k_]>.2)].mean(0) if (up_[k_]>.2).any() else ax_; ax_=ax_*np.sign(ax_@no); r=.0088; u_=np.cross(ax_,[0,1,0]); u_/=np.linalg.norm(u_); w_=np.cross(u_,ax_); pr=[(1.0,-.0024),(1.0,.0006),(.93,.0014),(.80,.0014),(.70,.0004),(.0,.0004)]; ph=np.linspace(0,2*np.pi,29); P_=[];N_=[]
        for z,(q_,h_) in enumerate(pr): dr=np.cos(ph)[:,None]*u_+np.sin(ph)[:,None]*w_; P_.append(c+dr*r*q_+ax_*h_); m_=(1.,.0) if z==0 else (.7,.7) if z<=2 else (0,1.) if z in(3,5) else (-.5,.8); N_.append(dr*m_[0]+ax_*m_[1])
        I_=np.arange(6*29).reshape(6,29); a_,b1,c1,d1=I_[:-1,:-1].ravel(),I_[:-1,1:].ravel(),I_[1:,:-1].ravel(),I_[1:,1:].ravel(); f_=np.vstack([np.c_[a_,b1,d1],np.c_[a_,d1,c1]]); P_=np.vstack(P_); N_=np.vstack(N_); N_/=np.linalg.norm(N_,axis=1,keepdims=True); f_=f_ if np.einsum('ij,ij->i',np.cross(P_[f_[:,1]]-P_[f_[:,0]],P_[f_[:,2]]-P_[f_[:,0]]),N_[f_].sum(1)).sum()>0 else f_[:,::-1]; P_=P_+ax_*(.0034 if abs(V0[C==i][:,1].mean()-.535)<.02 else .0075 if V0[C==i][:,1].mean()>.58 else .0024)+np.array([.008 if fig=='petite' and abs(V0[C==i][:,1].mean()-.535)<.02 else 0,0,0]); BP.append((P_,N_,f_,np.tile(Wv[C==i].mean(0),(len(P_),1))))
    z=max(BP,key=lambda z:z[0][:,0].mean()); BP.append((z[0]*mx_,z[1]*mx_,z[2][:,::-1],z[3][:,perm]))
    o_=np.r_[0,np.cumsum([len(z[0]) for z in BP])]; tp=dict(name='trim',V=np.vstack([z[0] for z in BP]),N=np.vstack([z[1] for z in BP]),F=np.vstack([z[2]+o_[k] for k,z in enumerate(BP)]),W=np.vstack([z[3] for z in BP])); tp['UV0']=tp['V'][:,:2].copy(); parts[1]=tp
    parts.append(INN.tee(fig,rig))
    OV=np.vstack([p['V'] for p in parts]+[body[0]]); nv=np.r_[0,np.cumsum([len(p['V']) for p in parts])]; OF=np.vstack([p['F']+nv[k] for k,p in enumerate(parts)]+[body[1]+nv[-1]])
    for p in parts: p['AO']=ao(p['V'],p['N'],OV,OF,64,.22)
    bk_=parts[0].pop('bk'); parts[0]['AO']=np.maximum(parts[0]['AO'],.5); a0=parts[0]['AO']; a0[:len(bk_)]=np.where(bk_,np.maximum(a0[:len(bk_)],.72),a0[:len(bk_)])   # hidden layers never read as dark specks
    mp=dict(detail='jacket-detail.webp',nrm='jacket-nrm.webp'); js=dict(parts=dict(cloth=dict(fabric='twill',tint=True,rough=.9,sheen=.08,maps=mp),inner=dict(fabric='jersey',tint=False,color='#efebe2',rough=.92,sheen=.08,maps={}),trim=dict(fabric='plastic',tint=False,color='#cfc8b8',rough=.42,sheen=0,maps={})),covers=dict(body=['torso','arms']),notes='Buttoned, wearer left over right, top button open. A plain off-white tee neckline (part inner) fills the open collar: wear alone, no other top beneath. Fabric may be set per product (twill, denim, nylon, linen).')
    write(NAME,fig,parts,rig,js)
def gaussian_filter_(a):
    from scipy.ndimage import gaussian_filter1d; return gaussian_filter1d(a,4,axis=0,mode='nearest')
if __name__=='__main__':
    for f in sys.argv[1:]: maps() if f=='maps' else build(f)
