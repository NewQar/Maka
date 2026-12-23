"""board.py <design>: presentation board (four panels), tiling plain swatch"""
import sys; from leg import *; from designs import ALL
n=sys.argv[1]; o=OUT+n; R=lambda p:cv2.imread(f'{o}/{p}/panel-color.png')
S=.36; ims=[]; 
for p in('back-R','front-R','front-L','back-L'): a=cv2.resize(R(p),None,fx=S,fy=S,interpolation=cv2.INTER_AREA); ims.append(a[int(2*40*S):int(106*40*S)])
h,w=ims[0].shape[:2]; g,m=46,90; B=np.full((h+2*m+30,4*w+3*g+2*m,3),(228,234,238),np.uint8); x=m
for a in ims:
    sh=np.zeros(B.shape[:2],np.float32); sh[m+8:m+h+12,x+4:x+w+10]=1; sh=blur(sh,10)*.35; B=(B*(1-sh[...,None])).astype(np.uint8); B[m:m+h,x:x+w]=a; x+=w+g
x=m
for t in('BACK, wearer\'s right','FRONT, wearer\'s right','FRONT, wearer\'s left','BACK, wearer\'s left'): cv2.putText(B,t,(x,m+h+52),cv2.FONT_HERSHEY_SIMPLEX,.85,(70,62,58),1,cv2.LINE_AA); x+=w+g
cv2.imwrite(f'{OUT}board-{n}.jpg',B,[cv2.IMWRITE_JPEG_QUALITY,91])
# swatch: periodic yarn grid, 20 cm
_,ds=ALL[n]('R'); y=dict(ds['yarn']); y['warp']=20/444.; y['weft']=20/356.; ds=dict(ds,yarn=y); q=np.random.default_rng(3).random((200,200)).astype(np.float32); G=np.fft.fft2(q); fx=np.fft.fftfreq(200)[:,None]**2+np.fft.fftfreq(200)[None]**2; nn=lambda s:(lambda a:(a-a.mean())/a.std())(np.fft.ifft2(G*np.exp(-fx*s)).real)
F=np.clip(ds['wash']['base']+.06+.008*nn(700)+.016*nn(60),0,.95).astype(np.float32); c,z=cloth(F,ds,0,0,20,20,40,3,per=20); cv2.imwrite(o+'/swatch-color.png',u8(c)[...,::-1]); N=normal(np.tile(z,(2,2)),40)[400:1200,400:1200]; cv2.imwrite(o+'/swatch-normal.png',u8(np.roll(N,(400,400),(0,1)))[...,::-1])
