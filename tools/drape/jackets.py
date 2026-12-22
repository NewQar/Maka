# Layered jackets (hundreds of pieces: panels, inner copies, buttons, zips). The main outside panels become a light sheet that is
# draped (drape2.py); every piece then rides along with that sheet.
#   python3 jackets.py source                       -> /tmp/rig/<name>_s.glb (sheet) and /tmp/drape/<name>_full.npz (all pieces)
#   FIG=tall python3 jackets.py finish <name>       after drape2.py prep + sim
import sys,os,numpy as np,trimesh; from scipy.spatial import cKDTree
CF={'jacket':dict(src='/tmp/new/denim.obj',u=.01),'biker':dict(src='/tmp/new/biker.obj',u=1.)}
def ss_(a,b,v): t=np.clip((v-a)/(b-a),0,1); return t*t*(3-2*t)
def source(name):
    c=CF[name]; m=trimesh.load(c['src'],force='mesh',process=False); m.vertices=m.vertices*c['u']; m.vertices[:,0]-=(m.bounds[0,0]+m.bounds[1,0])/2
    ps=list(m.split(only_watertight=False)); ctr=lambda q:q.bounds.mean(0); used=set(); outer=[]; keep=[]
    axis=lambda V:np.where(np.abs(V[:,:1])<.2,np.linalg.norm(V[:,[0,2]],axis=1)[:,None],0)
    for a,q in enumerate(ps):
        if a in used: continue
        tw=[b for b in range(a+1,len(ps)) if b not in used and len(ps[b].faces)==len(q.faces) and np.abs(ctr(ps[b])-ctr(q)).max()<.012]; tw=[b for b in tw if np.median(cKDTree(ps[b].vertices).query(q.vertices[::5])[0])<.006]; used.add(a)
        if tw:
            b=tw[0]; used.add(b); r=ps[b]; i=cKDTree(q.vertices).query(r.vertices)[1]; d=r.vertices-q.vertices[i]; s=np.einsum('ij,ij->i',d,q.vertex_normals[i]).mean()   # which copy is outside: the one its own normals point away from the other
            big=lambda z:np.linalg.norm((z.vertices-np.array([0,0,m.vertices[:,2].mean()]))[:,[0,2]],axis=1).mean() if abs(ctr(z)[0])<.17 else z.area
            o=q if big(q)>=big(r) else r; outer.append(o); keep.append(o); 
        else: keep.append(q); (outer.append(q) if q.area>.006 and not q.is_watertight else None)
    allm=trimesh.util.concatenate(keep); print(name,'pieces',len(ps),'kept',len(keep),'faces',len(allm.faces)); V=allm.vertices.copy(); F=allm.faces; zc=(V[:,2].min()+V[:,2].max())/2
    if name=='jacket':      # it is modelled hanging open: bring the two front edges together
        ys=np.arange(.02,.60,.02); lo_,hi_=[],[]; P=trimesh.sample.sample_surface(trimesh.Trimesh(V,F,process=False),300000,seed=1)[0]
        for y in ys:
            q=np.sort(P[(np.abs(P[:,1]-y)<.012)&(P[:,2]>zc+.03)&(np.abs(P[:,0])<.09)][:,0]); g=np.diff(q); j=g.argmax(); lo_.append(q[j]); hi_.append(q[j+1])
        sm=lambda v:np.convolve(np.r_[[v[0]]*4,v,[v[-1]]*4],np.ones(9)/9,'valid'); lo_,hi_=sm(np.array(lo_)),sm(np.array(hi_)); print('front gap cm',((hi_-lo_)*100).round(1)[::4]); L_=np.interp(V[:,1],ys,lo_); H_=np.interp(V[:,1],ys,hi_); mid=(L_+H_)/2
        w=ss_(zc-.02,zc+.05,V[:,2])*(1-.55*ss_(.56,.68,V[:,1])); right=V[:,0]>mid; V[:,0]+=np.where(right,-(H_-mid+.004)*(1-ss_(.05,.24,V[:,0]-mid)),(mid-L_+.004)*(1-ss_(.05,.24,mid-V[:,0])))*w
    # one continuous sheet round the outside: fill the jacket with its openings capped, take the outer skin, then drop the caps
    from scipy import ndimage as ni; from skimage.measure import marching_cubes
    P=trimesh.sample.sample_surface(trimesh.Trimesh(V,F,process=False),900000,seed=2)[0]; h=.006; r=.011; o=P.min(0)-.05; dim=np.ceil((P.max(0)+.05-o)/h).astype(int); G=np.zeros(dim,bool); ix=((P-o)/h).astype(int); G[tuple(ix.T)]=True
    def cap(Q):
        hl=trimesh.convex.convex_hull(Q); lo,hi=((Q.min(0)-o)/h).astype(int),((Q.max(0)-o)/h).astype(int)+1; g=np.stack(np.meshgrid(*[np.arange(a,b) for a,b in zip(lo,hi)],indexing='ij'),-1).reshape(-1,3); c=o+(g+.5)*h; inside=(hl.face_normals@c.T-(hl.face_normals*hl.triangles_center).sum(1)[:,None]).max(0)<.002; G[tuple(g[inside].T)]=True
    tor=np.abs(P[:,0])<.24; y0=P[tor][:,1].min(); y1=P[:,1].max(); cap(P[tor&(P[:,1]<y0+(.10 if name=='jacket' else .03))]); cap(P[(P[:,1]>y1-(.085 if name=='jacket' else .03))&(np.abs(P[:,0])<(.066 if name=='jacket' else .12))])
    for sg in (1,-1):
        q=P[P[:,0]*sg>.30]; ax=np.linalg.svd(q[::20]-q.mean(0),full_matrices=False)[2][0]; ax=ax*np.sign(ax[0]*sg); t=q@ax; cap(q[t>np.percentile(t,99.9)-(.09 if name=='jacket' else .03)])
    dist=ni.distance_transform_edt(~G)*h
    mid_=tuple(((np.array([0,(y0+y1)/2,zc])-o)/h).astype(int))
    for r_ in (r,.014,.017,.021,.026):      # widen until the inside is really closed off
        out_,_=ni.label(dist>=r_); solid=out_!=out_[0,0,0]; print('gap closing',r_,'inside sealed',bool(solid[mid_]))
        if solid[mid_]: break
    if r_>r:      # and bring the skin back to the usual distance
        solid=ni.distance_transform_edt(solid)*h>(r_-r)
    d_in=ni.distance_transform_edt(solid)-ni.distance_transform_edt(~solid); d_in=ni.gaussian_filter(d_in.astype(float),.8)
    v,f,_,_=marching_cubes(d_in,0); v=o+(v+.5)*h; S=trimesh.Trimesh(v,f,process=False)
    if S.volume<0: f=f[:,::-1]; S=trimesh.Trimesh(v,f,process=False)
    v=v-S.vertex_normals*r; T=cKDTree(P); dd,i=T.query(v); w=(dd<.012)[:,None]*.6; v=v+w*(P[i]-v); A=S.edges_sparse.astype(float); A=((A+A.T)>0).astype(float); dg=np.asarray(A.sum(1)).ravel()[:,None]
    for _ in range(4): v=.5*v+.5*(A@v)/dg
    dd=T.query(v)[0]; k=(dd[f]<.0125).all(1); f=f[k]; cc=trimesh.graph.connected_components(trimesh.Trimesh(v,f,process=False).face_adjacency,nodes=np.arange(len(f))); f=f[max(cc,key=len)]; u=np.unique(f); rr=-np.ones(len(v),int); rr[u]=np.arange(len(u)); v,f=v[u],rr[f]
    q=trimesh.Trimesh(v,f,process=False); n=int(os.environ.get('N','40000'))
    import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); me=bpy.data.meshes.new('m'); me.from_pydata(v.tolist(),[],f.tolist()); ob=bpy.data.objects.new('m',me); bpy.context.scene.collection.objects.link(ob); md=ob.modifiers.new('d','DECIMATE'); md.ratio=min(1,n/len(f)); ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; ev.calc_loop_triangles(); v=np.array([a.co[:] for a in ev.vertices]); f=np.array([t.vertices[:] for t in ev.loop_triangles])
    q=trimesh.Trimesh(v,f,process=False); e=np.sort(q.edges,1); u,c=np.unique(e,axis=0,return_counts=True); print('sheet',len(v),len(f),'open edges',(c==1).sum(),'3+',(c>2).sum(),'bounds',v.min(0).round(3),v.max(0).round(3))
    trimesh.Trimesh(v,f,visual=trimesh.visual.TextureVisuals(uv=np.zeros((len(v),2))),process=False).export(f'/tmp/rig/{name}_s.glb'); np.savez(f'/tmp/drape/{name}_full.npz',V=V,F=F,N=trimesh.Trimesh(V,F,process=False).vertex_normals,UV=allm.visual.uv,src=v,PID=np.concatenate([np.full(len(q.vertices),i) for i,q in enumerate(keep)]))
