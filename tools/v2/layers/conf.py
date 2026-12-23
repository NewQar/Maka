"""Per garment: source landmarks. Per garment and figure: where they go. Right arm (x>0), metres."""
import numpy as np
from core import *
ARM=dict(tall=[(.200,1.462,-.045),(.243,1.320,-.066),(.267,1.170,-.070),(.283,1.060,-.041),(.293,.985,-.012),(.294,.958,-.001)],
       petite=[(.172,1.366,.004),(.203,1.250,-.014),(.231,1.118,-.020),(.248,1.000,.018),(.263,.915,.043),(.268,.880,.054)])
SRC=dict(knit=[(.172,1.415,.010),(.187,1.313,.017),(.196,1.193,.033),(.224,1.106,.050),(.243,1.000,.062),(.244,.900,.076),(.244,.862,.078)],
 hoodie=[(.190,1.475,-.045),(.250,1.400,-.040),(.305,1.334,-.030),(.364,1.266,-.028),(.424,1.199,-.012),(.494,1.141,.006),(.537,1.100,.024),(.564,1.062,.036)])
LINE=dict(hoodie=[(.215,1.00),(.222,1.30),(.205,1.40),(.200,1.55),(.22,1.62)])   # x of the body/sleeve border at height y
def torso(S,T,sx,sy,sz,fz=None,ztilt=0.):
    S=np.array(S,float); T=np.array(T,float)
    def f(V):
        y=V[:,1]-S[1]; o=np.empty_like(V); o[:,0]=T[0]+(V[:,0]-S[0])*(sx(V[:,1]) if callable(sx) else sx); o[:,1]=T[1]+y*(sy if not callable(sy) else 1)+(0 if not callable(sy) else sy(y)); o[:,2]=T[2]+(V[:,2]-S[2])*(sz(V[:,1]) if callable(sz) else sz)+ztilt*(o[:,1]-T[1]); return o
    return f
FIT={
 ('knit','tall'):dict(torso=torso((0,1.415,.0),(0,1.505,.0),lambda y:np.interp(y,[.88,.95,1.05,1.3],[1.03,1.03,1.10,1.15]),1.10,lambda y:np.interp(y,[.88,.95,1.1],[.98,.98,1.04]),ztilt=-.03),rs=lambda t:np.interp(t,[0,.3,.85,.92,1],[1.12,1.10,1.06,.97,.95])),
 ('knit','petite'):dict(torso=torso((0,1.415,.0),(0,1.395,.012),lambda y:np.interp(y,[.88,.95,1.05,1.3],[.98,.98,1.0,1.0]),.96,.98),rs=lambda t:np.interp(t,[0,.3,.85,.92,1],[1.0,1.0,.98,.80,.78])),
 ('hoodie','tall'):dict(torso=torso((0,1.475,-.015),(0,1.482,.004),lambda y:np.interp(y,[.91,.985,1.04,1.2],[1.045,1.045,1.09,1.12]),1.04,lambda y:np.interp(y,[.91,.985,1.04,1.2],[1.06,1.06,1.11,1.14])),rs=lambda t:np.interp(t,[0,.3,.88,.93,1],[1.08,1.08,1.05,.92,.90])),
 ('hoodie','petite'):dict(torso=torso((0,1.475,-.015),(0,1.38,.022),lambda y:np.interp(y,[.91,.985,1.04,1.2,1.4],[.965,.965,1.03,1.03,.98]),.90,lambda y:np.interp(y,[.91,.985,1.04,1.2],[.96,.96,1.02,1.04]),ztilt=.03),rs=lambda t:np.interp(t,[0,.3,.88,.93,1],[1.0,1.0,.95,.74,.72])),
}
def sleevew(V,line,wd=.05):
    ln=np.array(line); x=abs(V[:,0]); xl=np.interp(V[:,1],ln[:,1],ln[:,0]); w=np.interp(V[:,1],[ln[1][1]-.05,ln[1][1]+.03,ln[-1][1]],[.012,.028,wd]); return smooth(-w,w,x-xl)
