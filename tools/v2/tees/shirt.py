"""Overshirt: python3 shirt.py <tall|petite> -> jacket-<fig>. One unbroken body from the long-sleeve pattern; placket, pockets, flaps, collar and cuffs are raised layers sewn on top, so nothing can tear open."""
import sys,time; sys.path.append('/home/claude/maka/tools/v2/layers')
from build import *; import build as B_; from view import snap,body,SKIN; from make import FIG,SPEC
from matplotlib.tri import Triangulation
import shirtcollar as K
S={'tall':dict(W=.332,Wh=.328,L=.762,Xs=.284,sd=.052,ad=.250,Xn=.083,df=.08,db=.014,caph=.150,ls=.368,wo=.285,cuff=True,cl=.222,cw=.060,v=dict(xe=.030,dc=.074,dv=.162,xv=-.0165),pk=dict(x=.092,y=.232,w=.124,h=.136,f=.048)),
 'petite':dict(W=.306,Wh=.310,L=.690,Xs=.253,sd=.046,ad=.224,Xn=.076,df=.07,db=.012,caph=.136,ls=.342,wo=.250,cuff=True,cl=.190,cw=.055,v=dict(xe=.027,dc=.066,dv=.147,xv=-.0165),pk=dict(x=.083,y=.212,w=.108,h=.120,f=.043))}
PW=.033
def make(fig):
    s=dict(S[fig],dens=dict(hem=1.6,sleeve=1.)); g=draft(s); P=g['P']; T=FIG[fig]
    for q in'RL': p=P['sl'+q]; ring=g['sim'][g['off']['sl'+q]+p.seg['hem']][:-1]; ribbon(g,ring,np.full(len(ring),s['cl']/len(ring)),s['cw'],5,1.0,'cuff'+q)
    # firmer where a real shirt is interfaced: front edges and placket
    c=g['uv'][g['F']].mean(1); pn=g['pan'][:len(g['F'])]; v=s['v']; tg=g['tag'].copy(); tg=tg.astype('U10'); y=c[:,1]; ex=np.interp(y,[s['L']-v['dv'],s['L']-v['dc']],[0,v['xe']]); tg[:len(pn)][(pn=='front')&(np.abs(c[:,0])<ex+.022)]='placket'; tg[:len(pn)][np.isin(pn,['slR','slL'])]='sleeve'; g['tag']=tg
    constraints(g,kb=4.2e-5,kbs=dict(hem=1.1e-4,placket=1.6e-4,cuffR=4e-4,cuffL=4e-4,sleeve=5e-5),ces=dict(cuffR=1e-5,cuffL=1e-5),rho=.22)
    a0=14 if fig=='tall' else 22; X=start(g,lambda n,x:(x-T['c'])*T['s']+T['to'],tube=(fig,a0)); off=np.full(g['ns'],.0055); i=g['sim'][:len(g['uv'])]; pc=np.repeat(list(P),[len(p.P) for p in P.values()]); up=np.isin(pc,['front','back'])&(g['uv'][:,1]>s['L']-.20); off[i[up]]=.0085
    return g,drape(g,fig,X,a0,off=off)
class Sew:
    """pattern point -> place on the draped panel"""
    def __init__(s,g,x,NS,k): p=g['P'][k]; s.p=p; s.X=x[g['sim'][g['off'][k]:g['off'][k]+len(p.P)]]; s.N=NS[g['sim'][g['off'][k]:g['off'][k]+len(p.P)]]; s.S=g['sim'][g['off'][k]:g['off'][k]+len(p.P)]; s.t=Triangulation(p.P[:,0],p.P[:,1],p.F); s.f=s.t.get_trifinder(); s.kd=cKDTree(p.P)
    def __call__(s,Q):
        Q=np.asarray(Q,float).reshape(-1,2).copy(); i=s.f(Q[:,0],Q[:,1])
        for _ in range(12):
            b=i<0
            if not b.any(): break
            c=s.p.P[s.kd.query(Q[b],k=6)[1]].mean(1); Q[b]+=(c-Q[b])*.25; i=s.f(Q[:,0],Q[:,1])
        t=s.p.F[np.maximum(i,0)]; A,B,C=s.p.P[t[:,0]],s.p.P[t[:,1]],s.p.P[t[:,2]]; d=(B[:,0]-A[:,0])*(C[:,1]-A[:,1])-(B[:,1]-A[:,1])*(C[:,0]-A[:,0]); v=((Q[:,0]-A[:,0])*(C[:,1]-A[:,1])-(Q[:,1]-A[:,1])*(C[:,0]-A[:,0]))/d; w=((B[:,0]-A[:,0])*(Q[:,1]-A[:,1])-(B[:,1]-A[:,1])*(Q[:,0]-A[:,0]))/d; W=np.c_[1-v-w,v,w]; n=(s.N[t]*W[...,None]).sum(1); return (s.X[t]*W[...,None]).sum(1),n/np.linalg.norm(n,axis=1,keepdims=True),s.S[t[np.arange(len(t)),W.argmax(1)]]
