# Oversized hoodie made from the mannequin's body: rib hem band and cuffs, kangaroo pocket, drawstrings,
# and a hood (up: grown from the head; down: folded behind the neck).
import sys, os; sys.path.insert(0,'/tmp/rig')
from gutil import *
from glbw import write_skinned
HOOD=sys.argv[1]  # 'up' or 'down'
HEM_TOP=0.985; BAND=0.06; CUFF=0.05
nz=V[:,2]+0.03; ang=np.arctan2(x,nz)
neckY=1.585-0.03*np.clip(np.cos(ang),0,1)**1.5
sleeve=ARM&(y>0.995)
torso=(~ARM)&(y>=HEM_TOP)&(y<neckY)
headR=(~ARM)&(y>=neckY)
if HOOD=='up':
    # face opening: an oval on the front of the head that runs down to the neckline
    hc=np.array([0,1.74,0.005]); a=np.degrees(np.abs(np.arctan2(x, z-hc[2])))
    face=(z>hc[2]-0.01)&(a<62)&(y<1.86)&(y>neckY-0.01)&(((y-1.72)/0.15)**2+(x/0.085)**2<1.0) | ((z>0.03)&(np.abs(x)<0.06)&(y>neckY-0.005)&(y<1.66))
    keep=torso|sleeve|(headR&~face)
else:
    keep=torso|sleeve
c=Cloth(keep); print('cut',len(c.G))
src_y=y[c.src]
ease=np.where(sleeve[c.src],0.03,0.035); ease=np.where(src_y>neckY[c.src]+0.01, 0.03+0.025*sst(1.62,1.9,src_y), ease)
c.inflate(ease, its=45)
# hood peak: push the top-back of the hood up and back a little so it reads as fabric, not a helmet
if HOOD=='up':
    hb=(src_y>1.8)&(z[c.src]<0.02); c.G[hb]+=np.c_[np.zeros(hb.sum()),np.full(hb.sum(),0.012),np.full(hb.sum(),-0.02)]
tor=~sleeve[c.src]&(src_y<1.5)
c.hang(tor, 0.0, -0.01, 1.36, 0.75)
# sleeves hang loose from the shoulder
for sgn in (1,-1):
    sel=sleeve[c.src]&(np.sign(c.G[:,0])==sgn)
c.relax(10)
L=c.loops(); L.sort(key=lambda l:c.G[l,1].mean())
print('loops',[(len(l),round(c.G[l,1].mean(),2),round(c.G[l,0].mean(),2)) for l in L])
hem=L[0]; cuffs=[l for l in L if abs(c.G[l,0].mean())>0.2]; rest=[l for l in L if l is not hem and not any(l is q for q in cuffs)]
c.clean_loop(hem,'mean')
for l in cuffs: c.clean_loop(l, plane=True)
for l in rest: c.clean_loop(l, its=40)
c.blend_near(np.concatenate(L))
c.start_build()
def ringdir(p):
    cc=p.mean(0); d=p-cc; return cc,d
# hem rib band: 6 cm, gathered in so the body blouses over it
h0=c.G[hem].copy(); cc,dd=ringdir(h0); cur=hem; bandrows=[]
for k,t in enumerate([0.25,0.6,1.0]):
    p=cc+dd*(1-0.10*t); p[:,1]=h0[:,1]-BAND*t; cur=c.extrude(cur,p,hem,tag=3); bandrows.append(cur)
lip=np.array(c.Vn)[cur]; cl=lip.mean(0); d2=lip-cl; d2[:,1]=0; d2/=np.linalg.norm(d2,axis=1,keepdims=True)
c.extrude(cur, lip-d2*0.008+[0,0.006,0], hem, tag=3)
# rib cuffs: 5 cm, pulled in to the wrist along the forearm
for l in cuffs:
    p0=c.G[l].copy(); cc=p0.mean(0); sgn=np.sign(cc[0])
    wrist=np.array([sgn*0.29,0.985,-0.012]); fdir=wrist-np.array([sgn*0.26,1.17,-0.07]); fdir/=np.linalg.norm(fdir)
    cur=l
    for t in (0.3,0.65,1.0):
        p=cc+(p0-cc)*(1-0.32*t)+fdir*CUFF*t; cur=c.extrude(cur,p,l,tag=3)
    q=np.array(c.Vn)[cur]; qc=q.mean(0); c.extrude(cur, qc+(q-qc)*0.85-fdir*0.006, l, tag=3)
# neckline (hood down) or face opening (hood up): a folded edge
for l in rest:
    q=c.G[l].copy(); qc=q.mean(0); d=q-qc; d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9
    r1=c.extrude(l, q+d*0.004+(c.N[l]*0.006 if False else 0), tag=4); c.extrude(r1, q-d*0.006+[0,0,-0.004], l, tag=4)
