"""Flat trouser patterns (metres), graded to each figure. Panel grid: rows go hem (0) -> crotch (RC) -> waist seam (R), columns inner edge
(inseam, then crotch curve and centre seam) -> side seam. u = across from centre line (inner negative = crotch extension), v = up, 0 at crotch level."""
import sys,numpy as np
SHORT=any('shorts' in a for a in sys.argv)
RC,RT=(44 if SHORT else 100),28          # rows below / above the crotch
CF,CB=32,39           # columns front / back
R=RC+RT
# waist: seam height front/back (bottom of waistband), band height; crotch: height of the fork; hip/thigh/knee/hem widths of the FLAT front and back panels
BODY={'tall':dict(wf=1.045,wb=1.075,band=.041,crotch=.868,knee=.50,hy=.96,sc=1.),'petite':dict(wf=1.000,wb=1.026,band=.038,crotch=.796,knee=.475,hy=.89,sc=.925)}
STY={ # front/back: hip width, crotch extension, knee width, hem width;  drop = extra low crotch, len = hem height above ground when hanging dead straight (smaller = more break)
 'pants':dict(f=(.252,.050,.236,.204),b=(.272,.102,.272,.240),drop=.008,hem=.052,crease=1),
 'shorts':dict(f=(.256,.054,.284,.284),b=(.278,.106,.326,.326),drop=.010,hem=.585,crease=1),
 'jeans':dict(f=(.264,.062,.288,.270),b=(.290,.116,.332,.312),drop=.024,hem=.050,crease=0),
 'cargo':dict(f=(.258,.054,.264,.244),b=(.281,.106,.304,.282),drop=.014,hem=.054,crease=0),
 'wide' :dict(f=(.262,.052,.285,.292),b=(.285,.110,.330,.337),drop=.012,hem=.044,crease=1),
}
def resample(P,n):
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; t=np.linspace(0,d[-1],n) if np.isscalar(n) else np.asarray(n)*d[-1]
    return np.c_[np.interp(t,d,P[:,0]),np.interp(t,d,P[:,1])]
def bez(p0,p1,p2,p3,n=80):
    t=np.linspace(0,1,n)[:,None]; p0,p1,p2,p3=map(np.asarray,(p0,p1,p2,p3)); return (1-t)**3*p0+3*(1-t)**2*t*p1+3*(1-t)*t*t*p2+t**3*p3
def winslow(X,it=1500):
    X=X.copy()
    for k in range(it):
        a=(X[2:,1:-1]-X[:-2,1:-1])/2; b=(X[1:-1,2:]-X[1:-1,:-2])/2
        g22=(a**2).sum(-1,keepdims=True); g11=(b**2).sum(-1,keepdims=True); g12=(a*b).sum(-1,keepdims=True)
        c=(X[2:,2:]+X[:-2,:-2]-X[2:,:-2]-X[:-2,2:])/4
        N=(g11*(X[2:,1:-1]+X[:-2,1:-1])+g22*(X[1:-1,2:]+X[1:-1,:-2])-2*g12*c)/(2*(g11+g22)); X[1:-1,1:-1]+=.9*(N-X[1:-1,1:-1])
    return X
