"""python3 make.py <asset> <tall|petite> : draft, drape, build. Specs in metres."""
import sys,time; from build import *; from view import snap,body,SKIN
FIG={'tall':dict(c=np.array([0,1.60,-.03]),s=1.,to=np.array([0,1.60,-.03])),'petite':dict(c=np.array([0,1.60,-.03]),s=.885,to=np.array([0,1.490,.010]))}
SPEC={('tee-clo','tall'):dict(W=.325,Wh=.313,L=.755,Xs=.29,sd=.050,ad=.244,Xn=.1025,df=.088,db=.022,caph=.147,ls=.172,wo=.372),
 ('tee-clo','petite'):dict(W=.300,Wh=.302,L=.690,Xs=.258,sd=.045,ad=.218,Xn=.0925,df=.080,db=.020,caph=.135,ls=.146,wo=.308),
 ('tee-classic','tall'):dict(W=.292,Wh=.292,L=.725,Xs=.238,sd=.046,ad=.238,Xn=.0985,df=.090,db=.021,caph=.136,ls=.126,wo=.388),
 ('tee-classic','petite'):dict(W=.268,Wh=.273,L=.655,Xs=.207,sd=.040,ad=.206,Xn=.0890,df=.084,db=.019,caph=.123,ls=.104,wo=.304)}
SPEC[('lstee','tall')]=dict(SPEC[('tee-clo','tall')],ls=.375,wo=.262,cuff=True,cl=.205,cw=.055); SPEC[('lstee','petite')]=dict(SPEC[('tee-clo','petite')],ls=.350,wo=.232,cuff=True,cl=.178,cw=.050)
FAB={'lstee':dict(kb=2.5e-5,hem=6e-5),'tee-clo':dict(kb=2.5e-5,hem=6e-5),'tee-classic':dict(kb=2.2e-5,hem=4.5e-5)}
A0=lambda name,fig: 14 if fig=='tall' and name!='tee-classic' else 22   # how far the arms are lifted at the start
def tee(name,fig,kb=None):
    s=dict(SPEC[(name,fig)],dens=dict(hem=1.7,collar=2.)); g=draft(s); r,l=neckring(g); ribbon(g,r,l,.021 if fig=='tall' else .0195,3,.87,'collar'); k=dict(FAB[name]); k['kb']=kb or k['kb']; T=FIG[fig]
    if s.get('cuff'):
        for q in'RL': p=g['P']['sl'+q]; ring=g['sim'][g['off']['sl'+q]+p.seg['hem']][:-1]; ribbon(g,ring,np.full(len(ring),s['cl']/len(ring)),s['cw'],5,.97,'cuff'+q)
        g['tag']=np.where((g['tag']=='main')&np.isin(g['pan'],['slR','slL']),'sleeve',g['tag'])   # long sleeves a little firmer so the elbow folds stay broad
    constraints(g,kb=k['kb'],kbs=dict(collar=3e-4,hem=k['hem'],cuffR=2.5e-4,cuffL=2.5e-4,sleeve=4.5e-5),ces=dict(collar=2e-5,cuffR=1e-5,cuffL=1e-5))
    X=start(g,lambda n,x:(x-T['c'])*T['s']+T['to'],tube=(fig,A0(name,fig)) if s.get('cuff') or name=='tee-classic' else None); return g,X
if __name__=='__main__':
    name,fig=sys.argv[1:3]; t=time.time(); g,X=tee(name,fig); print('pattern',g['info'],'solver',g['ns'],len(g['Fs'])); x=drape(g,fig,X,A0(name,fig)); np.savez(W_+f'x-{name}-{fig}.npz',x=x,F=g['Fs']); V,F=body(fig); cy=1.3 if fig=='tall' else 1.2
    print('drape s',round(time.time()-t)); parts,x=finish_tee(g,x,fig,name); snap(W_+f'p-{name}-{fig}.jpg',[(V,F,SKIN)]+[(p['V'],p['F'],(.85,)*3,p['N']) for p in parts],px=560,focus=(0,cy,0,.95)); snap(W_+f'k-{name}-{fig}.jpg',[(V,F,(1.,0,0))]+[(p['V'],p['F'],(.85,)*3,p['N']) for p in parts],views=(20,50,130,160,200,230,310,340),px=420,focus=(0,cy+.12,0,.55)); print('total s',round(time.time()-t))