# hood down: a folded hood lying on the upper back, built as its own panel
if HOOD=='down':
    nk=rest[0]; q=c.G[nk]; ang_=np.arctan2(q[:,0],q[:,2]+0.03); o=np.argsort(ang_); q=q[o]; nkidx=nk[o]
    sel=np.abs(np.arctan2(q[:,0],q[:,2]+0.03))>np.radians(28)
    q=q[sel]; nkidx=nkidx[sel]
    a2=np.arctan2(q[:,0],q[:,2]+0.03); order=np.argsort(np.where(a2<0,a2+2*np.pi,a2)); q=q[order]; nkidx=nkidx[order]
    n=len(q); rows=10; base=len(c.Vn); grid=[]
    for r_ in range(rows):
        v=r_/(rows-1); row=[]
        for k in range(n):
            u=k/(n-1); p0=q[k]; side=np.sin(np.pi*u)
            # collar rises ~3.5 cm at the back (less toward the front), then the hood folds over and lies on the upper back
            rise=0.035*side*np.sin(np.pi*min(v*2.5,1))
            tgt=np.array([p0[0]*(1+0.12*v), p0[1]+rise-0.21*v**1.3*side, p0[2]-0.05*v*side])
            row.append(tgt)
        row=np.array(row)
        if v>0.25:   # lie on top of the hoodie, with some puff in the middle of the hood
            off=0.05+0.03*np.sin(np.pi*min((v-0.25)/0.75,1))*np.sin(np.pi*np.linspace(0,1,n))
            lay=onbody(row,0)+0*row; tree_,pts_,nrm_=field(); d_,i_=tree_.query(row)
            row=np.where((side_:=np.sin(np.pi*np.linspace(0,1,n)))[:,None]>0, pts_[i_]+nrm_[i_]*off[:,None], row)
            w=min(1,(v-0.25)/0.25); row=row*w+np.array(grid[-1])*(1-w)*0+row*(1-w) if False else row
        grid.append(row)
    # soften the hood surface
    Gd=np.array(grid)
    for _ in range(6): Gd[1:-1,1:-1]=0.5*Gd[1:-1,1:-1]+0.125*(Gd[:-2,1:-1]+Gd[2:,1:-1]+Gd[1:-1,:-2]+Gd[1:-1,2:])
    grid=list(Gd)
    for r_ in range(rows):
        g=grid[r_]
        for k in range(n):
            c.Vn.append(g[k]); c.Jn.append(c.Jn[nkidx[k]]); c.Wn.append(c.Wn[nkidx[k]]); c.tag.append(5)
    for r_ in range(rows-1):
        for k in range(n-1):
            a=base+r_*n+k; b=a+1; cc_=a+n; dd_=cc_+1; c.Fn+=[[a,b,dd_],[a,dd_,cc_]]
# drawstrings: two cords from the neck front hanging down the chest
cords=[]
for sgn in (1,-1):
    top=np.array([sgn*0.042,1.565,0.11]); raw=np.array([top+np.array([sgn*0.008*t,-0.18*t,0]) for t in np.linspace(0,1,10)])
    pp=onbody(raw, 0.05)
    for _ in range(30): pp[1:-1]=0.5*pp[1:-1]+0.25*(pp[:-2]+pp[2:])
    pp=np.maximum(pp, onbody(pp,0.048)*[0,0,1]+pp*[1,1,0]) if False else pp
    tree_,pts_f,nrm_f=field(); d_,i_=tree_.query(pp); sd=np.einsum('ij,ij->i',pp-pts_f[i_],nrm_f[i_]); lo=sd<0.046; pp[lo]+=(0.046-sd[lo])[:,None]*nrm_f[i_][lo]
    for _ in range(10): pp[1:-1]=0.5*pp[1:-1]+0.25*(pp[:-2]+pp[2:])
    pts_=list(pp)
    ring=[]; base=len(c.Vn)
    for k,p in enumerate(pts_):
        for j in range(8):
            a=j/8*2*np.pi; c.Vn.append(p+0.0032*np.array([np.cos(a),0,np.sin(a)])); 
            jj=int(np.argmin(np.linalg.norm(c.G-p,axis=1))); c.Jn.append(c.J[jj]); c.Wn.append(c.W[jj]); c.tag.append(6)
    for k in range(9):
        for j in range(8):
            a=base+k*8+j; b=base+k*8+(j+1)%8; c.Fn+=[[a,b,b+8],[a,b+8,a+8]]
c.finish()
tags=c.tag
# make sure everything sits outside the body and the pants
import trimesh as _t
tree,pts,nrm=field()
if os.path.exists('/home/claude/maka-repo/public/models/pants-made.glb'):
    lay=_t.load('/home/claude/maka-repo/public/models/pants-made.glb', force='mesh', process=False)
    ps,fi=_t.sample.sample_surface(lay,200000); pn=lay.face_normals[fi]; d_,i_=tree.query(ps); pn[np.einsum('ij,ij->i',pn,nrm[i_])<0]*=-1
    k_=ps[:,1]>0.88; pts=np.vstack([pts,ps[k_]]); nrm=np.vstack([nrm,pn[k_]]); tree=cKDTree(pts)
