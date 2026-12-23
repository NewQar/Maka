"""Read the four source garments -> /home/claude/work/layers/src-<n>.npz (P positions welded by source index, FP, T uv, FT, G group per tri, metres)."""
import numpy as np,sys
S='/home/claude/work/src/'; UP='/mnt/user-data/uploads/MAKA 3D Assets/'; OUT='/home/claude/work/layers/'
SRC=dict(hoodie=(UP+'Hoodie2/Hi_Hoodie.obj',.001),knit=(S+'knit/淡棕色针织连帽短款卫衣 _obj.obj',.001),denim=(S+'denim/Jeans Denim Jacket.obj',.01),biker=(S+'biker/BIKE JACKET.obj',1.))
def obj(p,s):
    V=[];T=[];F=[];FT=[];G=[];names=[];g=-1
    for l in open(p,encoding='utf8',errors='replace'):
        if l[:2]=='v ': V.append([float(x) for x in l.split()[1:4]])
        elif l[:3]=='vt ': T.append([float(x) for x in l.split()[1:3]])
        elif l[:2]=='g ': 
            n=l[2:].strip()
            if n not in names: names.append(n)
            g=names.index(n)
        elif l[:2]=='f ':
            q=[x.split('/') for x in l.split()[1:]]; a=[int(x[0])-1 for x in q]; b=[int(x[1])-1 if len(x)>1 and x[1] else 0 for x in q]
            for i in range(1,len(a)-1): F.append((a[0],a[i],a[i+1])); FT.append((b[0],b[i],b[i+1])); G.append(g)
    return np.array(V)*s,np.array(F),np.array(T) if T else np.zeros((1,2)),np.array(FT),np.array(G),names
if __name__=='__main__':
    for n in sys.argv[1:] or SRC:
        P,F,T,FT,G,names=obj(*SRC[n]); print(n,P.shape,F.shape,T.shape,P.min(0).round(3),P.max(0).round(3),'uv',T.min(0).round(3),T.max(0).round(3),names); np.savez(OUT+f'src-{n}.npz',P=P,F=F,T=T,FT=FT,G=G,names=np.array(names))
