# A smaller, feminine mannequin made from the original one (same mesh, same bones, same names):
# 92% height, narrower shoulders and ribcage, smaller waist, a little wider at the hips, slimmer arms and neck.
import sys; sys.path.insert(0,'/tmp/rig')
from gutil import *
from glbw import write_skinned
idx={n:i for i,n in enumerate(names)}
g=lambda v,c,w: np.exp(-((v-c)/w)**2)
arm_b=[idx[n] for n in ('upperR','upperL','foreR','foreL','handR','handL')]; clv=[idx['clavR'],idx['clavL']]
Wf=np.zeros((len(V),len(names)))
for k in range(4): np.add.at(Wf,(np.arange(len(V)),J[:,k]),W[:,k])
a=Wf[:,arm_b].sum(1)+0.5*Wf[:,clv].sum(1)
# slimmer arms: pull toward each vertex's own bone line
kids={n:[c for c,p in zip(names,parents) if p==n] for n in names}
dom=np.array(names)[J[np.arange(len(J)),np.argmax(W,1)]]; CEN=V.copy()
for n in names:
    sel=dom==n; A_=H[idx[n]]
    if not sel.any(): continue
    if kids[n]: B_=np.mean([H[idx[c]] for c in kids[n]],0)
    else: pa=parents[names.index(n)]; d=A_-H[idx[pa]]; B_=A_+d/np.linalg.norm(d)*0.15
    ab=B_-A_; t=np.clip(((V[sel]-A_)@ab)/(ab@ab),0,1); CEN[sel]=A_+t[:,None]*ab
def morph(P, armness, cen=None, joint=False):
    P=P.copy(); yy=P[:,1]; sg=np.sign(P[:,0])
    tor=1-armness
    fx=1-0.07*g(yy,1.32,0.10)-0.12*g(yy,1.10,0.08)+0.05*g(yy,0.92,0.08)
    fz=1-0.08*g(yy,1.10,0.08)-0.03*g(yy,1.32,0.10)
    P[:,0]=P[:,0]*(1+(fx-1)*tor); P[:,2]=P[:,2]*(1+(fz-1)*tor)
    if not joint:
        P[:,2]+=0.014*g(P[:,0],0.085,0.045)*g(yy,1.31,0.05)*(P[:,2]>0.02)*tor   # gentle bust
        P[:,2]+=0.014*g(P[:,0],-0.085,0.045)*g(yy,1.31,0.05)*(P[:,2]>0.02)*tor
        nk=g(yy,1.58,0.05)*tor; P[:,0]*=1-0.12*nk; P[:,2]=-0.02+(P[:,2]+0.02)*(1-0.10*nk)   # slimmer neck
    if cen is not None:   # slimmer arms
        P=np.where(armness[:,None]>0, cen+(P-cen)*(1-0.12*armness[:,None])+0*P, P)
    P[:,0]-=0.014*sg*np.clip(armness,0,1)*(np.abs(P[:,0])>0.05)   # narrower shoulders
    return P*0.92
V2=morph(V,a,CEN)
# a plain, smooth front between the legs, like a shop mannequin
yy=V2[:,1]; wg=np.exp(-((V2[:,0]/0.07)**2))*np.exp(-(((yy-0.83)/0.06)**2))*(V2[:,2]>-0.02)
Bm=trimesh.Trimesh(V2,F,process=False); Ag=Bm.edges_sparse.astype(float); dg=np.maximum(np.asarray(Ag.sum(1)).ravel(),1)
for _ in range(80): V2=V2+(((Ag@V2)/dg[:,None])-V2)*np.clip(wg*1.5,0,1)[:,None]*0.8
aj=np.array([1.0 if names[i] in ('upperR','upperL','foreR','foreL','handR','handL') else 0.5 if names[i] in ('clavR','clavL') else 0.0 for i in range(len(names))])
H2=morph(H,aj,None,joint=True)
np.savez('/tmp/rig/rig-petite.npz', V=V2.astype(np.float32), F=F, J=J, W=W, H=H2, names=np.array(names), parents=np.array(parents,dtype=object) if any(p is None for p in parents) else np.array(parents))
NB=trimesh.Trimesh(V2,F,process=False).vertex_normals
n=write_skinned('/home/claude/maka-repo/public/models/mannequin-petite.glb', V2, F, J, W, H2, names, parents, name='mannequin', extra={'NORMAL':NB.astype(np.float32)})
print('height', V2[:,1].max().round(3), 'shoulders', H2[idx['upperR']].round(3), 'saved', n//1024,'KB')