def patch(part,sew,G,h,uvf,o0=(0,0)):
    """raised layer. G (nv,nu,2) pattern grid, rows going up; h height (scalar or (nv,nu)); rim rolls down to the cloth"""
    nv,nu=G.shape[:2]; X,N,Si=sew(G); hh=np.broadcast_to(h,(nv,nu)).ravel(); I=np.arange(nv*nu).reshape(nv,nu); a,b,c,d=I[:-1,:-1].ravel(),I[:-1,1:].ravel(),I[1:,:-1].ravel(),I[1:,1:].ravel(); F=[np.c_[a,b,d],np.c_[a,d,c]]; V=[X+N*hh[:,None]]; NN=[N]; U=[G.reshape(-1,2)]; SS=[Si]
    rim=np.r_[I[0,:],I[1:,-1],I[-1,-2::-1],I[-2:0:-1,0]]; g=G.reshape(-1,2)[rim]; C=G.reshape(-1,2).mean(0); t=np.roll(g,-1,0)-np.roll(g,1,0); o=np.c_[t[:,1],-t[:,0]]; o/=np.linalg.norm(o,axis=1,keepdims=True); e=1e-3; Xo,_,_=sew(g+o*e); O=Xo-X[rim]; O-=N[rim]*(O*N[rim]).sum(1,keepdims=True); O/=np.maximum(np.linalg.norm(O,axis=1,keepdims=True),1e-9); m=len(rim); k=nv*nu; hr=hh[rim][:,None]
    V[0][rim]=V[0][rim]; NN[0]=NN[0].copy()
    rings=[(X[rim]+N[rim]*hr,N[rim]),(X[rim]+O*.0006+N[rim]*(hr-.0004),N[rim]+O),(X[rim]+O*.0007+N[rim]*np.minimum(hr*.4,hr-.0009),O+N[rim]*.3),(X[rim]+O*.0007-N[rim]*.0006,O)]
    for r,(p,n) in enumerate(rings): V.append(p);NN.append(n);U.append(g+o*(.0004*r));SS.append(Si[rim])
    j=np.arange(m); j1=(j+1)%m
    for r in range(len(rings)-1): A,B=k+r*m,k+(r+1)*m; F+=[np.c_[A+j,B+j,B+j1],np.c_[A+j,B+j1,A+j1]]
    V=np.vstack(V);NN=np.vstack(NN);U=np.vstack(U); part.add(V,NN,U+np.array(o0),uvf(U),np.vstack(F),np.concatenate(SS))
def grid(x0,x1,y0,y1,h=.011): nu,nv=max(3,int((x1-x0)/h)+1),max(3,int((y1-y0)/h)+1); return np.stack(np.meshgrid(np.linspace(x0,x1,nu),np.linspace(y0,y1,nv)),-1)
def along(Q,X,Y,reach):
    """arc length and distance to a polyline for texels closer than reach"""
    a=arc(Q); n=max(2,int(a[-1]/.0004)); s=np.linspace(0,a[-1],n); D=at(Q,s); d,i=cKDTree(D).query(np.c_[X.ravel(),Y.ravel()],distance_upper_bound=reach); u=s[np.minimum(i,n-1)]; return u.reshape(X.shape),np.where(np.isfinite(d),d,9.).reshape(X.shape)