def push(Vn,g):
    d,i=tree.query(Vn); sd=np.einsum('ij,ij->i',Vn-pts[i],nrm[i]); h=(sd<g)&(d<0.08); Vn[h]+=(g-sd[h])[:,None]*nrm[i][h]; return Vn
c.Vn=push(c.Vn,0.006)
X,Y,Z=c.Vn.T; N_=c.Nn
# creases: fleece is thick, so fewer and softer folds: drape toward the band, elbows, bunching above the cuffs
th=np.arctan2(X,Z+0.01); isSl=ARM[cKDTree(V).query(c.Vn)[1]]&(tags!=5)&(tags!=6)
from gutil import folds, random_folds
spec =random_folds(6, ((-0.22,0.22),(1.05,1.25),(0.14,0.2)), 0.0, 0.2, (0.12,0.25), (0.016,0.028), 0.007, 61)
spec+=random_folds(6, ((-0.22,0.22),(1.05,1.3),(-0.24,-0.16)), 0.0, 0.2, (0.12,0.25), (0.016,0.028), 0.007, 62)
for sgn in (1,-1):
    lo,hi=(0.22,0.34) if sgn>0 else (-0.34,-0.22)
    spec+=random_folds(5, ((lo,hi),(1.02,1.2),(-0.1,0.05)), sgn*1.3, 0.5, (0.05,0.11), (0.01,0.016), 0.006, 70+sgn)
f=folds(c.Vn, spec)*((tags==0))
f*=(1-c.edge_mask(4))
c.Vn=c.Vn+N_*f[:,None]; c.Vn=push(c.Vn,0.005)
X,Y,Z=c.Vn.T
# kangaroo pocket: a slightly raised panel on the front
pk=(Z>0.0)&(Y>HEM_TOP-0.005)&(Y<1.17)&(np.abs(X)<0.17-0.35*(Y-HEM_TOP))&(tags==0)
c.Vn[pk]+=N_[pk]*0.004
X,Y,Z=c.Vn.T
# UVs (metres); rib bands live above v=5
th=np.arctan2(X,Z+0.01); UV=np.c_[th*0.18, Y]
for sgn in (1,-1):
    a=np.array([sgn*0.19,1.46,-0.035]); b=np.array([sgn*0.29,0.985,-0.012]); d=(b-a)/np.linalg.norm(b-a)
    sel=isSl&(np.sign(X)==sgn); rel=c.Vn[sel]-a; t=rel@d; e1=np.cross(d,[0,0,1.0]); e1/=np.linalg.norm(e1); e2=np.cross(d,e1)
    UV[sel]=np.c_[np.arctan2(rel@e2,rel@e1)*0.08+sgn*3, t]
rib=(tags==3); UV[rib,1]+=10
# seams: x hem band seam, y cuff seam, z pocket outline, w shoulder/armhole + hood seam
dx=np.where(isSl,1.0,Y-HEM_TOP)
dy=np.ones(len(Y))
for sgn in (1,-1):
    a=np.array([sgn*0.19,1.46,-0.035]); b=np.array([sgn*0.29,0.985,-0.012]); d=(b-a)/np.linalg.norm(b-a); t=(c.Vn-a)@d
    cl=[l for l in cuffs if np.sign(c.G[l,0].mean())==sgn][0]; t0=((c.G[cl]-a)@d).mean()
    sel=(isSl|rib)&(np.sign(X)==sgn)&(Y>0.93); dy[sel]=t0-t[sel]
def poly_d(px,py,P):
    d=np.full(len(px),9.0)
    for a,b in zip(P[:-1],P[1:]):
        ab=b-a; t=np.clip(((px-a[0])*ab[0]+(py-a[1])*ab[1])/(ab@ab),0,1); d=np.minimum(d,np.hypot(px-a[0]-t*ab[0],py-a[1]-t*ab[1]))
    return d
pocket=np.array([[-0.17,HEM_TOP],[-0.115,1.15],[-0.10,1.17],[0.10,1.17],[0.115,1.15],[0.17,HEM_TOP]])
dz=np.where((Z>0.0)&(tags==0), poly_d(X,Y,pocket), 1.0)
m=trimesh.Trimesh(c.Vn,c.Fn,process=False); e=m.edges_unique; diff=e[isSl[e[:,0]]!=isSl[e[:,1]]]
sp_=0.5*(c.Vn[diff[:,0]]+c.Vn[diff[:,1]]); sp_=sp_[sp_[:,1]>1.15] if len(sp_) else sp_
dw=cKDTree(sp_).query(c.Vn)[0] if len(sp_) else np.ones(len(Y))
dw=np.ones(len(Y))   # no shoulder seam line on the hoodie (it looked wobbly)
SEAM=np.c_[dx,dy,dz,dw].astype(np.float32)
n=write_skinned(f'/home/claude/maka-repo/public/models/hoodie-{HOOD}-made.glb', c.Vn, c.Fn, c.Jn, c.Wn, H, names, parents, UV=UV, name='hoodie', extra={'_SEAM':SEAM})
print('saved',n//1024,'KB',len(c.Vn))