def panel(style,fig,which,waist_half,top):
    """which 'f'|'b'; waist_half = flat waist seam width for this panel; top = (v at centre, v at side) of the waist seam."""
    S=STY[style]; B=BODY[fig]; sc=B['sc']; hip,ext,knee,hem=[x*sc for x in S[which]]; cr=B['crotch']-S['drop']; vk=-(cr-B['knee']); vh=-(cr-S['hem']*(sc if S['hem']>.2 else 1)-(0 if S['hem']>.2 else .010 if fig=='petite' else .008)); vhip=B['hy']-cr
    # leg: grain line centred under the thigh, so side and inseam fall evenly
    th=hip+ext; cx=-ext+th/2; cx+= (.012 if which=='f' else -.004)*sc
    ins=np.vstack([bez((cx-hem/2,vh),(cx-hem/2,vh+.15),(cx-knee/2,vk-.12),(cx-knee/2,vk)),bez((cx-knee/2,vk),(cx-knee/2,vk+.14),(-ext+.016*sc,-.12),(-ext,0))[1:]])
    if SHORT: vk=vh+.10; ins=np.vstack([np.array([(cx-hem/2,vh),(cx-hem/2,vh+.05)]),bez((cx-hem/2,vh+.05),(cx-hem/2,vh+.16),(-ext+.012*sc,-.10),(-ext,0))[1:]])
    out=np.vstack([bez((cx+hem/2,vh),(cx+hem/2,vh+.15),(cx+knee/2,vk-.12),(cx+knee/2,vk)),bez((cx+knee/2,vk),(cx+knee/2,vk+.14),(hip,-.14),(hip,0.0))[1:],bez((hip,0),(hip,vhip*.2),(hip,vhip*.5),(hip-.001,vhip*.7))[1:]])
    if SHORT: out=np.vstack([np.array([(cx+hem/2,vh)]),bez((cx+hem/2,vh+.05),(cx+hem/2,vh+.15),(hip,-.10),(hip,0.0)),bez((hip,0),(hip,vhip*.2),(hip,vhip*.5),(hip-.001,vhip*.7))[1:]])
    vc,vs=top
    slant=.006*sc if which=='f' else .022*sc                     # centre back leans in; the rest of the shaping is the yoke
    dart=.012*sc if which=='f' else .018*sc
    wt=waist_half+dart; xs=slant+wt
    out=np.vstack([out,bez((hip-.001,vhip*.7),(hip-.002,vhip*1.0),(xs+(hip-xs)*.40,vs-(vs-vhip)*.55),(xs,vs))[1:]])
    h=(.062 if which=='f' else .085)*sc; k=slant*h/vc
    J=np.vstack([bez((-ext,0),(-ext*.42,.002 if which=='f' else -.004),(k-.004,h*.42),(k,h)),np.array([(slant,vc)])])
    # rows
    dI=resample(ins,RC+1); vI=dI[:,1]; iu=np.interp(vI,ins[:,1],ins[:,0])
    vO=np.linspace(vh,0,RC+1); L=np.zeros((R+1,2)); O=np.zeros((R+1,2)); L[:RC+1]=np.c_[np.interp(vO,ins[:,1],ins[:,0]),vO]
    O[:RC+1]=np.c_[np.interp(vO,out[:,1],out[:,0]),vO]; L[RC:]=resample(J,RT+1); up=out[out[:,1]>=-1e-9]; O[RC:]=resample(up,RT+1)
    # let the rows ease up to the fork on the side seam as well (keeps cells square)
    n=(CF if which=='f' else CB); s=np.linspace(0,1,n+1)[None,:,None]; X=L[:,None]*(1-s)+O[:,None]*s
    if which=='f' and not SHORT:                            # front hem is cut a little higher in the middle, so it clears the shoe
        X[0,:,1]+=(.012 if fig=='tall' else .015)*np.sin(np.pi*s[0,:,0])**1.2
    # waist seam: gentle curve between centre and side
    X[R,:,1]=vc+(vs-vc)*(s[0,:,0]**1.5)
    X=winslow(X)
    for r in range(1,R):                                   # even spacing along each row, eased in so the fork cells stay small
        X[r]=resample(X[r],n+1)
    Y=X.copy()
    if dart: # yoke shaping: rest shape narrows towards the waist over the yoke depth
        d=np.clip((X[...,1]-(vs-.075*sc))/(.075*sc),0,1); f=1-(dart/wt)*d; Y[...,0]=slant+(X[...,0]-slant)*f if True else 0
    return X,Y        # X = drawing / UV pattern, Y = sewing (rest) pattern