def undertee(fig,rig,x,NS,full,lo,h,yV):
    """the neck of our own crew tee (tee-clo), tucked just inside the shirt"""
    from scipy.ndimage import map_coordinates as mc
    T={p['name']:p for p in makaglb.read(OUT+f'tee-clo-{fig}.glb')}; fl=lambda a:a.astype(float)/(np.iinfo(a.dtype).max if a.dtype.kind in'iu' else 1); V=[];N=[];F=[];U=[];J=[];W=[];k=0
    for n in('cloth','rib'):
        p=T[n]; P=p['POSITION'].astype(float); f=p['F']; Nn=fl(p['NORMAL'])
        if n=='cloth': zc=T['rib']['POSITION'][:,2].mean(); ok=(P[:,1]>yV-.045)&(np.abs(P[:,0])<.105)&(P[:,2]>zc)&(Nn[:,2]>-.1); f=f[ok[f].all(1)]
        ok=(np.abs(P[:,0])<.066)&(P[:,2]>T['rib']['POSITION'][:,2].mean()+.012); f=f[ok[f].all(1)]   # only what the open collar can show
        q=np.unique(f); mp=np.zeros(len(P),int); mp[q]=np.arange(len(q)); V.append(P[q]);N.append(Nn[q]);F.append(mp[f]+k);U.append(p['TEXCOORD_0'][q]);J.append(p['JOINTS_0'][q].astype(np.uint16));W.append(fl(p['WEIGHTS_0'][q]));k+=len(q)
    V=np.vstack(V); t=cKDTree(x); gr=np.stack(np.gradient(nd.gaussian_filter(full,1.5),h),-1); nb=cKDTree(V).query(V,k=60)[1]   # neighbours take in both faces of the rib, so the band moves as one piece and keeps its thickness
    for _ in range(12):
        d,i=t.query(V,k=5); w=1/np.maximum(d,1e-3)**2; w/=w.sum(1,keepdims=True); n=(NS[i]*w[...,None]).sum(1); e=(((V[:,None]-x[i])*NS[i]).sum(2)*w).sum(1); m=np.where(d[:,0]<.03,np.clip(e+.0040,0,.006),0); D=-n*m[:,None]
        q=((V-lo)/h).T; b=mc(full,q,order=1,mode='nearest'); g_=np.stack([mc(gr[...,c],q,order=1,mode='nearest') for c in range(3)],1); g_/=np.maximum(np.linalg.norm(g_,axis=1,keepdims=True),1e-9); r=np.clip(.0012-b,0,.006); r=r[nb].max(1); D=D*(r==0)[:,None]*.5+g_*r[:,None]; D=D[nb].mean(1); V=V+D[nb].mean(1)
    return dict(name='inner',V=V,N=np.vstack(N),F=np.vstack(F),UV0=np.vstack(U),J=np.vstack(J),W=np.vstack(W),UV1=np.zeros((len(V),2)))
