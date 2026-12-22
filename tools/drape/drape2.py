# Drape one garment on a figure, with the arms coming down DURING the cloth simulation, so the armhole folds form by themselves.
#   python3 drape2.py prep  <name>     load, place and sew the garment; find the arm pose its sleeves were made for
#   python3 -I drape2.py sim <name>    Blender cloth simulation (headless)
#   python3 drape2.py post  <name>     smooth, keep off the body, skin, write public/models/<name>-<suffix>.glb
# FIG=petite (the woman, rig-petite.npz) or FIG=tall
import sys, os, numpy as np
STEP,G=sys.argv[1:3]; FIG=os.environ.get('FIG','petite'); T=f'/tmp/drape/{G}-{FIG}2'; REPO='/home/claude/maka-repo'
SUF='made' if FIG=='tall' else 'petite'; RIGF='/tmp/rig/rig.npz' if FIG=='tall' else '/tmp/rig/rig-petite.npz'
UP='/mnt/user-data/uploads/MAKA 3D Assets/'
# src file, size, extra lift, sleeves to pass the arms through
CFG={'tee-classic':dict(src='/tmp/rig/tee-classic_s.glb',tall=(1.2,1.08,1.18),petite=(1.0,.92,1.0)),
     'shirt':dict(src='/tmp/rig/shirt_s.glb',tall=(1.1,1.16,1.12),petite=(.98,1.03,1.02)),
     'coach':dict(src='/tmp/rig/shirt_s.glb',tall=(1.16,1.12,1.2),petite=(1.04,1.0,1.08)),
     'jacket':dict(src='/tmp/rig/jacket_s.glb',tall=(1.13,1.12,1.18),petite=(1.0,1.0,1.06)),
     'biker':dict(src='/tmp/rig/biker_s.glb',tall=(1.13,1.08,1.2),petite=(1.03,.93,1.12)),
     'tee-boxy':dict(src='/tmp/rig/tee-classic_s.glb',tall=(1.3,1.06,1.26),petite=(1.1,.93,1.05)),
     'tee-clo':dict(src='/tmp/rig/tee-clo_s.glb',tall=1.0,petite=(1.03,.93,.98)),
     'hoodie-knit':dict(src='/tmp/rig/hoodie-knit_s.glb',tall=1.17,petite=1.0),'hoodie-clo-down':dict(src='/tmp/rig/hoodie-clo-down_s.glb',tall=1.06),'pants':dict(src=None)}[G]
GROW,LOWER,SETTLE=[int(a) for a in os.environ.get('FR','14,26,22').split(',')]
if STEP!='sim':
    sys.path[:0]=['/tmp/rig','/tmp/drape']; os.environ['RIG']=RIGF
    from gutil import *; from scipy.spatial.transform import Rotation as Rot; import scipy.sparse as ss; from scipy.sparse.csgraph import connected_components
    idx={n:i for i,n in enumerate(names)}
    def pose(Vin,abd,fwd,q=1.0,straight=1.0):
        loc={n:np.eye(3) for n in names}
        for k,sg in (('R',1),('L',-1)):
            ab_,fw_=(abd,fwd) if np.isscalar(abd) else (abd[k=='L'],fwd[k=='L'])
            loc['upper'+k]=Rot.from_rotvec(Rot.from_euler('ZX',[np.radians(sg*ab_),np.radians(fw_)]).as_rotvec()*q).as_matrix()
            a=H[idx['fore'+k]]-H[idx['upper'+k]]; b=H[idx['hand'+k]]-H[idx['fore'+k]]
            loc['fore'+k]=Rot.from_rotvec(Rot.align_vectors([a/np.linalg.norm(a)],[b/np.linalg.norm(b)])[0].as_rotvec()*q*straight).as_matrix()
        Wm={}
        for n,pa in zip(names,parents):
            M=np.eye(4); M[:3,:3]=loc[n]; M[:3,3]=H[idx[n]]-(H[idx[pa]] if pa else 0); Wm[n]=(Wm[pa]@M) if pa else M
        S=np.stack([Wm[n]@np.vstack([np.c_[np.eye(3),-H[idx[n]]],[0,0,0,1]]) for n in names]); Vh=np.c_[Vin,np.ones(len(Vin))]
        return sum(W[:,k:k+1]*np.einsum('nij,nj->ni',S[J[:,k]],Vh)[:,:3] for k in range(4)),Wm
    def edges(F_):
        e=np.sort(np.vstack([F_[:,[0,1]],F_[:,[1,2]],F_[:,[2,0]]]),1); return np.unique(e,axis=0,return_counts=True)
