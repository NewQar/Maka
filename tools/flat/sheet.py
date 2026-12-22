import sys; sys.path.insert(0,'/tmp/cut/s')
from tint import tint; import cv2,numpy as np
def sheet(rows,out,H=430):
    R=[]
    for row in rows:
        L=[]
        for n,h in row:
            i=tint(n,[h]); k=min(H/i.shape[0],480/i.shape[1]); i=cv2.resize(i,None,fx=k,fy=k,interpolation=3); L.append(cv2.copyMakeBorder(i,0,H-i.shape[0],8,8,cv2.BORDER_CONSTANT,value=(237,242,243)))
        R.append(np.hstack(L))
    W=max(r.shape[1] for r in R); cv2.imwrite(out,np.vstack([cv2.copyMakeBorder(r,8,8,0,W-r.shape[1],cv2.BORDER_CONSTANT,value=(237,242,243)) for r in R]))
if __name__=='__main__': sheet([[('tee','#1d3a30'),('tee-classic','#e4dfd2'),('hoodie','#8a8d91'),('knit','#e4dfd2')],[('jacket','#1c2733'),('cord','#5d4f6b'),('biker','#7a2a2e'),('sneaker','#f2f1ec')],[('straight','#3d5a80'),('relaxed','#5a4030'),('cargo','#c9b994'),('wide','#8a8d91'),('shorts','#8a6a4a')],[('cap','#2c5a4a'),('fitted','#1f2a44'),('bucket','#e4dfd2'),('sneaker','#1b1b1d')]],'/tmp/cut/r/look.png')
