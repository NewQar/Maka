import sys; from embro import *; import cv2
def render(E,X0,Y0,W,H,ppc,ss=1,bg=(.62,.66,.68)):
    w,h=int(W*ppc*ss),int(H*ppc*ss); rgb=np.zeros((h,w,3),np.float32); rgb[:]=bg; z=np.zeros((h,w),np.float32); o=np.full((h,w),-1,np.float32); T=E.arr(); lib.threads(P(T),len(T),X0,Y0,w,h,ppc*ss,P(rgb),P(z),P(o))
    if ss>1: rgb=cv2.resize(rgb,(w//ss,h//ss),interpolation=cv2.INTER_AREA)
    return rgb,z,o
if __name__=='__main__':
    E=Emb(); branch(E,[(-1,17),(5,14.5),(9,11),(15,10),(24,8.5)],.9,.35)
    branch(E,[(9,11),(10,7),(12,4)],.4,.15)
    for i,(v,c) in enumerate(zip('ABCDEF',('mid','pale','hot','mid','pale','mid'))): bloom(E,4.5+8*(i%3),4.5+8.2*(i//3),7,v,[0,20,-30,15,60,-10][i],c,seed=i)
    sidebloom(E,28,5,5.5,-20,'mid',3); sidebloom(E,28.5,13,5,30,'pale',4); bud(E,26,17,2.4,-60,'hot',1); bud(E,23,17,1.9,-110,'mid',2)
    rgb,z,o=render(E,0,0,33,18,40,3); print(len(E.arr()),z.max()); cv2.imwrite('/home/claude/work/art/tmp/t1.png',(rgb[...,::-1]*255).astype(np.uint8))
    rgb,z,o=render(E,0,0,9,9,100,2); cv2.imwrite('/home/claude/work/art/tmp/t1b.png',(rgb[...,::-1]*255).astype(np.uint8))
