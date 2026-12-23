"""python3 parse.py in.obj out.npz : V,VT,F(v),T(uv),B(block per face),names. Raw file units."""
import sys,subprocess,numpy as np,tempfile,os
t=tempfile.mkdtemp()+'/x'; n=subprocess.run(['/tmp/readobj',sys.argv[1],t],capture_output=True,text=True).stdout.split('\n')[:-1]
V=np.fromfile(t+'.v').reshape(-1,3); T=np.fromfile(t+'.t').reshape(-1,2); f=np.fromfile(t+'.f',np.int32).reshape(-1,7)
np.savez(sys.argv[2],V=V,VT=T,F=f[:,:3],T=f[:,3:6],B=f[:,6],names=np.array(n)); print(V.shape,T.shape,f.shape,len(n),V.min(0),V.max(0))
for b,x in enumerate(n):
    s=f[f[:,6]==b]; P=V[np.unique(s[:,:3])]; Q=T[np.unique(s[:,3:6])] if s[:,3].min()>=0 else np.zeros((1,2)); print(b,x,len(s),P.min(0).round(3),P.max(0).round(3),'uv',Q.min(0).round(3),Q.max(0).round(3))