if STEP=='prep':
    from seams import seam_pairs
    if CFG['src']:
        sc=trimesh.load(CFG['src'],process=False); gs=[g for g in (sc.geometry.values() if hasattr(sc,'geometry') else [sc])]
        P=np.vstack([g.vertices for g in gs]).astype(float); UV=np.vstack([g.visual.uv if getattr(g.visual,'uv',None) is not None and np.ndim(g.visual.uv)==2 else np.zeros((len(g.vertices),2)) for g in gs]); o=np.cumsum([0]+[len(g.vertices) for g in gs]); Fh=np.vstack([g.faces+o[i] for i,g in enumerate(gs)]); X_={}
        if G=='tee-clo': r=np.zeros((len(P),1),np.float32); r[o[1]:o[2]]=1; X_={'_RIB':r}
        P*=CFG[FIG]   # (width, length, depth): the tees are men's cuts, so the woman's are graded wider at the hip
    else:      # pants: carried over from the old Petite figure (same mesh, so point for point)
        from glbread import read
        g=read(REPO+'/public/models/pants-petite.glb') if not os.path.exists('/tmp/drape/pants-old.glb') else read('/tmp/drape/pants-old.glb'); P0=g['POSITION'].astype(float); V0=np.load('/tmp/rig/rig-petite-old.npz',allow_pickle=True)['V'].astype(float)
        Fh=g['F'].astype(int); UV=g['TEXCOORD_0']; X_={k:v.reshape(len(P0),-1) for k,v in g.items() if k[0]=='_'}; d,i=cKDTree(V0).query(P0,k=12); w=1/np.maximum(d,1e-3)**2; w/=w.sum(1,keepdims=True); N=trimesh.Trimesh(V,F,process=False).vertex_normals
        P=P0+np.einsum('nk,nkj->nj',w,(V-V0)[i])
    WELD=.003 if CFG['src'] else .0015
    _,wm=np.unique(np.round(P/WELD).astype(np.int64),axis=0,return_inverse=True); wm=wm.ravel()
    def squash(P,wm): n=wm.max()+1; Q=np.zeros((n,3)); np.add.at(Q,wm,P); return Q/np.bincount(wm,minlength=n)[:,None]
    def clean(F_): return F_[(F_[:,0]!=F_[:,1])&(F_[:,1]!=F_[:,2])&(F_[:,0]!=F_[:,2])]
    def uniq(F_): return F_[np.sort(np.unique(np.sort(F_,1),axis=0,return_index=True)[1])]   # inner and outer copies of a panel become one
    PW=squash(P,wm); FW=clean(wm[Fh])
    for md in ({'tee-clo':(.0045,.007,.012),'hoodie-knit':(.0045,.009,.012)}.get(G,() if G in ('jacket','biker') else (.0045,))):
        pr=seam_pairs(PW,FW,md)
        if len(pr):
            _,l=connected_components(ss.coo_matrix((np.ones(len(pr)),(pr[:,0],pr[:,1])),shape=(len(PW),)*2),directed=False); wm=l[wm]; PW=squash(P,wm); FW=clean(wm[Fh]); print('sewn',md,len(pr))
    FW=uniq(FW)
    if G=='hoodie-knit':     # panels still apart along a seam: join open edges that face each other, or an arm finds the gap
        for md in (.006,.009,.012,.014):
            u,c=edges(FW); bv=np.unique(u[c==1]); m_=ss.coo_matrix((np.ones(len(u)*2),(np.r_[u[:,0],u[:,1]],np.r_[u[:,1],u[:,0]])),shape=(len(PW),)*2).tocsr(); near_=m_[bv]
            for _ in range(4): near_=near_+near_@m_
            near_=near_.tocsr(); t_=cKDTree(PW); pr=[]
            for k_,v_ in enumerate(bv):      # an open edge may meet the middle of the other panel, not only its edge
                own=set(near_.indices[near_.indptr[k_]:near_.indptr[k_+1]]); q_,i_=t_.query(PW[v_],k=24); h_=next((i for q,i in zip(q_,i_) if q<md and i!=v_ and i not in own),None)
                if h_ is not None: pr.append((v_,h_))
            pr=np.array(pr).reshape(-1,2)
            if len(pr): _,l=connected_components(ss.coo_matrix((np.ones(len(pr)),(pr[:,0],pr[:,1])),shape=(len(PW),)*2),directed=False); wm=l[wm]; PW=squash(P,wm); FW=uniq(clean(wm[Fh]))
            print('closed',md,len(pr),'open edges',(edges(FW)[1]==1).sum())
    u,c=edges(FW); print('edges shared by 1/2/3+ faces',(c==1).sum(),(c==2).sum(),(c>2).sum()); b=u[c==1]; _,l=connected_components(ss.coo_matrix((np.ones(len(b)),(b[:,0],b[:,1])),shape=(len(PW),)*2),directed=False)
    loops=[]
    for i in np.unique(l[b[:,0]]):
        v=np.unique(b[l[b[:,0]]==i]); q=PW[v]; loops.append((np.linalg.norm(np.ptp(q,axis=0)),q.mean(0),np.ptp(q,axis=0),len(v)))
    loops.sort(key=lambda a:-a[0]); print('points',len(P),'sim points',len(PW),'faces',len(FW),'bounds',PW.min(0).round(3),PW.max(0).round(3)); [print('  open edge',a[1].round(3),'size',a[2].round(3),a[3]) for a in loops[:9]]
    ABD=FWD=0
    if G!='pants':
        mid=np.median(PW[np.abs(PW[:,0])<.12][:,2]); sl=[a for a in loops if abs(a[1][0])>.17 and a[0]>.1]
        # height: the shoulder seam line rests just above the shoulders (cloth top at the shoulder joint's x)
        sx=H[idx['upperR']][0]*.8; near=lambda A_:A_[(np.abs(np.abs(A_[:,0])-sx)<.012)]
        dy=np.percentile(near(V)[:,1],99.7)+.006+float(os.environ.get('LIFT','0'))-np.percentile(near(PW)[:,1],98); bz=V[(np.abs(V[:,1]-H[idx['chest']][1])<.05)&(np.abs(V[:,0])<.12)][:,2]; gz=PW[(np.abs(PW[:,1]+dy-H[idx['chest']][1])<.05)&(np.abs(PW[:,0])<.12)][:,2]
        dz=(bz.min()+bz.max()-gz.min()-gz.max())/2+float(os.environ.get('DZ','0')); P+=[0,dy,dz]; PW+=[0,dy,dz]; print('moved',round(dy,3),round(dz,3))
        def off(ab,fw,S='R'):      # how far the arm runs from the middle of the sleeve
            Wm_=pose(V[:1],ab,fw)[1]; a_,b_,c_=(Wm_[n][:3,3] for n in ('upper'+S,'fore'+S,'hand'+S)); pts=[a_+(b_-a_)*t for t in np.linspace(.45,LEN[0],7)]+[b_+(c_-b_)*t for t in np.linspace(.1,.9,7) if LEN[1]]; e=[]
            u=(b_-a_)/np.linalg.norm(b_-a_)
            for q in pts:
                r=Pm-q; al=r@u; k=r[(np.abs(al)<.015)]; k=k[np.linalg.norm(k,axis=1)<.13]; e.append(np.linalg.norm(k.mean(0)) if len(k)>12 else .1)
            return np.mean(e)
        LEN=(.95,True) if 'hoodie' in G or G in('shirt','coach','jacket','biker') else (.8,False); Pm=PW; ABD,FWD=[],[]
        for S in 'RL':
            best=min((off(ab,fw,S),ab,fw) for ab in range(-16,66,3) for fw in range(-40,31,4)); best=min((off(ab,fw,S),ab,fw) for ab in range(best[1]-3,best[1]+4) for fw in range(best[2]-4,best[2]+5,2)); ABD.append(best[1]); FWD.append(best[2]); print('arm pose',S,best)
    if G=='tee-clo':      # its file has hard creases from another body baked in: iron them out first, and straighten the raw edges
        def nbr(E_): m_=ss.coo_matrix((np.ones(len(E_)*2),(np.r_[E_[:,0],E_[:,1]],np.r_[E_[:,1],E_[:,0]])),shape=(len(PW),)*2).tocsr(); return m_,np.asarray(m_.sum(1)).ravel()
        Ma,da=nbr(edges(FW)[0]); Mb,db=nbr(b); eb=db>0
        def av_(Y): return np.where(eb[:,None],(Mb@Y)/np.maximum(db,1)[:,None],(Ma@Y)/np.maximum(da,1)[:,None])
        for _ in range(60): PW=PW+.6*(av_(PW)-PW); PW=PW-.62*(av_(PW)-PW)
    if G in ('shirt','coach','jacket','biker'): ABD[1],FWD[1]=ABD[0],FWD[0]      # cut symmetrical
    if G=='jacket': ABD,FWD=[33,33],[-17,-17]      # measured: its sleeves are cut at 46 degrees
    if G=='hoodie-knit' and FIG=='petite': ABD,FWD=[-3,-4],[-14,-14]      # measured: the middle of the cuffs (the search is pulled in by the body panel)
    P0,PW0=P.copy(),PW.copy()
    if G in ('jacket','biker'):      # shorten the sleeves to her or his arms before anything is draped
        Wq=pose(V[:1],ABD,FWD)[1]
        for S,sg in (('R',1),('L',-1)):
            a_=Wq['upper'+S][:3,3]; h_=Wq['hand'+S][:3,3]; L_=np.linalg.norm(h_-a_); u_=(h_-a_)/L_
            def short(Q):
                t_=(Q-a_)@u_; on=(Q[:,0]*sg>abs(a_[0])*.9)&(np.linalg.norm(Q-a_-t_[:,None]*u_,axis=1)<.16)&(t_>0); return t_,on
            t_,on=short(PW); tm=np.percentile(t_[on],99.7); goal=L_+.015; print('sleeve',S,'cm too long',round((tm-goal)*100,1)); k0=.12
            for Q in (PW,P):
                t_,on=short(Q); tn=np.where(t_>k0,k0+(t_-k0)*(goal-k0)/(tm-k0),t_); Q[on]+=(u_*(tn-t_)[:,None])[on]
    # slim start body inside the cloth
    kids={n:[c for c,p in zip(names,parents) if p==n] for n in names}; dom=np.array(names)[J[np.arange(len(J)),W.argmax(1)]]; CEN=V.copy()
    for n in names:
        s=dom==n; a=H[idx[n]]
        if not s.any(): continue
        if kids[n]: b=np.mean([H[idx[c]] for c in kids[n]],0)
        else: d=a-H[idx[parents[names.index(n)]]]; b=a+d/np.linalg.norm(d)*.15
        ab=b-a; CEN[s]=a+np.clip(((V[s]-a)@ab)/(ab@ab),0,1)[:,None]*ab
    A=trimesh.Trimesh(V,F,process=False).edges_sparse.astype(float); A=((A+A.T)>0).astype(float); dg=np.asarray(A.sum(1)).ravel()[:,None]
    for _ in range(30): CEN=.5*CEN+.5*(A@CEN)/dg
    if G in ('tee-classic','tee-boxy'):      # folded-under hems and facings: drop the hidden layer, it only fights the outer one in the simulation
        from trimesh.ray.ray_pyembree import RayMeshIntersector
        Vp=pose(V,ABD,FWD)[0]; Cp=pose(CEN,ABD,FWD)[0]; tm=trimesh.Trimesh(PW,FW,process=False); fc=tm.triangles_center; i=cKDTree(Vp).query(fc)[1]; u_=fc-Cp[i]; u_/=np.linalg.norm(u_,axis=1,keepdims=True)
        L_,ri,ti=RayMeshIntersector(tm).intersects_location(fc+u_*.0002,u_,multiple_hits=True); dist=np.linalg.norm(L_-fc[ri],axis=1); hid=np.zeros(len(FW),bool); hid[ri[(dist<.012)&(dist>.0003)&(ti!=ri)]]=True
        ends=[a_[1] for a_ in loops if a_[0]>.09 and abs(a_[1][0])>.2]; lo_=PW[:,1].min(); near_=fc[:,1]<lo_+.05
        for e_ in ends: near_|=np.linalg.norm(fc-e_-[0,dy,dz],axis=1)<.085
        near_&=(fc[:,1]<lo_+.05)|(np.abs(fc[:,0])>.235); hid&=near_; print('hem layer faces',int(hid.sum()),'by the bottom hem',int((hid&(fc[:,1]<lo_+.05)).sum()))
        f_=hid.astype(float); adj=tm.face_adjacency; M_=ss.coo_matrix((np.ones(len(adj)*2),(np.r_[adj[:,0],adj[:,1]],np.r_[adj[:,1],adj[:,0]])),shape=(len(FW),)*2).tocsr(); dd_=np.maximum(np.asarray(M_.sum(1)).ravel(),1)
        for _ in range(4): f_=.4*f_+.6*(M_@f_)/dd_
        kf=f_<.5; cc=trimesh.graph.connected_components(tm.face_adjacency[kf[tm.face_adjacency].all(1)],nodes=np.where(kf)[0]); kf[:]=False; big=[c for c in cc if len(c)>250]; kf[np.concatenate(big)]=True
        print('hidden layer removed',int((~kf).sum()),'faces, pieces left',[len(c) for c in big]); FWk=FW[kf]; ks=set(map(tuple,np.sort(FWk,1))); FH=wm[Fh]; kh=np.array([tuple(t) in ks for t in np.sort(FH,1)]); Fh=Fh[kh]
        us=np.unique(FWk); rr=-np.ones(len(PW),int); rr[us]=np.arange(len(us)); uh=np.unique(Fh); rh=-np.ones(len(P),int); rh[uh]=np.arange(len(uh)); PW=PW[us]; FW=rr[FWk]; wm=rr[wm[uh]]; P=P[uh]; UV=UV[uh]; X_={k:v[uh] for k,v in X_.items()}; Fh=rh[Fh]
        u,c=edges(FW); print('open edges now',(c==1).sum(),'3+',(c>2).sum(),'sim points',len(PW))
    full=pose(V,ABD,FWD)[0]; cl=trimesh.Trimesh(PW,FW,process=False); fac=np.ones(len(V))
    if G!='pants':
        N=cl.vertex_normals; tr=cKDTree(PW)
        for it in range(14):     # shrink the body wherever it is outside the cloth
            Vs=pose(CEN+(V-CEN)*fac[:,None],ABD,FWD)[0]; d,i=tr.query(Vs); 
            sg=np.sign(np.median(np.einsum('ij,ij->i',PW-[0,0,PW[:,2].mean()],N))); out=(np.einsum('ij,ij->i',Vs-PW[i],N[i]*sg)>-.006)&(d<.05)
            if out.sum()<30: break
            m=out.astype(float)
            for _ in range(3): m=np.maximum(m,((A@m[:,None])/dg)[:,0])
            fac*=1-.16*np.clip(m,0,1); fac=np.maximum(fac,.12)
        print('body points still outside',int(out.sum()),'passes',it)
        for _ in range(6): fac=np.minimum(fac,(.5*fac+.5*((A@fac[:,None])/dg)[:,0]))
    else: fac[:]=.86
    VC=V.copy()      # what the cloth lands on: the body with the pants' outline melted into it (no waistband edge to catch on) and slim hands that pass the cuffs
    if G!='pants':
        po=np.load(f'/tmp/drape/pants-{FIG}2_final.npy'); torso=~np.isin(dom,[a_+k for a_ in ('upper','fore','hand','clav') for k in 'RL'])&(V[:,1]>.5)&(V[:,1]<1.12); c0=np.array([0,0,V[torso&(np.abs(V[:,1]-.9)<.03)][:,2].mean()]); ang=lambda Q:np.arctan2(Q[:,2]-c0[2],Q[:,0]); rad=lambda Q:np.hypot(Q[:,0],Q[:,2]-c0[2])
        t_=cKDTree(np.c_[np.cos(ang(po))*.12,np.sin(ang(po))*.12,po[:,1]]); top_=np.percentile(po[:,1],99.5); y_=np.minimum(V[:,1],top_-.02); d_,i_=t_.query(np.c_[np.cos(ang(V))*.12,np.sin(ang(V))*.12,y_],k=14)
        want=np.percentile(rad(po)[i_],85,axis=1)+.003; gr=np.clip(want-rad(V),0,.09)*torso*np.clip((top_+.09-V[:,1])/.09,0,1)
        for _ in range(25): gr=np.maximum(gr*0,.5*gr+.5*((A@gr[:,None])/dg)[:,0])*torso
        VC=V+np.c_[np.cos(ang(V)),0*ang(V),np.sin(ang(V))]*gr[:,None]; hw_=np.isin(dom,['handR','handL']); VC=np.where(hw_[:,None],CEN+(V-CEN)*.5,VC); print('pants melted in, max cm',round(gr.max()*100,1))
    K=[pose(CEN+(V-CEN)*fac[:,None],ABD,FWD)[0],pose(VC,ABD,FWD)[0]]+[pose(VC,ABD,FWD,q)[0] for q in (.8,.6,.4,.2,0.)]
    np.savez(T+'.npz',P=P,Fh=Fh,UV=UV,wm=wm,PW=PW,FW=FW,K=np.array(K),BF=F,P0=P0,PW0=PW0,**{'X'+k:v for k,v in X_.items()})
