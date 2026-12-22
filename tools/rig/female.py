# The woman mannequin: the original faceless mannequin (same mesh, bones and names) fitted onto real female proportions.
# Body shape: MakeHuman base mesh and macro targets (CC0). Only the shape is used; head, hands and feet stay the mannequin's own.
#   git clone https://github.com/makehumancommunity/makehuman /tmp/mh/mh   then   python3 female.py
import sys, json, os; sys.path.insert(0,'/tmp/rig')
os.environ['RIG']='/tmp/rig/rig.npz'
from gutil import *
from scipy.spatial.transform import Rotation as Rot
D='/tmp/mh/mh/makehuman/data/'; HEIGHT=1.75
idx={n:i for i,n in enumerate(names)}
# ---- the female shape
mv=[];mf=[];grp=''
for l in open(D+'3dobjs/base.obj'):
    if l.startswith('v '): mv.append([float(a) for a in l.split()[1:4]])
    elif l.startswith('g '): grp=l.split()[1]
    elif l.startswith('f ') and grp=='body': q=[int(a.split('/')[0])-1 for a in l.split()[1:]]; mf+= [[q[0],q[1],q[2]],[q[0],q[2],q[3]]] if len(q)==4 else [q]
M=np.array(mv); mf=np.array(mf)
def add(p,w):
    for l in open(D+'targets/'+p+'.target'):
        s=l.split()
        if len(s)==4 and s[0][0]!='#': M[int(s[0])]+=w*np.array([float(a) for a in s[1:]])
T='macrodetails/universal-female-young-'; 
for p,w in (('averagemuscle-averageweight',.5),('minmuscle-averageweight',.2),('averagemuscle-minweight',.3)):
    add(T+p,w); add('macrodetails/proportions/female-young-'+p+'-idealproportions',w*.8)
add('macrodetails/asian-female-young',1.0)
sk=json.load(open(D+'rigs/default.mhskel')); jt={k:M[v].mean(0) for k,v in sk['joints'].items()}; bn=sk['bones']
WT=json.load(open(D+'rigs/default_weights.mhw'))['weights']
nb=len(mf) and mf.max()+1; lo=M[mf.ravel(),1].min(); s=HEIGHT/(M[mf.ravel(),1].max()-lo)
tr=lambda P:(P-[0,lo,0])*s
M=tr(M); jt={k:tr(v) for k,v in jt.items()}
head=lambda b:jt[bn[b]['head']]
sgn=lambda S:1 if head('upperarm01.'+S)[0]>0 else -1
SIDE={'R' if sgn(S)>0 else 'L':S for S in 'LR'}     # our R is +x
def desc(b): out={b}; [out.update(desc(c)) for c in bn if bn[c]['parent']==b]; return out
def wsum(bs):
    w=np.zeros(len(M))
    for b in bs:
        for v,x in WT.get(b,[]): w[v]+=x
    return np.clip(w,0,1)
J2={}; lab=np.zeros(len(M),int)
def turn(a,b): return Rot.align_vectors([b/np.linalg.norm(b)],[a/np.linalg.norm(a)])[0]
for k,S in SIDE.items():
    for chain,ours in ((('upperarm01','lowerarm01','wrist'),('upper','fore','hand')),(('upperleg01','lowerleg01','foot'),('thigh','shin','foot'))):
        p=[head(c+'.'+S).copy() for c in chain]; w=[wsum(desc(c+'.'+S)) for c in chain]
        for i in (0,1):
            want=H[idx[ours[i+1]+k]]-H[idx[ours[i]+k]]; R_=turn(p[i+1]-p[i],want)
            M=M+w[i][:,None]*(R_.apply(M-p[i])+p[i]-M)
            for j in range(i+1,3): p[j]=R_.apply(p[j]-p[i])+p[i]
        lab[w[0]>.5]=1 if ours[0]=='upper' else 2
        for o,q in zip(ours,p): J2[o+k]=q
    J2['clav'+k]=head('clavicle.'+S)