def finish(g,x,fig):
    name='jacket'; s=g['spec']; rig=makaglb.load_rig(fig); P,off,sim=g['P'],g['off'],g['sim']; x=x.astype(float); v=s['v']; L=s['L']
    from scipy.ndimage import map_coordinates as mc
    rings=band_rings(g); lines=seam_lines(g)+[sim[off['front']+np.r_[P['front'].seg[a],P['front'].seg[b][1:]]] for a,b in(('neckR','vR'),('vL','neckL'))]+[sim[off['back']+P['back'].seg['neck']]]; keep=np.ones(len(x)); keep[np.concatenate([r.ravel() for r in rings])]=0; keep[np.concatenate(lines)]=0
    x=ring_smooth(x,rings,6); x=line_smooth(x,lines,40); x=smooth(x,g['adj'],4,.45,keep); x=calm(x,g['adj'],keep); x=line_smooth(x,lines,30)
    fld=field(fig); full,lo,h=fld[3],fld[1],fld[2]; gr=np.stack(np.gradient(nd.gaussian_filter(full,1.),h),-1); need=np.full(len(x),.0030); pc=np.repeat(list(P),[len(p.P) for p in P.values()]); u_=np.isin(pc,['front','back'])&(g['uv'][:,1]>L-.17); need[sim[u_]]=.0062
    for _ in range(25): q=((x-lo)/h).T; d=mc(full,q,order=1,mode='nearest'); n=np.stack([mc(gr[...,k],q,order=1,mode='nearest') for k in range(3)],1); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); b=d<need; x[b]+=n[b]*(need[b]+.0002-d[b])[:,None]
    x=ring_smooth(x,rings,2); Fc=g['Fs'][:len(g['F'])]; NS=vnorm(x,Fc); NS=smooth(NS,g['adj'],2,.3); NS/=np.maximum(np.linalg.norm(NS,axis=1,keepdims=True),1e-9)
    at_=Atlas(); hr,hd=s['hemr']; T=.0026; strips={}
    for k,p in P.items(): a,b=p.P.min(0),p.P.max(0); at_.put(k,(a[0]-.003,a[1]-.003,b[0]+.003,b[1]+.003),1500.)
    for k in('front','back'):
        p=P[k]; R=p.rows['hem']; u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p.P[R[0]],axis=0),axis=1))]; u-=u[-1]/2; LL=u[-1]*2; strips[k]=(u,LL); at_.put((k,'hem'),(-LL/2-.001,-.0062,LL/2+.001,hr*hd+.0005),2900.)
    pk=s['pk']; yc=L-v['dc']; yV=L-v['dv']; ptop=L-pk['y']; at_.put('plk',(-.001,-.001,yc+.001,PW+.001),1850.); at_.put('pkt',(-pk['w']/2-.002,-.002,pk['w']/2+.002,pk['h']+.002),1850.); at_.put('flp',(-pk['w']/2-.004,-.002,pk['w']/2+.004,pk['f']+.002),1850.); at_.put('col',(-.212,-.004,.212,.112),1850.); at_.put('btn',(-.0075,-.0075,.0075,.0075),5200.); at_.put('cuf',(-.001,-.003,s['cl']+.001,s['cw']+.0035),1850.)
    at_.pack(); cl=Part('cloth'); li=Part('lining'); tr=Part('trim')
    for k,p in P.items():
        i0=np.array(list(P).index(k))*.37; q=sim[off[k]:off[k]+len(p.P)]; Nn=NS[q]; X=x[q]; m=p.tag=='main'; vs=np.unique(p.F[m]); mp=np.full(len(p.P),-1); mp[vs]=np.arange(len(vs)); cl.add(X[vs],Nn[vs],p.P[vs]+i0,at_.uv(k,p.P[vs]),mp[p.F[m]],q[vs])
        if k in('front','back'):
            R=p.rows['hem']; u,LL=strips[k]; mm=len(u); f=p.F[p.tag=='hem']; vs=R.ravel(); mp=np.full(len(p.P),-1); mp[vs]=np.arange(len(vs)); up=X[R[1]]-X[R[0]]; up/=np.linalg.norm(up,axis=1,keepdims=True); NN=Nn[R].copy(); NN[0]=Nn[R[0]]*.9-up*.45; cl.add(X[vs],NN.reshape(-1,3),p.P[vs]+i0,at_.uv((k,'hem'),np.c_[np.tile(u,len(R)),np.repeat(np.arange(len(R))*hd,mm)]),mp[f],q[vs])
            nn=Nn[R[0]]; c=X[R[0]]; prof=[(c,nn*.9-up*.45),(c-nn*.0004-up*.0009,nn*.45-up),(c-nn*(T-.0004)-up*.0009,-nn*.45-up),(c-nn*T,-nn*.9-up*.45)]+[(X[R[j]]-Nn[R[j]]*T,-Nn[R[j]]) for j in(1,2)]; e=X[R[2]]*.7+X[R[3]]*.3; prof+=[(e-Nn[R[2]]*T,-Nn[R[2]]+up*.6),(e-Nn[R[2]]*.0006,-Nn[R[2]]*.2+up)]; a=len(prof); vv=np.r_[0,.0008,.0016,.0024,np.linspace(.0030,.0060,a-4)]; I=np.arange(a*mm).reshape(a,mm); A,B,C,D=I[:-1,:-1].ravel(),I[:-1,1:].ravel(),I[1:,:-1].ravel(),I[1:,1:].ravel(); cl.add(np.vstack([z[0] for z in prof]),np.vstack([z[1] for z in prof]),np.tile(p.P[R[0]],(a,1))+i0+np.c_[np.zeros(a*mm),np.repeat(-vv*4,mm)],at_.uv((k,'hem'),np.c_[np.tile(u,a),np.repeat(-vv,mm)]),np.r_[np.c_[A,C,D],np.c_[A,D,B]],np.tile(q[R[0]],a))
            y=p.P[:,1]; top=y.max(); lk=(y>.018)&(y<.11)|(np.linalg.norm(p.P-[0,top],axis=1)<(.20 if k=='back' else .19)); f=p.F[lk[p.F].all(1)]; vs=np.unique(f); mp=np.full(len(p.P),-1); mp[vs]=np.arange(len(vs)); th=np.where(y>.2,.0019,.0011); li.add(X[vs]-Nn[vs]*th[vs][:,None],-Nn[vs],p.P[vs]+i0,at_.uv(k,p.P[vs]),mp[f][:,::-1],q[vs])
    # rolled rim on the open V edges
    fs=Sew(g,x,NS,'front'); pf=P['front']; ed=np.r_[pf.seg['vR'],pf.seg['vL'][1:]]; Xe,Ne=fs.X[ed],fs.N[ed]; t=np.gradient(Xe,axis=0); O=np.cross(t,Ne); O/=np.linalg.norm(O,axis=1,keepdims=True); ctr=np.array([0,1.,0]); O*=np.sign((O@ctr))[:,None]; pr=[(Xe,Ne+O*.3),(Xe+O*.0008-Ne*.0005,Ne*.4+O),(Xe+O*.0008-Ne*.0015,O-Ne*.4),(Xe-Ne*.0021,-Ne+O*.3)]; M=len(ed); I=np.arange(4*M).reshape(4,M); A,B,C,D=I[:-1,:-1].ravel(),I[:-1,1:].ravel(),I[1:,:-1].ravel(),I[1:,1:].ravel(); f=np.r_[np.c_[A,B,D],np.c_[A,D,C]]; VV=np.vstack([z[0] for z in pr]);NN=np.vstack([z[1] for z in pr]); f=f if np.einsum('ij,ij->',np.cross(VV[f[:,1]]-VV[f[:,0]],VV[f[:,2]]-VV[f[:,0]]),NN[f[:,0]])>0 else f[:,::-1]; cl.add(VV,NN,np.tile(pf.P[ed],(4,1)),at_.uv('front',np.tile(pf.P[ed],(4,1))),f,np.tile(fs.S[ed],4))
    # placket on the wearer's left, up the open edge
    ny=int(yc/.0085); ys=np.linspace(.0004,yc-.001,ny); x0=np.where(ys<yV,v['xv'],v['xv']+(v['xe']-v['xv'])*(ys-yV)/(yc-yV)); G=np.stack([x0[:,None]+np.linspace(0,PW,5)[None],np.repeat(ys[:,None],5,1)],-1); xf=lambda U:np.c_[U[:,0]-np.where(U[:,1]<yV,v['xv'],v['xv']+(v['xe']-v['xv'])*(np.minimum(U[:,1],yc)-yV)/(yc-yV)),U[:,1]]; patch(cl,fs,G,.0013,lambda U:at_.uv('plk',xf(U)[:,::-1]),(.003,0))
    for sd in(1,-1):
        cx=sd*pk['x']; patch(cl,fs,grid(cx-pk['w']/2,cx+pk['w']/2,ptop-pk['h'],ptop),.0013,lambda U:at_.uv('pkt',U-[cx,ptop-pk['h']]),(.11,.07)); y1=ptop+.010; G=grid(cx-pk['w']/2-.0015,cx+pk['w']/2+.0015,y1-pk['f'],y1,.009); z=np.clip((y1-G[...,1])/pk['f'],0,1); patch(cl,fs,G,.0024+.0016*z**2,lambda U:at_.uv('flp',U-[cx,y1-pk['f']]),(.23,.05))
    # cuffs
    for nme,r in g['ribs'].items():
        ids=r['ids']; J,M=ids.shape; Xr=x[ids]; w=r['width']; u=np.r_[0,np.cumsum(r['len'])]; cyc=np.arange(M+1)%M; fr=vnorm(x,r['F']); Nr=fr[ids]; Nr=np.roll(Nr,1,1)+Nr*2+np.roll(Nr,-1,1); Nr/=np.linalg.norm(Nr,axis=2,keepdims=True); t=.0030; lv=-(Xr[1]-Xr[0]); lv/=np.linalg.norm(lv,axis=1,keepdims=True); up=Xr[-1]-Xr[-2]; up/=np.linalg.norm(up,axis=1,keepdims=True); N0=NS[ids[0]]; Nm=N0+Nr[0]; Nm/=np.linalg.norm(Nm,axis=1,keepdims=True)
        prof=[(Xr[0]+lv*.0016-N0*.0004,N0*.3+lv,-.0014),(Xr[0]+lv*.0012+N0*.0011,N0+lv*.5,-.0008),(Xr[0]-lv*.0006+Nm*.0017,Nm,.0006)]+[(Xr[j]+Nr[j]*t/2,Nr[j],w*j/(J-1)) for j in range(1,J-1)]+[(Xr[-1]+Nr[-1]*t/2-up*.0012,Nr[-1],w-.0010),(Xr[-1]+Nr[-1]*t*.36,Nr[-1]*.75+up*.65,w),(Xr[-1]+up*.0005,up,w+.0008),(Xr[-1]-Nr[-1]*t*.36,-Nr[-1]*.75+up*.65,w+.0016),(Xr[-1]-Nr[-1]*t/2-up*.0012,-Nr[-1],w+.0020)]+[(Xr[j]-Nr[j]*t/2,-Nr[j],w+.0020+.0003*(J-1-j)) for j in range(J-2,-1,-1)]
        a=len(prof); vv=np.array([z[2] for z in prof]); I=np.arange(a*(M+1)).reshape(a,M+1); A,B,C,D=I[:-1,:-1].ravel(),I[:-1,1:].ravel(),I[1:,:-1].ravel(),I[1:,1:].ravel(); uu=u if nme[-1]=='R' else u[-1]-u; cl.add(np.vstack([z[0][cyc] for z in prof]),np.vstack([z[1][cyc] for z in prof]),np.c_[np.tile(u,a),np.repeat(vv,M+1)],at_.uv('cuf',np.c_[np.tile(uu,a),np.repeat(vv,M+1)]),np.r_[np.c_[A,D,B],np.c_[A,C,D]],np.tile(ids[0][cyc],a))
    # collar
    a=sim[off['front']+pf.seg['neckR']][::-1]; b=sim[off['back']+P['back'].seg['neck']][::-1]; c=sim[off['front']+pf.seg['neckL']][::-1]; nk_=np.r_[a,b[1:],c[1:]]; ou=np.unique(np.r_[fs.S,sim[off['back']:off['back']+len(P['back'].P)]]); ou=ou[(x[ou,1]>x[nk_,1].min()-.16)]; near=cKDTree(x[ou]); 
    # the two sides are drafted as one: an even collar on the average of both, resting on whichever side stands higher
    np_=x[nk_]; q=np.linspace(0,1,161); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np_,axis=0),axis=1))]; np_=np.stack([np.interp(q*d[-1],d,np_[:,k]) for k in range(3)],1); mx=np.array([-1,1,1.]); x0_=np_[[0,-1],0].mean(); sh_=np.array([x0_,0,0]); ns_=((np_-sh_)+((np_-sh_)*mx)[::-1])/2+sh_; K.LEAN[:]=[.46,.14] if fig=='tall' else [.30,.22]; gr_=K.build(ns_,x[ou],NS[ou],gap=.0042)
    from scipy.ndimage import gaussian_filter1d as g1
    lr=[i for i,(k,_) in enumerate(K.rows()) if k=='l']; tk=cKDTree(x[ou])
    for _ in range(4):
        X=gr_[lr].reshape(-1,3); d_,j_=tk.query(X,k=5); wt=1/np.maximum(d_,1e-4)**2; wt/=wt.sum(1,keepdims=True); n_=(NS[ou][j_]*wt[...,None]).sum(1); h_=(((X[:,None]-x[ou][j_])*NS[ou][j_]).sum(2)*wt).sum(1).reshape(len(lr),K.NU); lift=np.maximum(.0036-h_,0); lift=np.maximum(lift,g1(g1(lift,3,axis=1,mode='nearest'),1.5,axis=0,mode='nearest')); lift[0]*=.3; lift=g1(lift,1.5,axis=1,mode='nearest'); gr_[lr]+=lift[...,None]*n_.reshape(len(lr),K.NU,3)
    
    for _ in range(6):   # never into the neck
        X=gr_.reshape(-1,3); q=((X-lo)/h).T; b=mc(full,q,order=1,mode='nearest'); n_=np.stack([mc(gr[...,c],q,order=1,mode='nearest') for c in range(3)],1); n_/=np.maximum(np.linalg.norm(n_,axis=1,keepdims=True),1e-9); r=np.clip(.0040-b,0,.004).reshape(gr_.shape[:2]); r=np.maximum(r,g1(r,3,axis=1,mode='nearest')); gr_=gr_+r[...,None]*n_.reshape(gr_.shape)
    cp,cn_,cf,ci=K.solid(gr_); UVc,_=K.flat(); wS=nk_[cKDTree(x[nk_]).query(gr_[0])[1]]; cl.add(cp,cn_,UVc[ci]+[.4,.9],at_.uv('col',UVc[ci]),cf,wS[ci%K.NU])
    q_=gr_[[2,4,8]]; dd=mc(full,((q_.reshape(-1,3)-lo)/h).T,order=1,mode='nearest').reshape(3,-1); print('stand to neck mm (front end, side, back): mid',(dd[0][[0,20,45]]*1e3).round(1),'top',(dd[1][[0,20,45]]*1e3).round(1)); dn=mc(full,((cp-lo)/h).T,order=1,mode='nearest'); print('collar to neck min mm %.1f'%(dn.min()*1e3))
    # buttons
    by=np.linspace(yV-.012,.095 if fig=='tall' else .085,6); bx=v['xv']+PW/2; X,N,Si=fs(np.c_[np.full(6,bx),by]); BT=[(X[i]+N[i]*.0014,N[i],Si[i]) for i in range(6)]
    for nme,r in g['ribs'].items(): ids=r['ids']; M=ids.shape[1]; j=int(round(M*(.66 if nme[-1]=='R' else .34)))%M; fr=vnorm(x,r['F']); n=fr[ids[2:4,j]].mean(0); n/=np.linalg.norm(n); BT.append((x[ids[2:4,j]].mean(0)+n*.0016,n,ids[0,j]))
    rd=.0062; ph=np.linspace(0,2*np.pi,25); pr=[(1.,-.0006,1.,0.),(1.,.0012,1.,.1),(.93,.0020,.6,.8),(.80,.0021,-.1,1.),(.68,.0015,-.3,1.),(.0,.0014,0.,1.)]
    for c,n,si in BT:
        e=np.cross([0,1.,0],n); e/=np.linalg.norm(e); w_=np.cross(n,e); dr=np.cos(ph)[:,None]*e+np.sin(ph)[:,None]*w_; VV=np.vstack([c+dr*rd*a+n*z for a,z,_,_ in pr]); NN=np.vstack([dr*q1+n*q2 for _,_,q1,q2 in pr]); UU=np.vstack([np.c_[np.cos(ph),np.sin(ph)]*rd*a for a,*_ in pr]); I=np.arange(len(pr)*25).reshape(len(pr),25); A,B,C,D=I[:-1,:-1].ravel(),I[:-1,1:].ravel(),I[1:,:-1].ravel(),I[1:,1:].ravel(); tr.add(VV,NN,UU,at_.uv('btn',UU),np.r_[np.c_[A,B,D],np.c_[A,D,C]],np.full(len(VV),si))
    parts=[cl.out(),li.out(),tr.out()]; io=np.unique(np.concatenate([sim[off[k]:off[k]+len(P[k].P)] for k in('front','back')])); by_=x[sim[off['front']+pf.seg['vR'][-1]],1]; inn=undertee(fig,rig,x[io],NS[io],full,lo,h,by_)
    # ---- maps
    rects={'front':[],'back':[]}; hw=pk['w']/2; R=lambda a,b,c,d:np.array([[a,c],[b,c],[b,d],[a,d],[a,c]]); 
    for sd in(1,-1): rects['front']+=[R(sd*pk['x']-hw,sd*pk['x']+hw,ptop-pk['h'],ptop+.010)]
    rects['front']+=[np.array([[v['xv'],0],[v['xv'],yV],[v['xe'],yc]]),np.array([[v['xv']+PW,0],[v['xv']+PW,yV],[v['xe']+PW,yc]])]; yk=L+s['back']-(.105 if fig=='tall' else .095); shapes={}
    def st1(u,d,at0,ph=0.): return stitches(u,d,at0,pitch=.0032,gap=.0007,w=.00028,phase=ph)
    for k,p in P.items():
        segs={n:p.P[I] for n,I in p.seg.items() if n not in('hem','neck','neckR','neckL')}
        def f(X,Y,den,k=k,segs=segs,seed=list(P).index(k)):
            H=np.zeros(X.shape);t=np.ones(X.shape)
            for i,(n,Q) in enumerate(segs.items()):
                u,d=along(Q,X,Y,.03); fell=n[:3] in('arm','sid') if k=='back' else n[:3]=='arm' ; H+=.00013*np.exp(-(d/.010)**2)*(noise1(u,.0075,seed*9+i)+.8*noise1(u,.019,seed*9+i+50))
                if n[0]!='v': H+=-.0006*np.exp(-(d/.0012)**2)+.00020/(1+np.exp(np.clip((d-.0085)/.0006,-50,50))); t*=1-.30*np.exp(-(d/.0010)**2)-.05*np.exp(-(d/.006)**2)
                if n[0]=='v' or fell or (k=='front' and n[:2]=='sh'): h1,t1=st1(u,np.where((n[0]!='v')|(Y>yV+.006),d,9.),.0052 if n[0]=='v' else .0068); H+=h1;t*=t1
            for q in rects.get(k,[]): _,d=along(q,X,Y,.012); t*=1-.20*np.exp(-(d/.0022)**2)
            if k=='back':
                d=Y-yk; H+=-.0007*np.exp(-(d/.0011)**2)+.00025/(1+np.exp(np.clip(-d/.0006,-50,50)))+.00012*np.exp(-(d/.010)**2)*(noise1(X,.0075,91)+.8*noise1(X,.02,92)); t*=1-.32*np.exp(-(d/.0010)**2)-.05*np.exp(-(d/.006)**2); h1,t1=st1(X,Y,yk+.0022); h2,t2=st1(X,Y,yk+.0080,.4); H+=h1+h2;t*=t1*t2
            if k[:2]=='sl':  # sleeve placket above the cuff
                ux=s['wo']*(.16 if k=='slR' else -.16); q=R(ux-.011,ux+.011,-.004,.105); u,d=along(q,X,Y,.012); H+=-.0004*np.exp(-(d/.0009)**2); t*=1-.24*np.exp(-(d/.0010)**2); ins=(np.abs(X-ux)<.011)&(Y<.105); H+=ins*.0003; h1,t1=st1(u,np.where(ins,d,9.),.0022); H+=h1;t*=t1
            r=np.random.default_rng(seed); H+=nd.gaussian_filter(r.normal(size=X.shape),.022*den)*.022*den*3.5*.00010; return H,t
        shapes[k]=f
    for k in('front','back'):
        def f(X,Y,den,LL=strips[k][1],seed=31 if k=='front' else 47): H=pucker(X,Y,.0190,.00013,.010,seed); h1,t1=st1(X,Y,.0200); h2,t2=st1(X,Y,.0018,.3); e=np.exp(-((np.abs(X)-LL/2)/.0011)**2); return H+h1+h2+.0003/(1+np.exp(np.clip((Y-.0215)/.0006,-50,50)))-.0006*e,t1*t2*(1-.08*np.exp(-((Y-.0222)/.0013)**2))*(1-.28*e)
        shapes[(k,'hem')]=f
    def box(w,h_,at0,top=True):
        def f(X,Y,den,cx=0.):
            dx=w/2-np.abs(X-cx); db=Y; dt=h_-Y if top else np.full(Y.shape,9.); d=np.minimum(np.minimum(dx,db),dt); u=np.where(dx<=np.minimum(db,dt),Y,X); H=pucker(X,Y*0,0,.00008,1,5)*np.exp(-(d/.008)**2); h1,t1=st1(u,d,at0); return H+h1,t1*(1-.10*np.exp(-(d/.0009)**2))
        return f
    fp=box(PW,9.,.0050,False); shapes['plk']=lambda X,Y,den:fp(Y-PW/2,X+.004,den); shapes['pkt']=box(pk['w'],pk['h'],.0022); shapes['flp']=box(pk['w']+.003,pk['f'],.0050)
    def fc(X,Y,den):
        u=np.linspace(-1,1,K.NU); ed=.110-np.abs(Y*0); d=np.minimum(.110-Y,np.where(Y>.034,.21-np.abs(X),9.)); uu=np.where(.110-Y<.21-np.abs(X),X,Y); h1,t1=st1(uu,d,.0062); H=pucker(X,Y,.108,.00008,.008,71); e=np.exp(-((Y-.001)/.0012)**2); return H+h1-.0004*e,t1*(1-.2*e)*(1-.08*np.exp(-(d/.0010)**2))
    shapes['col']=fc
    def fu(X,Y,den):
        w=s['cw']; c=s['cl']*.66-.012; h1,t1=st1(X,w-Y,.0050); h2,t2=st1(X,Y,.0045,.4); e=np.exp(-((X-c)/.0009)**2)*(Y>0)*(Y<w); h3,t3=st1(Y,X-c,.0045); return h1+h2+h3-.0006*e+.0003*(X>c)*(X<c+.03)*0+pucker(X,Y,.002,.00012,.007,83)-.0003*np.exp(-(Y/.0009)**2),t1*t2*t3*(1-.38*e)*(1-.18*np.exp(-(Y/.0010)**2))
    shapes['cuf']=fu
    def fb(X,Y,den):
        t=np.ones(X.shape);H=np.zeros(X.shape)
        for a in(1,-1):
            for b in(1,-1): d=np.hypot(X-a*.0013,Y-b*.0013); m=1/(1+np.exp(np.clip((d-.00072)/.00010,-50,50))); t*=1-.72*m; H-=.0004*m
            th=np.exp(-((X-a*.0013)/.00035)**2)*(np.abs(Y)<.0013); t=t*(1-.25*th); H+=.0003*th
        r=np.hypot(X,Y); t*=1-.18*np.exp(-((r-.0043)/.0004)**2); return H,t
    shapes['btn']=fb
    sz=maps(at_,shapes,None,f'{name}-{fig}',(84,88))
    kind=np.zeros(len(x),int)
    for k in('slR','slL'): kind[sim[off[k]:off[k]+len(P[k].P)]]=1
    for r in g['ribs'].values(): kind[r['ids'][1:]]=1
    W=skin(x,rig,kind,True); A=g['adj']; D=1/np.maximum(np.asarray(A.sum(1)).ravel(),1)
    for _ in range(40): W=.5*W+.5*(A@W)*D[:,None]
    J,w=topJ(W); 
    for p in parts: p['J'],p['W']=J[p['S']],w[p['S']]
    parts.append(inn); ao(parts,rig); parts[0]['AO']=np.maximum(parts[0]['AO'],.22)
    size=makaglb.write(OUT+f'{name}-{fig}.glb',parts,rig); mp=dict(detail=f'{name}-{fig}-detail.webp',nrm=f'{name}-{fig}-nrm.webp')
    json.dump({'parts':{'cloth':dict(fabric='twill',tint=True,rough=.9,sheen=.1,maps=mp),'lining':dict(fabric='twill',tint=True,rough=.95,sheen=.05,maps={}),'trim':dict(fabric='plastic',tint=False,color='#d3ccbd',rough=.4,sheen=0,maps=mp),'inner':dict(fabric='jersey',tint=False,color='#efebe2',rough=.92,sheen=.1,maps={})},'covers':{'body':[['torso','arms']]},'notes':'Overshirt drafted from the lstee pattern (tools/v2/tees/shirt.py). Buttoned, wearer left over right, top button open, off-white tee neckline inside: wear alone. Fabric may be set per product (twill, nylon, linen).'},open(OUT+f'{name}-{fig}.json','w'),indent=1)
    print(name,fig,'%.2f MB'%(size/1e6),{p['name']:len(p['F']) for p in parts},'maps kB',sz); return parts
if __name__=='__main__':
    for fig in sys.argv[1:] or('tall','petite'):
        t=time.time(); f_=W_+f'x-jacket-{fig}.npz'; g,x=make(fig); parts=finish(g,x,fig); V,F=body(fig); cy=1.3 if fig=='tall' else 1.2; C=dict(cloth=(.42,.55,.66),lining=(.36,.48,.6),trim=(.95,.92,.85),inner=(.93,.91,.87)); M=[(V,F,SKIN)]+[(p['V'],p['F'],C[p['name']],p['N']) for p in parts]; snap(W_+f'p-jacket-{fig}.jpg',M,px=640,focus=(0,cy,0,.95)); snap(W_+f'n-jacket-{fig}.jpg',M,views=(0,40,320,180),px=640,focus=(0,cy+.24,0,.40)); print('s',round(time.time()-t))
