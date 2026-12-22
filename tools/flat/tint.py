import os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import cv2,numpy as np,sys; from exr import read
def tint(n,hexs,bg=(.955,.95,.93)):
    a=read(f'/tmp/cut/r/{n}-a.exr'); b=read(f'/tmp/cut/r/{n}-b.exr'); al=a[...,3:]; A=a[...,:3].mean(2,keepdims=True)/.8; B=b[...,:3].mean(2,keepdims=True); out=[]; import os.path; mp=f'/tmp/cut/r/{n}-m.exr'; mk=read(mp)[...,:1]/np.maximum(al,.05) if os.path.exists(mp) else 1
    for h in hexs:
        c=np.array([int(h[i:i+2],16)/255 for i in(5,3,1)])**2.2; r=(c*np.clip(mk,0,1)+1-np.clip(mk,0,1))*A*float(os.environ.get('GA',1))+B*float(os.environ.get('GB',.7))+np.array(bg[::-1])**2.2*(1-al); out.append((np.clip(r,0,1)**(1/2.2)*255).astype(np.uint8))
    return np.hstack(out)
if __name__=='__main__':
    im=tint(sys.argv[1],sys.argv[2:]); k=min(1,2000/im.shape[1]); cv2.imwrite('/tmp/cut/r/look.png',cv2.resize(im,None,fx=k,fy=k,interpolation=3)); a=read(f'/tmp/cut/r/{sys.argv[1]}-a.exr'); m=a[...,3]>.99; print(im.shape,np.percentile(a[...,0][m]/.8,[2,25,50,75,98]).round(2))
