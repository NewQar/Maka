# studio renders -> one small picture per piece: light | shine over colour mask | outline, plus flat.json with sizes
import sys,json,numpy as np,cv2,os; sys.path.insert(0,'/tmp/cut/s'); from exr import read; from scipy import ndimage as ni; from PIL import Image
OUT='/home/claude/maka/public/flat/'; os.makedirs(OUT,exist_ok=True); G='/tmp/cut/g/k-'
TOP=1.60       # every top hangs from the same collar height; pants keep their own
DY={'tee':-.108,'tee-classic':-.035,'hoodie':-.06,'knit':.02,'jacket':.908,'biker':-.065}
rng=np.random.default_rng(3); J={}
def wash(A,m,kind):
    H,W=A.shape; Y,X=np.mgrid[0:H,0:W].astype(np.float32); x=X/m['pxm']+m['x0']; y=m['y1']-Y/m['pxm']
    n=rng.random((H,W)).astype(np.float32); d=np.zeros_like(n)
    for k in range(7): d+=np.roll(n,(k,-k),(0,1))
    d=(d-d.mean())/d.std(); s=cv2.GaussianBlur(rng.random((H,W)).astype(np.float32),(0,0),1.1,sigmaY=26); s=(s-s.mean())/s.std(); b=cv2.GaussianBlur(rng.random((H,W)).astype(np.float32),(0,0),22); b=(b-b.mean())/b.std()
    f=np.zeros_like(A); g=lambda cx,cy,sx,sy:np.exp(-((np.abs(x)-cx)/sx)**2-((y-cy)/sy)**2)
    if kind=='jean': f=.62*g(.098,.70,.052,.20)+.25*g(.10,.47,.05,.07)
    else: f=.30*g(.10,.42,.07,.16)+.25*g(.27,.38,.05,.14)
    hp=A-cv2.GaussianBlur(A,(0,0),5); return A*(1.02+f+.05*d+.045*s+.04*b)+hp*.9
for n,src in [(k,k) for k in json.load(open('/tmp/cut/s/conf.json'))]+[('jeans','straight'),('denim','jacket')]:
    if not os.path.exists(f'/tmp/cut/r/{src}-b.exr'): print('missing',src); continue
    m=json.load(open(f'/tmp/cut/r/{src}.json')); a=read(f'/tmp/cut/r/{src}-a.exr'); b=read(f'/tmp/cut/r/{src}-b.exr'); al=np.clip(a[...,3],0,1); q=np.maximum(al,.04); A=a[...,:3].mean(2)/q/.8; B=b[...,:3].mean(2)/q; M=read(f'/tmp/cut/r/{src}-m.exr')[...,0]/q if m['m'] else np.ones_like(A)
    if n in('jeans','denim'): A=wash(A,m,'jean' if n=='jeans' else 'j')
    if n=='sneaker': A=A*(1+M*1.25)
    hole,k=ni.label(al<.6); sz=ni.sum(np.ones_like(al),hole,range(1,k+1)); edge=set(np.unique(np.r_[hole[0],hole[-1],hole[:,0],hole[:,-1]]))
    for i,s in enumerate(sz,1):
        if i not in edge and s<(3000 if src in('jacket','cord') else 60): z=ni.binary_dilation(hole==i,iterations=2); al[z]=1; A[z]=.06; B[z]=.004; print(n,'filled',int(s))
    # carry colour a little past the outline so the soft edge never shows a dark or light rim
    idx=ni.distance_transform_edt(al<.9,return_distances=False,return_indices=True); A,B,M=[c[tuple(idx)] for c in(A,B,M)]
    ys,xs=np.where(al>.02); y0,y1,x0,x1=max(ys.min()-2,0),ys.max()+3,max(xs.min()-2,0),xs.max()+3; sl=np.s_[y0:y1,x0:x1]; A,B,M,al=A[sl],B[sl],M[sl],al[sl]; h,w=al.shape
    e8=lambda v,g=2.2:(np.clip(v,0,1)**(1/g)*255+.5).astype(np.uint8); im=np.vstack([np.hstack([e8(A/1.5),e8(B)]),np.hstack([e8(M,1),e8(al,1)])]); Image.fromarray(im).save(OUT+n+'.webp',quality=88,method=6)
    dy=DY.get(src if src!='cord' else 'jacket',0); top=m['y1']-y0/m['pxm']+dy; J[n]=dict(w=w,h=h,pxm=m['pxm'],x=round(m['x0']+x0/m['pxm'],4),y=round(top,4)); print(n,w,h,os.path.getsize(OUT+n+'.webp')//1024,'KB  A',np.percentile(A[al>.9],[5,50,95]).round(2),'top',round(top,3),'bottom',round(top-h/m['pxm'],3))
if 'tee' in J:   # front hem line of the boxy tee, for prints that follow it
    d=np.load(G+'tee.npz'); V=d['V']; F=d['V'][np.unique(d['F'][d['M']==0])]; F=F[F[:,2]>.02]; xs=np.arange(-.18,.181,.03); J['tee']['hem']=[[round(float(x),3),round(float(F[np.abs(F[:,0]-x)<.008][:,1].min()+DY['tee']),4)] for x in xs if (np.abs(F[:,0]-x)<.008).any()]; print(J['tee']['hem'])
json.dump(J,open(OUT+'flat.json','w'),separators=(',',':'))
