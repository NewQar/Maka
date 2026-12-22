# Shorts: the draped pants cut a little above the knee (same fabric, seams and fit)
import sys; sys.path.insert(0,'/tmp/rig'); sys.path.insert(0,'/tmp/drape')
import numpy as np, trimesh
from glbread import read
from glbw import write_skinned
for src,rig,dst in ((('pants-petite','/tmp/rig/rig-petite.npz','shorts-petite'),) if '--petite' in sys.argv else (('pants-made','/tmp/rig/rig.npz','shorts-made'),('pants-petite','/tmp/rig/rig-petite.npz','shorts-petite'))):
    R=np.load(rig,allow_pickle=True); names=list(R['names']); H=R['H']; parents=list(R['parents'])
    g=read(f'/home/claude/maka-repo/public/models/{src}.glb'); P=g['POSITION']; F=g['F']
    knee=H[names.index('shinR')][1]; cut=knee+0.07
    keep=(P[F][:,:,1].max(1)>cut); P=P.copy(); low=np.unique(F[keep]); low=low[P[low,1]<cut]; P[low,1]=cut   # straight hem
    keep=keep; F2=F[keep]
    used=np.unique(F2); remap=-np.ones(len(P),int); remap[used]=np.arange(len(used)); F2=remap[F2]
    sub=lambda a: a[used]
    jn=g['jnames']; J=g['JOINTS_0'][used].astype(int); J=np.vectorize(lambda j: names.index(jn[j]))(J)
    extra={'NORMAL':sub(g['NORMAL']).astype(np.float32)} if 'NORMAL' in g else {}
    for k,v in g.items():
        if k.startswith('_'): extra[k]=sub(v) if v.ndim>1 else sub(v)[:,None]
    ibm=np.stack([g['IBM'][jn.index(n)] for n in names])
    n=write_skinned(f'/home/claude/maka-repo/public/models/{dst}.glb', sub(P).astype(float), F2, J.astype(np.uint16), sub(g['WEIGHTS_0']).astype(np.float32), H, names, parents, UV=sub(g['TEXCOORD_0']) if 'TEXCOORD_0' in g else None, name=dst, extra=extra, ibm=ibm)
    print(dst, 'cut at', round(cut,3), len(F2),'faces', n//1024,'KB')
