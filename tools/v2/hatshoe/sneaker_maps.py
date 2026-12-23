"""Shoe maps -> tintable: sneaker-detail.webp (grey multiply) + sneaker-nrm.webp. Every logo and wordmark removed."""
from shoeplace import *; import cv2
from PIL import Image
R='/home/claude/work/hatshoe/raw/'; O='/home/claude/maka/public/models/v2/'
rd=lambda f:cv2.imread(R+f); mid=rd('1-diffuseMidnight.jpg.jpeg').astype(np.float32); st=rd('4-diffuseStreet.jpg.jpeg').astype(np.float32); nr=rd('2-normal.jpg.jpeg').astype(np.float32); ao=rd('0-occlusionRougnessMetalness.jpg.jpeg')[...,2].astype(np.float32)/255
S=2048; cs=comps()
def mask(fs,uv,d=0):
    m=np.zeros((S,S),np.uint8)
    for f in fs: cv2.fillConvexPoly(m,np.round(uv[f]*S).astype(np.int32),255)
    return cv2.dilate(m,np.ones((3,3)),iterations=d)>0 if d else m>0
def split_upper(c):
    sat=mid[...,0]-mid[...,2]; q=np.clip((c['UV'][c['F']].mean(1)*S).astype(int),0,S-1); return sat[q[:,1],q[:,0]]>25     # blue = outside
if __name__=='__main__':
    up=[c for c in cs if c['role']=='upper'][0]; out=split_upper(up); print('outer faces',out.sum(),'lining',(~out).sum())
    # --- wordmark on the midsole wall and mark on the heel patch: copy clean foam / clean patch over them
    y0,y1,x0,x1=735,1030,1722,1812; src=nr[735-300:1030-300,x0-6:x1-6]; w=np.zeros((y1-y0,x1-x0),np.float32); w[10:-10,10:-10]=1; w=cv2.GaussianBlur(w,(0,0),5)[...,None]; nr[y0:y1,x0:x1]=nr[y0:y1,x0:x1]*(1-w)+src*w
    lg=(st[...,2]-st[...,0]>60).astype(np.uint8); hp=[c for c in cs if c['role']=='heelpatch'][0]; hm=mask(hp['F'],hp['UV']); box=np.zeros((S,S),np.uint8); box[605:730,545:645]=1
    box=box&hm; nr[box>0]=(255,128,128); g=cv2.GaussianBlur(box.astype(np.float32),(0,0),3)[...,None]; nr=np.where(hm[...,None],nr*(1-g*0),nr)
    lum=lambda a:a.mean(2); det=np.ones((S,S),np.float32); base=lum(st)
    aoc=cv2.erode(cv2.dilate(ao,np.ones((19,19))),np.ones((19,19)))          # drops thin ghost lines of the removed side stripes
    def put(m,src,keep,hi=94,lo=.45,a=ao):
        v=src/np.percentile(src[keep],hi); det[m]=np.clip(v,lo,1.0)[m]*(.35+.65*a)[m]
    F=up['F']; lm=lum(mid)
    put(mask(F[~out],up['UV'],7),base,mask(F[~out],up['UV'])); put(mask(F[out],up['UV'],7),lm,mask(F[out],up['UV']),a=aoc)
    for r,s in (('tongue',None),('sole',base),('tape',base),('heelloop',base),('lace',base),('eyelet',base)):
        for c in cs:
            if c['role']!=r: continue
            if r=='tongue': o=split_upper(c); [put(mask(c['F'][k],c['UV'],7),q,mask(c['F'][k],c['UV'])) for k,q in((~o,base),(o,lm)) if k.any()]
            else: put(mask(c['F'],c['UV'],5),s,mask(c['F'],c['UV']))
    hb=st.mean(2).copy(); hb[box>0]=np.median(hb[hm&(box==0)]); m=mask(hp['F'],hp['UV'],6); det[m]=(np.clip(hb/np.percentile(hb[hm],60),.4,1)*.62)[m]
    det=cv2.GaussianBlur(det,(0,0),.5)
    Image.fromarray((np.clip(det,0,1)*255).astype(np.uint8)).save(O+'sneaker-detail.webp',quality=84,method=6)
    nn=nr[...,::-1]/127.5-1; nn/=np.maximum(np.linalg.norm(nn,axis=2,keepdims=True),1e-6); Image.fromarray(((nn+1)*127.5).clip(0,255).astype(np.uint8)).save(O+'sneaker-nrm.webp',quality=86,method=6)
    import os; print([os.path.getsize(O+f)//1024 for f in('sneaker-detail.webp','sneaker-nrm.webp')])
    cv2.imwrite('/home/claude/work/hatshoe/t/det.jpg',np.hstack([cv2.resize((det*255),(900,900),interpolation=cv2.INTER_AREA),cv2.resize(nr[560:1060,1500:1900].mean(2),(720,900)),cv2.resize(nr[540:800,440:720].mean(2),(900,900))]))