lo2=M[mf.ravel(),1].min(); M[:,1]-=lo2; J2={k:v-[0,lo2,0] for k,v in J2.items()}
nk=head('neck01')-[0,lo2,0]; hd=head('head')-[0,lo2,0]; J2['neck']=nk; J2['head']=hd
hipy=(J2['thighR'][1]+J2['thighL'][1])/2+.045*HEIGHT/1.9
for n in ('hips','spine','chest'):
    f=(H[idx[n]][1]-H[idx['hips']][1])/(H[idx['neck']][1]-H[idx['hips']][1]); yy=hipy+f*(nk[1]-hipy)
    q=M[mf.ravel()]; q=q[(np.abs(q[:,1]-yy)<.015)&(np.abs(q[:,0])<.1)]; J2[n]=np.array([0,yy,(q[:,2].min()+q[:,2].max())/2])
# the mannequin's own head, sized for her and set on top of the female neck
hq=M[mf.ravel()]; hq=hq[hq[:,1]>hq[:,1].max()-.2]; hv=V[V[:,1]>V[:,1].max()-.23]; HS=.885; htop=np.array([0,HEIGHT,(np.percentile(hq[:,2],2)+np.percentile(hq[:,2],98))/2-.004]); vtop=np.array([0,V[:,1].max(),(hv[:,2].min()+hv[:,2].max())/2])
toH=lambda P:(P-vtop)*HS+htop
J2['head']=toH(H[idx['head']]); H2=np.array([J2[n] for n in names]); 
for a in ('clav','upper','fore','hand','thigh','shin','foot'):      # keep it symmetric
    r,l=idx[a+'R'],idx[a+'L']; m=(H2[r]+H2[l]*[-1,1,1])/2; H2[r]=m; H2[l]=m*[-1,1,1]
# ---- first guess: carry each part of the mannequin along its bone
kids={'hips':'spine','spine':'chest','chest':'neck','neck':'head'}
for k in 'RL': kids.update({'clav'+k:'upper'+k,'upper'+k:'fore'+k,'fore'+k:'hand'+k,'thigh'+k:'shin'+k,'shin'+k:'foot'+k})
Q=np.zeros((len(names),len(V),3))
for n,i in idx.items():
    if n in kids:
        c=idx[kids[n]]; a=H[c]-H[i]; b=H2[c]-H2[i]; la,lb=np.linalg.norm(a),np.linalg.norm(b); u=a/la; R_=turn(a,b); d=V-H[i]; ax=d@u
        rad=.84 if n[:-1] in('upper','fore') else .9; Q[i]=H2[i]+R_.apply(ax[:,None]*u*(lb/la)+(d-ax[:,None]*u)*rad)
    else: Q[i]=toH(V) if n=='head' else H2[i]+(V-H[i])*(.80 if 'hand' in n else .86)+([0,.086-H2[i][1],0] if 'foot' in n else [0,0,0])
Wf=np.zeros((len(V),len(names)))
for k in range(4): np.add.at(Wf,(np.arange(len(V)),J[:,k]),W[:,k])
X=np.einsum('nk,knj->nj',Wf,Q)
# ---- then settle it onto the female surface, coarse to fine
tm=trimesh.Trimesh(M,mf,process=False); L=np.c_[lab==0,lab==1,lab==2].astype(float)
keep=np.unique(mf); rm=-np.ones(len(M),int); rm[keep]=np.arange(len(keep)); tv,tf,tl=M[keep],rm[mf],L[keep]
for _ in range(2):
    tv2,tf2=trimesh.remesh.subdivide(np.c_[tv,tl],tf); tv,tl,tf=tv2[:,:3],tv2[:,3:],tf2
tm=trimesh.Trimesh(tv,tf,process=False); A=tm.edges_sparse.astype(float); A=((A+A.T)>0).astype(float); dg=np.asarray(A.sum(1)).ravel()[:,None]
for _ in range(25): tv=.5*tv+.5*(A@tv)/dg       # rounds off small anatomical detail
tn=trimesh.Trimesh(tv,tf,process=False).vertex_normals; tlab=tl.argmax(1)
arm=sum(Wf[:,idx[n]] for n in names if n[:-1] in('upper','fore','hand')); leg=sum(Wf[:,idx[n]] for n in names if n[:-1] in('thigh','shin','foot'))
B=trimesh.Trimesh(X,F,process=False).edges_sparse.astype(float); B=((B+B.T)>0).astype(float); bg=np.asarray(B.sum(1)).ravel()[:,None]; av=lambda Y:(B@Y)/bg
fix=np.clip(sum(Wf[:,idx[n]] for n in names if n in('head','handR','handL','footR','footL'))*1.6,0,1)
fix=np.where((V[:,1]<.085),1,fix)
for _ in range(14): fix=np.maximum(fix*(fix>=1),.5*fix+.5*av(fix[:,None])[:,0])
trees=[]
for want in (0,1,2):
    ok=(tl[:,want]>.02) if want else np.ones(len(tv),bool); ii=np.where(ok)[0]; trees.append((cKDTree(tv[ii]),ii))