if STEP=='sim':
    import bpy,time; d=np.load(T+'.npz'); toB=lambda a:np.c_[a[:,0],-a[:,2],a[:,1]]; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; END=GROW+LOWER+SETTLE; sc.frame_start=1; sc.frame_end=END
    def mk(n,V,F):
        me=bpy.data.meshes.new(n); me.from_pydata(toB(V).tolist(),[],F.tolist()); me.update(); o=bpy.data.objects.new(n,me); sc.collection.objects.link(o); return o
    def collide(o,out=.004): o.modifiers.new('c','COLLISION'); o.collision.thickness_outer=out; o.collision.thickness_inner=.004; o.collision.cloth_friction=4
    K=d['K']; fr=[1,GROW]+[GROW+LOWER*(i+1)/5 for i in range(5)]; b=mk('b',K[0],d['BF']); b.shape_key_add(name='Basis')
    for i,k in enumerate(K[1:],1):
        s=b.shape_key_add(name=str(i)); s.data.foreach_set('co',toB(k).ravel().astype(np.float32))
        for j in (i-1,i,i+1):
            if j<len(fr): s.value=1. if j==i else 0.; s.keyframe_insert('value',frame=fr[j])
    act=b.data.shape_keys.animation_data.action
    fcs=act.fcurves if hasattr(act,'fcurves') else [f for l in act.layers for st in l.strips for bg in st.channelbags for f in bg.fcurves]
    for f in fcs:
        for kp in f.keyframe_points: kp.interpolation='LINEAR'
    collide(b)
    c=mk('c',d['PW'],d['FW']); 
    if G=='pants': g=c.vertex_groups.new(name='pin'); y=d['PW'][:,1]; g.add(np.where(y>y.max()-.03)[0].tolist(),1.,'REPLACE')
    m=c.modifiers.new('cloth','CLOTH'); s=m.settings; h=m.collision_settings; s.quality=6; s.mass=.2; s.air_damping=2.
    if G=='pants': s.vertex_group_mass='pin'
    s.tension_stiffness=s.compression_stiffness=15; s.shear_stiffness=8; s.bending_stiffness=float(os.environ.get('BEND','1.5')); s.tension_damping=s.compression_damping=s.shear_damping=8; s.bending_damping=1.
    h.collision_quality=3; h.distance_min=.003; h.use_self_collision=os.environ.get('SELF','1')=='1' and G!='pants'; h.self_distance_min=.002; h.self_friction=2
    e=s.effector_weights; e.gravity=.05; e.keyframe_insert('gravity',frame=1); e.gravity=1.; e.keyframe_insert('gravity',frame=GROW); m.point_cache.frame_end=END; t=time.time()
    for f in range(1,END+1):
        sc.frame_set(f)
        if f%10==0: print('frame',f,round(time.time()-t),'s',flush=True)
    ev=c.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; o=np.zeros(len(ev.vertices)*3,np.float32); ev.vertices.foreach_get('co',o); o=o.reshape(-1,3); np.save(T+'_out.npy',np.c_[o[:,0],o[:,2],-o[:,1]]); print('done',round(time.time()-t),'s, points',len(o))