def ride(d,X,FW,Wb,name,body=None,bodyF=None):
    """every piece of the jacket follows the draped sheet: nearest sheet points, each with its own turn"""
    f=np.load(f'/tmp/drape/{name}_full.npz'); P0=d['P0']; A_=np.array([np.polyfit(f['src'][:,k],P0[:,k],1) for k in range(3)]); V=f['V']*A_[:,0]+A_[:,1]; N=f['N']/A_[:,0]; N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9); PW=d['PW0']; T=cKDTree(PW)
    _,nb=T.query(PW,k=16); a=PW[nb]-PW[:,None]; b=X[nb]-X[:,None]; C=np.einsum('nki,nkj->nij',b,a); U,_,Vt=np.linalg.svd(C); D=np.ones((len(PW),3)); D[:,2]=np.sign(np.linalg.det(U@Vt)); R=np.einsum('nij,nj,njk->nik',U,D,Vt)
    n0=trimesh.Trimesh(PW,FW,process=False).vertex_normals; q,i=T.query(V,k=24); ok=np.einsum('nkj,nj->nk',n0[i],n0[i[:,0]])>.0      # stay on the same side of the sheet
    w=np.exp(-(q/.012)**2)*ok+1e-12*(np.arange(24)==0); w/=w.sum(1,keepdims=True); Y=(w[:,:,None]*(X[i]+np.einsum('nkij,nkj->nki',R[i],V[:,None]-PW[i]))).sum(1); M=(w[:,:,None]*np.einsum('nkij,nj->nki',R[i],N)).sum(1); M/=np.maximum(np.linalg.norm(M,axis=1,keepdims=True),1e-9); W=np.einsum('nk,nkj->nj',w,Wb[i])
    if name=='biker' and body is not None and body[:,1].max()<1.8:      # the woman's: a little longer in the waist, so it meets her pants all round
        nm=np.load('/tmp/rig/rig-petite.npz',allow_pickle=True)['names']; arm=W[:,[i for i,n in enumerate(nm) if str(n)[:-1] in('upper','fore','hand')]].sum(1); Y[:,1]-=.042*(1-ss_(.98,1.18,Y[:,1]))*(1-ss_(.2,.6,arm))
    if body is not None:      # nothing of the body shows through
      for body,gap in ((d['K'][-1],.012),(body,.006)):      # first the pants' outline, then the body itself
        BN=trimesh.Trimesh(body,bodyF,process=False).vertex_normals; TB=cKDTree(body)
        for it in range(10):
            q,i=TB.query(Y,k=4); sd=np.einsum('nkj,nkj->nk',Y[:,None]-body[i],BN[i]).mean(1); p=BN[i].mean(1)*(np.clip(gap-sd,0,.03)*(q[:,0]<.05))[:,None]; p[~np.isfinite(p)]=0
            if it==0: print('pieces under the skin',int((sd<0).sum()),'deepest cm',round(-sd[q[:,0]<.05].min()*100,1))
            tq,ti=cKDTree(Y).query(Y,k=12); p=np.maximum(np.abs(p),0)*np.sign(p); p=.5*p+.5*p[ti].mean(1); Y=Y+p
    M=np.nan_to_num(M); M[np.abs(M).sum(1)<.1]=[0,0,1]
    uv=f['UV'].copy(); trim=np.zeros((len(V),1),np.float32); pid=f['PID']; S=f['V']
    if name=='biker': uv[:,1]=1-uv[:,1]
    else:
        for k in np.unique(pid):
            j=pid==k; v=S[j]; e=np.ptp(v,axis=0); c=v.mean(0)
            if e.max()<.024 and np.sort(e)[1]>.009 and np.sort(e)[1]/np.sort(e)[2]>.72: trim[j]=1
            if abs(c[0])>.25:      # sleeve: threads run along the arm
                sg=np.sign(c[0]); ax=np.array([sg*.72,-.69,0]); ax/=np.linalg.norm(ax); r=np.array([ax[1],-ax[0],0]); cen=np.array([sg*.36,.44,0]); g=v-cen; uv[j]=np.c_[np.arctan2(g[:,2],g@r)*.075,g@ax]*743*A_[0,0]
            else: uv[j]=np.c_[v[:,0]*A_[0,0],v[:,1]*A_[1,0]]*743
        print('button points',int(trim.sum()))
    return Y,f['F'],M,uv,W,trim
if __name__=='__main__' and sys.argv[1]=='source': [source(n) for n in (sys.argv[2:] or CF)]
