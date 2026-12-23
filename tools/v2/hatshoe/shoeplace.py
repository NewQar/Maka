"""Where the sneaker sits on each figure. place(fig) -> per component arrays for the figure's +x foot, mirror() for the other one."""
import numpy as np, trimesh, sys
sys.path.insert(0,'/home/claude/work/shared'); import makaglb
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
RAW='/home/claude/work/hatshoe/shoe-raw.npz'
#            scale  width   origin along the foot  lift    foot axis (deg out)  foot centre x,z      collar widening (m, each side)
CFG=dict(tall  =dict(s=.1560,w=1.07,o=-.053,lift=.033,out=8.16,c=(.1697,.0752),wide=.0065),
         petite=dict(s=.1366,w=1.05,o=-.032,lift=.029,out=7.90,c=(.1747,.0645),wide=.0055))
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def comps():
    d=np.load(RAW); V,F,UV,N=d['V'],d['F'],d['UV'],d['N']
    u,inv=np.unique(V.round(5),axis=0,return_inverse=True); inv=inv.ravel(); G=inv[F]
    n,l=connected_components(coo_matrix((np.ones(3*len(G)),(G.ravel(),np.roll(G,1,1).ravel())),shape=(len(u),)*2),directed=False)
    out=[]; fl=l[G[:,0]]
    for i in range(n):
        f=F[fl==i]; k,ix=np.unique(f.ravel(),return_inverse=True); out.append(dict(V=V[k],N=N[k],UV=UV[k],F=ix.reshape(-1,3),k=k))
    def role(c):
        b=np.r_[c['V'].min(0),c['V'].max(0)]; nf=len(c['F'])
        if nf==2264: return 'sole'
        if nf==4900: return 'upper'
        if nf==1680: return 'tongue'
        if nf==2760: return 'tape'
        if nf==920: return 'heelloop'
        if nf==320: return 'heelpatch'
        if nf==640: return 'patch'
        if nf==480 and b[3]-b[0]<.1: return 'eyelet'
        return 'lace'
    for c in out: c['role']=role(c)
    return out
def lite():
    d=np.load(RAW.replace('raw','lite')); out=[]
    for r in np.unique(d['role']):
        f=d['F'][d['role']==r]; k,ix=np.unique(f.ravel(),return_inverse=True); out.append(dict(V=d['V'][k],N=d['N'][k],UV=d['UV'][k],F=ix.reshape(-1,3),role=str(r)))
        if r=='tape': out[-1]=clip_y(out[-1],.384)      # the pull loop would poke through trouser hems: the tape is cut and sewn down at the tongue's edge
    return out
def clip_y(c,h):
    A=np.c_[c['V'],c['N'],c['UV']]; T=[]
    for f in c['F']:
        p=A[f]; i=p[:,1]<=h; k=i.sum()
        if k==3: T.append(p); continue
        if k==0: continue
        q=[]
        for a in range(3):
            b=(a+1)%3
            if i[a]: q.append(p[a])
            if i[a]!=i[b]: q.append(p[a]+(p[b]-p[a])*(h-p[a,1])/(p[b,1]-p[a,1]))
        for j in range(1,len(q)-1): T.append(np.array([q[0],q[j],q[j+1]]))
    X=np.vstack(T); u,ix=np.unique(X.round(7),axis=0,return_inverse=True); return dict(V=u[:,:3],N=u[:,3:6],UV=u[:,6:],F=ix.ravel().reshape(-1,3),role=c['role'])
def bend(V,cfg,role=None):   # raw -> shoe metres, toe +z, medial side toward -x (this is the figure's +x foot)
    V=V.copy()
    x,y,z=V.T; X=z*cfg['w']*cfg['s']*FLIP; Z=x*cfg['s']; Y=(y+.512)*cfg['s']-cfg['lift']
    k=ss(-.30,.0,y)*(ss(-.95,-.62,x)*(1-ss(-.15,.12,x))); X=X+np.tanh((z+.035)*FLIP/.10)*cfg['wide']*k
    return np.c_[X,Y,Z]
FLIP=1.
def to_fig(P,cfg):
    t=np.radians(cfg['out']); X,Y,Z=P.T; Z=Z+cfg['o']; return np.c_[cfg['c'][0]+Z*np.sin(t)+X*np.cos(t),Y,cfg['c'][1]+Z*np.cos(t)-X*np.sin(t)]
if __name__=='__main__':
    cs=comps(); print([(c['role'],len(c['F']),len(c['V'])) for c in cs])
    s=[c for c in cs if c['role']=='sole'][0]['V']
    for a in np.linspace(-.9,.9,10): k=abs(s[:,0]-a)<.08; print(round(a,2),s[k,2].min().round(3),s[k,2].max().round(3),'mid',((s[k,2].min()+s[k,2].max())/2).round(3))
