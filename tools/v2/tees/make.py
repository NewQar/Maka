"""python3 make.py <asset> <tall|petite> : draft, drape, build. Specs in metres."""
import sys,time; from build import *; from view import snap,body,SKIN
FIG={'tall':dict(c=np.array([0,1.60,-.03]),s=1.,to=np.array([0,1.60,-.03])),'petite':dict(c=np.array([0,1.60,-.03]),s=.885,to=np.array([0,1.490,.010]))}
SPEC={('tee-clo','tall'):dict(W=.325,Wh=.313,L=.755,Xs=.29,sd=.050,ad=.244,Xn=.1025,df=.088,db=.022,caph=.130,ls=.185,wo=.455),
 ('tee-clo','petite'):dict(W=.290,Wh=.280,L=.675,Xs=.258,sd=.045,ad=.218,Xn=.0925,df=.080,db=.020,caph=.116,ls=.165,wo=.405),
 ('tee-classic','tall'):dict(W=.283,Wh=.276,L=.720,Xs=.236,sd=.046,ad=.222,Xn=.0985,df=.092,db=.021,caph=.142,ls=.105,wo=.375),
 ('tee-classic','petite'):dict(W=.246,Wh=.246,L=.635,Xs=.205,sd=.040,ad=.196,Xn=.0890,df=.086,db=.019,caph=.126,ls=.085,wo=.325)}
FAB={'tee-clo':dict(kb=2.5e-5,hem=6e-5),'tee-classic':dict(kb=1.6e-5,hem=4.5e-5)}
def tee(name,fig,test=False):
    s=dict(SPEC[(name,fig)],dens=dict(hem=1.7,collar=2.)); g=draft(s); r,l=neckring(g); ribbon(g,r,l,.021 if fig=='tall' else .0195,3,.87,'collar'); k=FAB[name]; constraints(g,kb=k['kb'],kbs=dict(collar=3e-4,hem=k['hem']),ces=dict(collar=2e-5)); T=FIG[fig]
    X=start(g,lambda n,x:(x-T['c'])*T['s']+T['to']); return g,X
if __name__=='__main__':
    name,fig=sys.argv[1:3]; t=time.time(); g,X=tee(name,fig); print('pattern',g['info'],'solver',g['ns'],len(g['Fs'])); x=drape(g,fig,X); np.savez(W_+f'x-{name}-{fig}.npz',x=x,F=g['Fs']); V,F=body(fig); cy=1.3 if fig=='tall' else 1.2
    snap(W_+f'p-{name}-{fig}.jpg',[(V,F,SKIN),(x,g['Fs'],(.85,)*3)],px=560,focus=(0,cy,0,.95)); print('drape s',round(time.time()-t)); finish_tee(g,x,fig,name); print('total s',round(time.time()-t))
