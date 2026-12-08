# Straight-leg trousers made from the mannequin's legs and hips.
import sys; sys.path.insert(0,'/tmp/rig')
from gutil import *
from glbw import write_skinned
WAIST=1.03; HEM=0.04
keep=(~ARM)&(y<WAIST)&(y>0.07)
c=Cloth(keep); print('cut',len(c.G))
legease=0.012+0.012*sst(0.95,0.7,c.G[:,1])
c.inflate(legease)
# straight legs: below the thigh, fabric falls from the widest point above (around each leg's own axis)
for sgn in (1,-1):
    sel=(np.sign(c.G[:,0])==sgn)&(c.G[:,1]<0.86)
    c.hang(sel, sgn*0.105, -0.025, 0.80, 0.75)
c.relax(10)
L=c.loops(); L.sort(key=lambda l:c.G[l,1].mean())
ank=L[:2]; waist=L[-1]; print('loops',[(len(l),round(c.G[l,1].mean(),2)) for l in L])
for l in ank: c.clean_loop(l,'mean')
c.clean_loop(waist, WAIST-0.003)
c.blend_near(np.concatenate(L))
c.start_build()
# leg opening: fall to just above the floor, a little wider (the break) and draped over the foot
for l in ank:
    y0=c.G[l,1].mean(); cur=l; base=c.G[l].copy(); cen=base.mean(0)
    for k in range(1,6):
        t=k/5; p=base.copy(); p[:,1]=y0+(HEM-y0)*t; p[:,[0,2]]=cen[[0,2]]+(base[:,[0,2]]-cen[[0,2]])*(1+0.06*t)
        cur=c.extrude(cur,p,l,tag=1)
    lip=c.G[l].copy(); lip[:]=np.array(c.Vn)[cur]; cc=lip.mean(0); dd=lip-cc; dd[:,1]=0; dd/=np.linalg.norm(dd,axis=1,keepdims=True)
    c.extrude(cur, lip-dd*0.006+[0,0.012,0], l, tag=1)
# waistband top: roll over toward the body for thickness
w=c.G[waist].copy(); cw=w.mean(0); dd=w-cw; dd[:,1]=0; dd/=np.linalg.norm(dd,axis=1,keepdims=True)
r=c.extrude(waist, w+[0,0.004,0]-dd*0.003, tag=2); c.extrude(r, w-dd*0.008-[0,0.01,0], waist, tag=2)
c.finish()
c.push_out(0.006)
V_,N_=c.Vn,c.Nn; X,Y,Z=V_.T
sgn=np.where(X>=0,1,-1); legc=np.c_[sgn*0.105, -0.025*np.ones(len(X))]
phi=np.arctan2(X-legc[:,0], Z-legc[:,1])            # around each leg, 0 = front
# creases: stacking at the ankles, soft folds behind the knee, whiskers at the hips
f =0.005*sst(0.24,0.06,Y)*np.sin(Y/0.035*2*np.pi+1.3*np.sin(phi*2))
f+=0.004*np.exp(-((Y-0.5)/0.05)**2)*sst(0.3,1.0,np.abs(phi)/np.pi)*np.sin(Y/0.02*2*np.pi+phi)
f+=0.003*np.exp(-((Y-0.88)/0.05)**2)*sst(0.6,0.2,np.abs(phi)/np.pi)*np.sin((Y+np.abs(X)*0.8)/0.025*2*np.pi)
f*=(1-c.edge_mask(5))*(c.tag==0)
c.Vn=V_+N_*f[:,None]; c.push_out(0.005)
V_=c.Vn; X,Y,Z=V_.T
# UVs in metres: around each leg below the crotch, around the hips above
th=np.arctan2(X,Z+0.01); UV=np.c_[np.where(Y<0.86, phi*0.1+sgn*2, th*0.17), Y]
# seams: (hem, waistband, fly, side/inseam)
dHem=Y-HEM-0.0
dWb=np.full(len(Y),1.0); dWb[:]=WAIST-Y
fly=np.array([[0.035,1.0],[0.035,0.87],[0.025,0.84],[0.0,0.83]]); fz=Z>0.0
def poly_d(px,py,P):
    d=np.full(len(px),9.0)
    for a,b in zip(P[:-1],P[1:]):
        ab=b-a; t=np.clip(((px-a[0])*ab[0]+(py-a[1])*ab[1])/(ab@ab),0,1); d=np.minimum(d,np.hypot(px-a[0]-t*ab[0],py-a[1]-t*ab[1]))
    return d
dFly=np.where(fz&(Y>0.8), poly_d(X,Y,fly), 1.0)
rr=np.hypot(X-legc[:,0],Z-legc[:,1])
dOut=rr*np.abs(np.abs(phi)-np.pi/2)*(np.sign(X*np.sin(phi))>0)+1.0*(np.sign(X*np.sin(phi))<=0)
dIn =rr*np.abs(np.abs(phi)-np.pi/2)*(np.sign(X*np.sin(phi))<0)+1.0*(np.sign(X*np.sin(phi))>=0)
dSide=np.where(Y<0.84, np.minimum(dOut,dIn), np.where(np.abs(np.abs(th)-np.pi/2)*0.17<0.3, np.abs(np.abs(th)-np.pi/2)*0.17, 1.0))
SEAM=np.c_[dHem,dWb,dFly,dSide].astype(np.float32)
n=write_skinned('/home/claude/maka-repo/public/models/pants-made.glb', c.Vn, c.Fn, c.Jn, c.Wn, H, names, parents, UV=UV, name='pants', extra={'_SEAM':SEAM})
print('saved',n//1024,'KB',len(c.Vn))