if STEP=='post':
    from glbw import write_skinned
    d=np.load(T+'.npz'); X=np.load(T+'_out.npy').astype(float); FW,Fh,wm=d['FW'],d['Fh'],d['wm']
    A=trimesh.Trimesh(X,FW,process=False).edges_sparse.astype(float); A=((A+A.T)>0).astype(float); dg=np.maximum(np.asarray(A.sum(1)).ravel(),1)[:,None]; av=lambda Y:(A@Y)/dg
    if G in ('jacket','biker'):      # heavy cloth: keep the jacket's own shape and only the broad part of the movement
        D_=X-d['PW']
        for _ in range(45 if G=='biker' else 14): D_=.5*D_+.5*av(D_)
        X=d['PW']+D_
    for _ in range(int(os.environ.get('SMOOTH','3'))): X=X+.5*(av(X)-X); X=X-.52*(av(X)-X)*.9
    ue_,ce_=edges(FW); be_=ue_[ce_==1]; Mb=ss.coo_matrix((np.ones(len(be_)*2),(np.r_[be_[:,0],be_[:,1]],np.r_[be_[:,1],be_[:,0]])),shape=(len(X),)*2).tocsr(); nb_=np.asarray(Mb.sum(1)).ravel()
    if G!='pants':
        for _ in range(12): X=np.where((nb_==2)[:,None],.5*X+.5*(Mb@X)/np.maximum(nb_,1)[:,None],X)      # raw edges run smooth
    if G.startswith('tee'):      # short sleeves fall close to the arm instead of winging out
        for k,sg in (('R',1),('L',-1)):
            a_,b_=H[idx['upper'+k]],H[idx['fore'+k]]; L_=np.linalg.norm(b_-a_); u_=(b_-a_)/L_; t_=(X-a_)@u_/L_; r_=X-a_-(t_*L_)[:,None]*u_; rr=np.linalg.norm(r_,axis=1); side=np.clip((r_[:,0]*sg/np.maximum(rr,1e-6)+.35)/.6,0,1); av_=V[np.isin(np.array(names)[J[np.arange(len(J)),W.argmax(1)]],['upper'+k])]; ta=(av_-a_)@u_/L_; ra=np.linalg.norm(av_-a_-(ta*L_)[:,None]*u_,axis=1); lim=np.percentile(ra[(ta>.4)&(ta<.9)],90)+.017
            w_=np.clip((t_-.12)/.4,0,1); w_=w_*w_*(3-2*w_)*side*(X[:,0]*sg>.12)*(rr<.25)
            new=np.where(rr>lim,lim+.2*(rr-lim),rr); X=X+r_*((new/np.maximum(rr,1e-6)-1)*w_)[:,None]
            m_e=w_*np.clip((t_-.35)/.2,0,1)
            for _ in range(14): X=X+(.5*m_e)[:,None]*(np.where((nb_==2)[:,None],(Mb@X)/np.maximum(nb_,1)[:,None],av(X))-X)      # sleeve ends lie flat
        for _ in range(3): X=np.where((nb_>0)[:,None],X,X+.35*(av(X)-X))
    if G in ('shirt','coach'):      # sleeves end at the wrist: ease the extra length up the forearm
        nd=np.array(names)[J[np.arange(len(J)),W.argmax(1)]][cKDTree(V).query(X)[1]]
        for k in 'RL':
            a_,b_=H[idx['fore'+k]],H[idx['hand'+k]]; L_=np.linalg.norm(b_-a_); u_=(b_-a_)/L_; t_=(X-a_)@u_; on=np.isin(nd,['fore'+k,'hand'+k,'upper'+k])&(t_>0)&(np.linalg.norm(X-a_-t_[:,None]*u_,axis=1)<.14); tm_=np.percentile(t_[on],99.5); goal=L_+.012
            sl_=d['PW'][:,0]*(1 if k=='R' else -1); low_=sl_>.66*sl_.max(); o_=(on|low_).astype(float)      # lower sleeve, told apart by the garment as it was cut
            for _ in range(10): o_=.5*o_+.5*av(o_[:,None])[:,0]
            ax_=np.linalg.norm(X-a_-t_[:,None]*u_,axis=1); on=(low_|(o_>.3)&(ax_<.17))&(t_>0); mv_=np.where(on,t_*(goal/tm_-1),0)[:,None]*u_
            for _ in range(4): mv_=.5*mv_+.5*av(mv_)
            if tm_>goal: X=X+mv_
            t2=(X-a_)@u_; r2=X-a_-t2[:,None]*u_; n2=np.linalg.norm(r2,axis=1); end=low_&(t2>.75*goal); X=X+np.where((end&(n2>.052))[:,None],r2*(.052/np.maximum(n2,1e-6)-1)[:,None],0)      # no loose cloth outside the cuff
            m2=(low_&(t2>.55*goal)).astype(float)[:,None]
            for _ in range(8): X=X+.4*m2*(np.where((nb_==2)[:,None],(Mb@X)/np.maximum(nb_,1)[:,None],av(X))-X)
            if tm_>goal: print('sleeve eased cm',round((tm_-goal)*100,1))
    if G in ('shirt','coach'):      # woven cloth: iron out the finest dents, keep the folds
        for _ in range(7): X=np.where((nb_>0)[:,None],X,X+.5*(av(X)-X))
    cs=[(V,trimesh.Trimesh(V,F,process=False).vertex_normals,.005)]
    if G!='pants': cs.append((d['K'][-1],trimesh.Trimesh(d['K'][-1],F,process=False).vertex_normals,.004))
    for it in range(8):
        for B_,N_,gap in cs:
            q,i=cKDTree(B_).query(X); sd=np.einsum('ij,ij->i',X-B_[i],N_[i]); p=N_[i]*(np.clip(gap-sd,0,.02)*(q<.04))[:,None]
            for _ in range(2): p=np.where(np.abs(p).sum(1)[:,None]>0,.8*p+.2*av(p),av(p))
            X=X+p
    q,i=cKDTree(V).query(X,k=10); w=1/np.maximum(q,.004)**2; Wb=np.zeros((len(X),len(names)))
    for a in range(10):
        for b in range(4): np.add.at(Wb,(np.arange(len(X)),J[i[:,a],b]),w[:,a]*W[i[:,a],b])
    Wb/=Wb.sum(1,keepdims=True)
    for _ in range(12): Wb=.5*Wb+.5*av(Wb)
    N=trimesh.Trimesh(X,FW,process=False).vertex_normals
    for _ in range(2): N=.6*N+.4*av(N)
    N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-6)
    UV=d['UV'].copy(); EX={k[1:]:d[k].astype(np.float32) for k in d.files if k.startswith('X_')}; XO,NO,wo=X[wm],N[wm],wm
    if os.environ.get('STRIPS'):   # seam allowance: a narrow strip tucked under every seam edge, so no gap shows between panels
        BNv=trimesh.Trimesh(V,F,process=False).vertex_normals; IN=BNv[cKDTree(V).query(X)[1]]
        nc,lc=connected_components(ss.coo_matrix((np.ones(len(FW)*2),(np.r_[FW[:,0],FW[:,1]],np.r_[FW[:,1],FW[:,2]])),shape=(len(X),)*2),directed=False); big_=np.bincount(lc)[lc]>600
        e3=np.vstack([FW[:,[0,1,2]],FW[:,[1,2,0]],FW[:,[2,0,1]]]); k_=np.sort(e3[:,:2],1); _,iv,ct=np.unique(k_,axis=0,return_inverse=True,return_counts=True); be=e3[ct[iv.ravel()]==1]; mid=(X[be[:,0]]+X[be[:,1]])/2; ed=X[be[:,1]]-X[be[:,0]]; out=mid-X[be[:,2]]; out-=ed*(np.einsum('ij,ij->i',out,ed)/np.maximum(np.einsum('ij,ij->i',ed,ed),1e-12))[:,None]; out/=np.maximum(np.linalg.norm(out,axis=1,keepdims=True),1e-9)
        hit=(cKDTree(X).query(mid+out*.010)[0]<.009)&big_[be[:,0]]; be,out=be[hit],out[hit]; vs=np.unique(be[:,:2]); vo=np.zeros((len(X),3)); np.add.at(vo,be[:,0],out); np.add.at(vo,be[:,1],out); vo/=np.maximum(np.linalg.norm(vo,axis=1,keepdims=True),1e-9)
        first=np.zeros(len(X),int); first[wm]=np.arange(len(wm)); m_=len(XO); rk=-np.ones(len(X),int); rk[vs]=np.arange(len(vs)); XO=np.vstack([XO,X[vs]-IN[vs]*.0015,X[vs]+vo[vs]*.007-IN[vs]*.0045]); NO=np.vstack([NO,N[vs],N[vs]]); wo=np.r_[wm,vs,vs]; UV=np.vstack([UV,UV[first[vs]],UV[first[vs]]+.002]); a_,b_=rk[be[:,0]]+m_,rk[be[:,1]]+m_; s_=len(vs); Fh=np.vstack([Fh,np.c_[a_,b_,b_+s_],np.c_[a_,b_+s_,a_+s_]]); print('seam strips',len(be))
    if G in ('jacket','biker'):      # the sheet has done its work: hand over to the real jacket
        from jackets import ride
        XO,Fh,NO,UV,Wb,tr_=ride(d,X,FW,Wb,G,V,F); wo=np.arange(len(XO)); EX={} if G=='biker' else {'_TRIM':tr_}
    elif G!='pants':      # tiny slits left between stitches: fill them (real openings have far longer edges)
        u,c=edges(FW); nb={}
        for a_,b_ in u[c==1]: nb.setdefault(a_,set()).add(b_); nb.setdefault(b_,set()).add(a_)
        cyc=[]
        while nb:
            v=next(iter(nb)); path=[v]; at={v:0}
            while True:
                n_=nb.get(path[-1])
                if not n_:      # dead end: step back
                    z=path.pop(); nb.pop(z,None); at.pop(z,None)
                    if not path: break
                    continue
                w_=n_.pop(); nb[w_].discard(path[-1])
                for q_ in (path[-1],w_):
                    if q_ in nb and not nb[q_]: nb.pop(q_)
                if w_ in at:
                    k_=at[w_]; cyc.append(path[k_:]); [at.pop(z) for z in path[k_+1:]]; path=path[:k_+1]
                else: at[w_]=len(path); path.append(w_)
        fill=[]
        for cy in cyc:
            q=X[cy]; per=np.linalg.norm(q-np.roll(q,1,0),axis=1).sum()
            if len(cy)<3: continue
            area=np.linalg.norm(np.cross(q-q.mean(0),np.roll(q,-1,0)-q.mean(0)).sum(0))/2
            if area>.004 or (per>.12 and area/per**2>.02): continue      # long and thin: a slit; round: a real opening
            cy=list(cy)
            while len(cy)>3:
                q=X[cy]; j=np.linalg.norm(np.roll(q,1,0)-np.roll(q,-1,0),axis=1).argmin(); fill.append((cy[j-1],cy[j],cy[(j+1)%len(cy)])); cy.pop(j)
            fill.append(tuple(cy))
        if fill:
            fl=np.array(fill); m_=len(XO); vs=np.unique(fl); rk=np.zeros(len(X),int); rk[vs]=np.arange(len(vs)); first=np.zeros(len(X),int); first[wm]=np.arange(len(wm)); XO=np.vstack([XO,X[vs]]); NO=np.vstack([NO,N[vs]]); wo=np.r_[wo,vs]; UV=np.vstack([UV,UV[first[vs]]]); EX={k:np.vstack([v,v[first[vs]]]) if len(v)==m_ else v for k,v in EX.items()}; Fh=np.vstack([Fh,rk[fl]+m_])
        print('loops',len(cyc),'slit triangles',len(fill))
    if G in ('shirt','coach'):
        from tailor import tailor
        bo=trimesh.Trimesh(V,F,process=False).vertex_normals[cKDTree(V).query(X)[1]]; ow=N if np.einsum('ij,ij->i',N,bo).mean()>0 else -N; print('cloth facing out',round((np.einsum('ij,ij->i',N,bo)>0).mean(),2))
        p_,f_,n_,uv_,fl_=tailor(X,FW,ow,G,H[idx['neck']][1],V); near_=cKDTree(X).query(p_)[1]; e_=np.linalg.norm(X[FW[:,0]]-X[FW[:,1]],axis=1).mean(); fu=np.zeros((len(X),2)); fu[wm]=d['UV']; us=np.median(np.linalg.norm(fu[FW[:,0]]-fu[FW[:,1]],axis=1))/e_
        k_=len(XO); XO=np.vstack([XO,p_]); NO=np.vstack([NO,n_]); wo=np.r_[wo,near_]; UV=np.vstack([UV,uv_*us]); Fh=np.vstack([Fh,f_+k_]); EX={'_TRIM':np.vstack([np.zeros((k_,1),np.float32),fl_])}; print('tailored',len(f_),'faces, texture units per metre',round(us,1))
    if G!='pants' and G!='hoodie-knit':      # soft contact shadows, measured on the finished shape and stored with it
        from trimesh.ray.ray_pyembree import RayMeshIntersector
        _,fi_,iv_=np.unique(np.round(XO,5),axis=0,return_index=True,return_inverse=True); iv_=iv_.ravel(); q_=XO[fi_]; nn_=NO[fi_]; bo=trimesh.Trimesh(V,F,process=False).vertex_normals[cKDTree(V).query(q_)[1]]
        if G not in ('shirt','coach') and np.einsum('ij,ij->i',nn_,bo).mean()<0: nn_=-nn_
        rm=RayMeshIntersector(trimesh.Trimesh(np.vstack([XO,V]),np.vstack([Fh,F+len(XO)]),process=False)); rg=np.random.default_rng(1); D_=rg.normal(size=(40,3)); D_/=np.linalg.norm(D_,axis=1)[:,None]; oc=np.zeros(len(q_)); wt=np.zeros(len(q_))
        for dv in D_:
            c_=nn_@dv; dirs=np.where(c_[:,None]<0,-dv,dv); c_=np.abs(c_); L_,ri,_=rm.intersects_location(q_+nn_*.002+dirs*.0015,dirs,multiple_hits=False); dd_=np.full(len(q_),9.); dd_[ri]=np.linalg.norm(L_-q_[ri],axis=1); oc+=c_*np.clip(1-dd_/.09,0,1)**.7; wt+=c_
        ao=np.clip(1-1.0*oc/wt,.25,1)[iv_].astype(np.float32)[:,None]
        if '_TRIM' in EX: fl_all=EX['_TRIM']; ao=np.where((fl_all>.2)&(fl_all<.5),ao*.6,ao).astype(np.float32); EX['_TRIM']=(fl_all>.5).astype(np.float32)
        EX['_AO']=ao; print('shadow',ao.min().round(2),ao.mean().round(2))
    if os.environ.get('UVK'): UV=UV*float(os.environ['UVK'])
    top=np.argsort(-Wb,1)[:,:4]; Wt=np.take_along_axis(Wb,top,1); Wt/=Wt.sum(1,keepdims=True); np.save(T+'_final.npy',X)
    n=write_skinned(f'{REPO}/public/models/{dict([('tee-boxy','tee-clo')]).get(G,G)}-{SUF}.glb',XO,Fh,top[wo].astype(np.uint16),Wt[wo].astype(np.float32),H,names,parents,UV=UV,name=G,extra={'NORMAL':NO.astype(np.float32),**EX})
    print('saved',n//1024,'KB')