vl=np.where(arm>.6,1,np.where(leg>.6,2,0))
for it,sm in enumerate([150]*6+[70]*8+[30]*10+[12]*12+[5]*10):
    n=trimesh.Trimesh(X,F,process=False).vertex_normals; d=np.zeros_like(X); ok=np.zeros(len(X))
    for w in (0,1,2):
        s_=np.where(vl==w)[0]; tr_,ii=trees[w]; dd,i=tr_.query(X[s_],k=12); c=ii[i]; al=np.einsum('nkj,nj->nk',tn[c],n[s_]); cost=dd+(al<.4)*1.0; b=cost.argmin(1); r=np.arange(len(s_)); j=c[r,b]
        good=cost[r,b]<.09; v=tv[j]-X[s_]
        if it>15: v=tn[j]*np.einsum('ij,ij->i',v,tn[j])[:,None]
        d[s_]=v*good[:,None]; ok[s_]=good
    ok*=(1-fix); d*=(1-fix)[:,None]; num=d; den=ok[:,None]
    for _ in range(sm): num=.5*num+.5*av(num); den=.5*den+.5*av(den)
    X=X+(num/np.maximum(den,.05))*np.clip(1-fix,0,1)[:,None]*.8
    Y=X
    for _ in range(3): Y=.5*Y+.5*av(Y)
    X=X+(Y-X)*(1-fix)[:,None]*.5
gv=lambda v,c,w:np.exp(-((v-c)/w)**2)
wn=np.clip(sum(Wf[:,idx[n]] for n in('neck','head')),0,1)*(X[:,1]<hd[1]+.05); wg=gv(X[:,0],0,.06)*gv(X[:,1],J2['thighR'][1]-.055,.05)*(X[:,2]>-.03)
for _ in range(40): X=X+(av(X)-X)*np.clip(wn*.4+wg,0,1)[:,None]*.7
for _ in range(12):
    m_=trimesh.Trimesh(X,F,process=False); N_=m_.vertex_normals; S_=N_.copy()
    for _ in range(8): S_=.5*S_+.5*av(S_)
    bad=(np.einsum('ij,ij->i',m_.face_normals,S_[F].mean(1))<.75)&(fix[F].max(1)<.3); w_=np.zeros(len(X)); w_[F[bad].ravel()]=1
    for _ in range(3): w_=np.maximum(w_,av(w_[:,None])[:,0])
    for _ in range(10): X=X+(av(X)-X)*w_[:,None]*.7
print('dents left',int(bad.sum())); wr=sum(gv(np.linalg.norm(X-H2[idx['hand'+k]],axis=1),0,.035)+gv(np.linalg.norm(X-H2[idx['foot'+k]]-[0,.03,0],axis=1),0,.045)*(X[:,1]>.05) for k in 'RL')
for _ in range(25): X=X+(av(X)-X)*np.clip(wr,0,1)[:,None]*.6
X[:,1]-=X[:,1].min()
X[:,1]=np.maximum(X[:,1]-.017,0); H2[:,1]-=.017; tv[:,1]-=.017
# stand her where the man stands (feet at the same depth)
dz=(V[V[:,1]<.05][:,2].min()+V[V[:,1]<.05][:,2].max()-X[X[:,1]<.05][:,2].min()-X[X[:,1]<.05][:,2].max())/2; X[:,2]+=dz; H2[:,2]+=dz; tv[:,2]+=dz
np.savez('/tmp/rig/rig-petite.npz',V=X.astype(np.float32),F=F,J=J,W=W,H=H2,names=np.array(names),parents=np.array(parents,dtype=object) if any(p is None for p in parents) else np.array(parents))
np.savez('/tmp/rig/ref.npz',V=tv,F=tf)
print('height',X[:,1].max(),{n:H2[i].round(3).tolist() for n,i in idx.items() if n[-1]!='L'})
