"""run.py <design> prev|full|close  — prev: 12 px/cm look at the layout; full: all files; close: 100 px/cm window"""
import sys; from leg import *; from designs import ALL; import designs
n,mode=sys.argv[1:3]; T0=time.time(); out=OUT+n; os.makedirs(out,exist_ok=True)
def sheet(leg):
    s,ds=ALL[n](leg); F,wh,hc=fade_map(leg,ds,s.rips,s.seed*100); return s,ds,F
if mode=='prev':
    im=[]
    for leg in sys.argv[3] if len(sys.argv)>3 else 'RL':
        s,ds,F=sheet(leg); D=compose(F,ds,s.E,s.Rp,s.polys,0,0,W,H,14,3,s.seed); c=u8(D['color']); c[:,c.shape[1]//2]=(255,60,60); im.append(c); im.append(np.full((c.shape[0],20,3),255,np.uint8))
    cv2.imwrite(out+'/../tmp/prev-%s.jpg'%n,np.hstack(im)[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,92])
elif mode=='full':
    for leg in sys.argv[3] if len(sys.argv)>3 else 'RL':
        s,ds,F=sheet(leg); D=compose(F,ds,s.E,s.Rp,s.polys,0,0,W,H,40,SS,s.seed); save_panels(D,leg,out); print(leg,len(s.E.arr()),'embro threads',len(s.Rp.arr()),'rip threads','zmax',D['ez'].max(),round(time.time()-T0),'s'); del D
elif mode=='close': # leg f0 y0 w h ppc file
    leg=sys.argv[3]; f0,y0,w,h,ppc=map(float,sys.argv[4:9]); s,ds,F=sheet(leg); x0=s.X(f0) if leg=='R' else s.X(f0+w); D=compose(F,ds,s.E,s.Rp,s.polys,x0,y0,w,h,ppc,3 if ppc<70 else 2,s.seed); cv2.imwrite(sys.argv[9],u8(D['color'])[...,::-1])
    if len(sys.argv)>10: cv2.imwrite(sys.argv[10],u8(normal(D['Hn'],ppc))[...,::-1])
print(round(time.time()-T0),'s')
