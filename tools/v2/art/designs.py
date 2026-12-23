from embro import *
from leg import rip
class Sheet:
    """hand layout helper. f = cm from the outseam (+ front, - back); X mirrored for the left leg so both read from outside"""
    def __init__(s,leg,seed): s.leg=leg; s.g=1 if leg=='R' else -1; s.E=Emb(seed); s.Rp=Emb(seed+1); s.polys=[]; s.rips=[]; s.seed=seed; s.n=0; s.k=1.
    def X(s,f): return 42+s.g*f
    def pt(s,p): return [(s.X(f),y) for f,y in p]
    def ang(s,a): return a if s.g>0 else 180-a
    def br(s,pts,w0,w1,**k): s.n+=1; return branch(s.E,s.pt(pts),w0,w1,seed=s.seed*50+s.n,**k)
    def bl(s,f,y,size,var='A',ang=0,col='mid'): s.n+=1; bloom(s.E,s.X(f),y,size*s.k,var,ang,col,seed=s.seed*50+s.n)
    def sb(s,f,y,size,ang,col='mid'): s.n+=1; return sidebloom(s.E,s.X(f),y,size*s.k**.5,s.ang(ang),col,seed=s.seed*50+s.n)
    def sbt(s,f,y,size,ang,col,fr,w=.2):
        u=np.array([np.cos(D(ang)),np.sin(D(ang))]); e=np.array([f,y])-u*(size*s.k**.5*.62+.25); fr=np.array(fr,float); k=e-u*np.hypot(*(e-fr))*.45; s.br([fr,(fr+k*2)/3 if 0 else (fr+k)/2,e],w,.15,knobs=0,wob=.03); s.sb(f,y,size,ang,col)
    def pe(s,f,y,L,ang,col='pale'):  # a single fallen petal
        s.n+=1; rng=np.random.default_rng(s.seed*50+s.n); E=s.E; E.rng=rng; M=np.diag([1,rng.uniform(.62,.95)]); one_petal(E,M,D(s.ang(ang)),L,L*rng.uniform(.40,.50),.12*L,PINKS[col],np.array([s.X(f),y])-np.array([np.cos(D(s.ang(ang))),np.sin(D(s.ang(ang)))])*L*.5,.45,rng,nvein=4,border=.15,ruff=.03,nr=4.5,notch=.07,bend=rng.normal(0,.22)); E.up()
    def bu(s,f,y,L,ang,col='mid'): s.n+=1; bud(s.E,s.X(f),y,L,s.ang(ang),col,seed=s.seed*50+s.n)
    def rp(s,f,y,w,h,ds): s.n+=1; s.rips.append((f,y,w,h)); s.polys.append(rip(s.Rp,s.X(f),y,w,h,ds,s.seed*50+s.n))
    def cl(s,f,y,size,vars,cols,rot=0,spread=.40,buds=()):
        """truss: blossoms radiating from one node; buds = (angle,dist,length,col) on their own stalks (angles in f-space, y down)"""
        for a,dist,L,c in buds:
            u=np.array([np.cos(D(a)),np.sin(D(a))]); n=np.array([-u[1],u[0]]); p=np.array([f,y]); e=p+u*dist; s.br([p,p+u*dist*.5+n*.35,e],.27,.18,knobs=0,wob=.02); s.bu(e[0]+u[0]*.1,e[1]+u[1]*.1,L,a,c)
        m=len(vars); size=size*s.k; spread=spread*.92
        for k,(v,c) in enumerate(zip(vars,cols)):
            mm=min(m,3); a=rot+k*360/mm+s.E.rng.normal(0,9); rr=size*(spread if mm>2 else spread*.92)*(k<3)*(1.18 if m>3 else 1); sz=size*[1.10,.96,1.16,1.0][k%4]; X=s.X(f+rr*np.cos(D(a))); ax=s.ang(a); s.n+=1
            bloom(s.E,X,y+rr*np.sin(D(a)),sz,v,ax-90+s.E.rng.normal(0,14),c,seed=s.seed*50+s.n,z0=.30*k)
TECOMA=dict(name='tecoma',ramp=['#ebe9e4','#cbd5dc','#9cb1c1','#6d889f','#435a74'],yarn=dict(warp=.045,weft=.056,crown=.32,jit=.09,weftd=.24,speck=.035),
 wash=dict(base=.18,thigh=.62,knee=.22,shin=.12,seat=.46,whisk=.15,honey=.14,cloud=.065,seam=.32,hem=.34,rip=.10),weft=('#fdf8ee','#ddd3c1'),fringe=('#3d6189','#8fadc9'),backing='#75665f')
def tecoma(leg):
    s=Sheet(leg,1 if leg=='R' else 2); d=TECOMA; s.k=1.22
    if leg=='R':
        # one great bough: hem at the back -> over the outseam at the knee -> up the front to the hip
        s.rp(18.6,29.2,6.6,3.0,d); s.rp(18.2,61.2,11.2,5.1,d); s.rp(-20,60,8.0,2.7,d)
        s.br([(-17,107.5),(-13.6,100),(-12.2,92),(-6.5,85),(-3.5,78.5),(3.2,72.5),(3.0,65),(6.8,57.5),(5.4,50),(7.6,43)],2.0,.65,knobs=5,wob=.16)
        s.br([(7.6,43),(5.6,35.5),(7.6,29),(6.2,21)],.65,.26,knobs=2); s.br([(6.6,56.8),(11.0,52.2),(14.2,50.0),(18.6,45.6)],.62,.24,knobs=1); s.br([(3.2,66),(-1.2,60.5),(-5.8,58),(-8.0,50),(-12.6,45.4)],.90,.26,knobs=3)
        s.br([(3.6,71.6),(8.6,74.6),(12.2,74.0),(17,80.5)],.78,.26,knobs=2); s.br([(-12.4,92.4),(-17,87.5),(-18.2,82),(-22,78.6)],.90,.26,knobs=2); s.br([(-7,85.4),(-2.2,89.8),(2.2,89.4),(6.2,94.6)],.85,.28,knobs=2)
        s.br([(5.9,34),(2.4,32.2),(1.4,29)],.36,.18); s.br([(12.4,74.2),(16.6,70.4),(21.6,71.4)],.34,.15); s.br([(-13.2,98.5),(-19.6,96.6),(-23.4,99)],.5,.2)
        for p in(((5.5,51),(2.6,48.6)),((-3.7,79),(-6.9,77)),((7.1,30.5),(9.8,28.9)),((-12.3,94),(-9.6,96.2))): s.br([p[0],((p[0][0]+p[1][0])/2,(p[0][1]+p[1][1])/2-.3),p[1]],.42,.2,knobs=0)
        s.cl(6.0,20.8,6.0,'BDA',('pale','mid','hot'),rot=200,buds=((-66,6.4,2.2,'hot'),(-18,6.8,2.0,'mid')))
        s.cl(.6,29.2,5.0,'FB',('mid','pale'),rot=100)
        s.cl(7.4,41.6,7.2,'DAB',('hot','mid','pale'),rot=95,buds=((-32,8.4,2.3,'mid'),))
        s.cl(.4,50.4,5.2,'EA',('pale','mid'),rot=70)
        s.cl(19.0,44.4,6.0,'BAD',('mid','pale','hot'),rot=150,buds=((-70,6.6,2.1,'hot'),(20,6.6,1.9,'mid')))
        s.bl(9.8,65.0,5.6,'C',35,'mid'); s.cl(-1.8,63.6,6.2,'DBA',('hot','mid','pale'),rot=-110)
        s.cl(-13.4,44.4,6.6,'ABD',('mid','pale','hot'),rot=-70,buds=((-150,7.2,2.1,'mid'),(150,7.2,1.9,'hot')))
        s.sbt(-5.2,40.0,5.0,-62,'mid',(-8.2,51),.3)
        s.cl(17.4,81.8,7.0,'ADBA',('mid','pale','hot','pale'),rot=-15,buds=((172,9.0,2.1,'hot'),))
        s.bu(21.8,71.4,2.4,5,'mid'); s.bl(8.6,75.2,5.4,'E',50,'pale')
        s.cl(-1.8,78.0,5.8,'DBC',('mid','pale','hot'),rot=30)
        s.cl(-22.4,78.2,6.8,'BAD',('hot','mid','pale'),rot=30,buds=((-105,7.8,2.3,'mid'),))
        s.sbt(-13.8,71.2,4.9,-82,'pale',(-18.2,83),.34)
        s.sbt(16.6,90.8,4.9,-28,'hot',(6.4,94),.32)
        s.cl(6.0,95.2,7.2,'ABD',('mid','pale','hot'),rot=10,buds=((184,8.8,2.2,'mid'),))
        s.cl(-9.0,89.4,5.8,'CB',('mid','pale'),rot=120); s.cl(-14.2,101.2,6.0,'AD',('pale','hot'),rot=-40); s.bl(-23.8,99.6,6.2,'B',60,'mid')
        for a in((24.0,20.4,5.4,'E',70,'mid'),(23.4,53.6,4.8,'B',-35,'pale'),(19.6,100.6,6.2,'E',25,'mid'),(-23.6,29.6,5.2,'A',10,'mid')): s.bl(*a)
        for a in((25.6,90.6,3.0,120,'mid'),(-28.6,90.4,3.0,70,'pale')): s.pe(*a)
    else:
        # a bough weeping from the back hip into the front thigh, and a young tree climbing from the front hem
        s.rp(19.0,50.6,9.4,3.7,d); s.rp(17.0,24.0,5.2,2.4,d); s.rp(-19,72.5,9.8,4.4,d)
        s.br([(-12.4,29.4),(-8,31.8),(-3.4,31),(1.6,34.8),(3.2,40.6),(8.0,45.6),(6.8,52.4),(9.2,59)],1.6,.50,knobs=5,wob=.15)
        s.br([(1.4,34.6),(7.2,33.0),(10.4,35.6),(16.4,34.2)],.68,.24,knobs=2); s.br([(3.0,40),(-1.6,44.4),(-3.2,50),(-8.6,53)],.76,.24,knobs=2); s.br([(-3.2,31),(-1.2,26),(3.8,22.4)],.56,.24,knobs=1); s.br([(7,51.4),(3.2,55.2),(3.4,60)],.36,.16)
        s.br([(8.4,107.5),(8.8,100.4),(3.6,94.6),(4.6,86.4),(1.0,79.6),(4.0,73)],1.70,.46,knobs=4,wob=.15); s.br([(4.4,88),(-1.6,84.6),(-6.8,86.4),(-14.0,81.6)],.86,.26,knobs=2); s.br([(3.8,94.4),(10.2,91.4),(12.2,87.4),(18.2,85.6)],.78,.24,knobs=2); s.br([(8.6,101),(1,102.6),(-4.8,99.2),(-11.4,100.6)],.80,.24,knobs=2); s.br([(8.7,99.6),(14,99.2),(18.2,101)],.40,.18)
        for p in(((3.4,42),(6.6,40)),((-3.3,31),(-5.6,34)),((3.2,83.8),(6.4,81.4)),((8.8,102.5),(6.4,105))): s.br([p[0],((p[0][0]+p[1][0])/2,(p[0][1]+p[1][1])/2-.3),p[1]],.42,.2,knobs=0)
        s.cl(-13.6,29.4,7.0,'ADB',('mid','pale','hot'),rot=60,buds=((-172,8.4,2.2,'mid'),))
        s.cl(4.8,21.4,6.0,'BAD',('pale','mid','hot'),rot=-30,buds=((-75,6.4,2.3,'hot'),(-150,6.6,2.0,'mid')))
        s.cl(17.8,34.8,6.6,'DAB',('mid','hot','pale'),rot=-80,buds=((40,8.0,2.1,'mid'),))
        s.cl(5.0,41.0,6.2,'CA',('hot','pale'),rot=60); s.cl(-.8,32.4,5.2,'BA',('mid','pale'),rot=20); s.sbt(-11.4,42.6,4.9,105,'pale',(-7.6,31.8),.36)
        s.cl(-9.6,53.8,6.4,'ABD',('mid','pale','hot'),rot=150,buds=((100,7.0,2.3,'hot'),(50,6.8,1.9,'mid')))
        s.cl(9.6,60.6,7.4,'BADC',('pale','mid','hot','pale'),rot=-10,buds=((62,9.6,2.3,'mid'),(172,8.6,2.1,'hot')))
        s.cl(-1.0,47.6,5.2,'ED',('pale','mid'),rot=40)
        s.cl(2.8,72.8,6.2,'DBA',('hot','pale','mid'),rot=20,buds=((-150,6.0,1.8,'pale'),))
        s.cl(-15.4,81.2,7.2,'ABD',('mid','pale','hot'),rot=-60,buds=((180,8.6,2.3,'mid'),))
        s.cl(-1.0,86.4,6.2,'CAB',('mid','hot','pale'),rot=-25); s.sbt(-14.6,93.0,4.9,160,'mid',(-6.8,86.4),.34)
        s.cl(19.4,86.4,6.8,'ADB',('pale','mid','hot'),rot=100,buds=((-12,8.0,2.0,'mid'),)); s.sbt(16.0,74.0,5.0,-55,'hot',(12.0,87.4),.34)
        s.cl(4.6,96.6,6.8,'ED',('mid','hot'),rot=100); s.cl(-12.6,101.0,6.4,'ADB',('hot','pale','mid'),rot=170); s.bl(19.4,101.2,6.4,'B',40,'pale')
        for a in((23.4,68.4,5.4,'A',15,'pale'),(-24.6,60.4,5.2,'E',30,'mid'),(-25.0,44.0,5.0,'C',-20,'pale'),(-27.0,96.0,5.0,'B',5,'hot')): s.bl(*a)
        for a in((24.4,77.0,3.0,60,'mid'),(-23.4,91.0,3.0,-70,'pale')): s.pe(*a)
    return s,d
GREENSTEM=(hexc('#6d5a3a'),hexc('#2b2414')); VINE=(hexc('#7d8a5c'),hexc('#2f3c26'))
class S2(Sheet):
    def lf(s,f,y,L,ang,W=None,col='deep',**k): s.n+=1; leaf(s.E,s.X(f),y,L,W or L*.52,s.ang(ang),col,seed=s.seed*50+s.n,side=0,bend=s.g*k.pop('bend',.05),**k)
    def hb(s,f,y,size,ang,col='red',sq=.9,**k): s.n+=1; hibiscus(s.E,s.X(f),y,size*1.2,s.ang(ang),col,seed=s.seed*50+s.n,sq=sq,**k)
    def hbud(s,f,y,L,ang,col='red'): s.n+=1; bud(s.E,s.X(f),y,L,s.ang(ang),col,seed=s.seed*50+s.n,w=L*.36,cal=('#2c4a2c','#5f8450'),cl=.52)
    def st(s,pts,w0,w1,col=GREENSTEM,**k): s.n+=1; return branch(s.E,s.pt(pts),w0,w1,seed=s.seed*50+s.n,col=col,**k)
    def ja(s,f,y,size,ang=0,col='cream',sq=.9,**k): s.n+=1; jasmine(s.E,s.X(f),y,size*1.22,ang,col,seed=s.seed*50+s.n,sq=sq,**k)
    def jbud(s,f,y,L,ang,col='cream',w=None): s.n+=1; bud(s.E,s.X(f),y,L,s.ang(ang),col,seed=s.seed*50+s.n,w=w or L*.40,cal=('#4c6240','#8ba070'),cl=.34)
    def spray(s,f,y,ang,L,n=6,fl=(),lcol='sage'):
        """melur spray: a thin arching stem with paired leaves, side stalks with buds, blossoms near the tip"""
        a=D(ang); u=np.array([np.cos(a),np.sin(a)]); m=np.array([-u[1],u[0]]); b=.14*L*(1 if s.E.rng.random()<.5 else -1); c=lambda t:np.array([f,y])+u*L*t+m*b*np.sin(np.pi*t); pts=[c(t) for t in np.linspace(0,1,6)]; s.st(pts,.30,.13,VINE,knobs=1,wob=.05)
        for i in range(n):
            t=.12+.62*i/max(1,n-1); p=c(t); sg=1 if i%2 else -1; aa=ang+sg*(52+s.E.rng.normal(0,7)); s.lf(p[0],p[1],L*.20+1.9+s.E.rng.normal(0,.3),aa,None,lcol,bend=.07*sg)
        for t,sg,k in((.50,1,3.6),(.62,-1,3.9),(.80,1,4.0),(.93,-1,3.8),(1.,1,3.3)):
            p=c(t); aa=ang+sg*(34+s.E.rng.normal(0,8)); v=np.array([np.cos(D(aa)),np.sin(D(aa))]); e=p+v*k; s.st([p,(p+e)/2+m*.12*sg,e],.15,.11,VINE,knobs=0,wob=.01); s.jbud(e[0],e[1],1.8+.6*s.E.rng.random(),aa)
        for t,off,size,col in fl: p=c(t)+m*off; s.ja(p[0],p[1],size,s.E.rng.uniform(0,90),col,sq=s.E.rng.uniform(.78,1.))
RAYA=dict(name='bungaraya',ramp=['#dedcd7','#a7a7a8','#67676a','#353538','#19191b'],yarn=dict(warp=.045,weft=.056,crown=.26,jit=.085,weftd=.42,speck=.03),
 wash=dict(base=.16,thigh=.40,knee=.17,shin=.09,seat=.30,whisk=.13,honey=.12,cloud=.055,seam=.32,hem=.36,rip=.12),weft=('#f6efe0','#cfc3aa'),fringe=('#22242b','#74787f'),backing='#4a3b37')
def bungaraya(leg):
    s=S2(leg,11 if leg=='R' else 12); d=RAYA
    if leg=='R':
        s.rp(18.8,27.6,9.6,4.7,d); s.rp(-21,59.5,6.8,2.6,d)
        s.st([(-14,107.5),(-12,98),(-6.5,90),(-4.5,81),(1.5,73.5),(4.5,64),(3.6,54),(7.2,45),(5.8,36),(7.6,27)],1.45,.42,knobs=4,wob=.14); s.st([(4.4,62),(10.2,57),(15.6,55)],.55,.3,knobs=1); s.st([(-5.2,85),(-11.6,79.6),(-17.6,77.4)],.60,.3,knobs=1); s.st([(3.8,55),(-2.2,50.6),(-8.4,49.4)],.55,.28,knobs=1); s.st([(-1.6,77),(5,80.4),(10.6,85.6)],.60,.3,knobs=1); s.st([(6.0,38),(1,33.4),(-2.6,28.4)],.40,.2); s.st([(-11,96),(-17.4,95.4),(-21.6,99)],.45,.22); s.st([(10,57),(13,50.4),(14.6,45.8)],.32,.18); s.st([(8.6,83),(15.4,80.4),(19.4,75.2)],.32,.18); s.st([(-16.6,77.6),(-20.4,71.6),(-20.4,69.2)],.3,.18)
        for a in((8,30,6.6,-25),(6.2,33,6.0,205),(7.0,46,6.8,20),(3.8,50,5.4,190),(12,56.4,6.6,75),(15,55.6,7.2,20),(17.6,54,6.0,-40),(4.6,66,6.4,25),(1.2,74,6.2,215),(-7,50,7.2,150),(-9,49.4,6.4,-120),(-12,79.8,6.4,100),(-18,77.4,7.0,190),(-16.4,78,5.6,60),(9,84,7.0,140),(12,86,7.2,50),(11,85,6.2,-20),(-7,91,6.4,15),(-12.6,99,6.6,30),(-13.4,103,6.0,165),(-18,95.6,5.4,-80),(7.4,28,5.6,-70),(14.0,48,4.4,10),(16.4,80,4.6,60),(1.2,33.6,4.6,150)): s.lf(*a,serr=.16,col='deep' if (int(a[0]*10)%3) else 'olive')
        s.hb(8.0,22.8,10.0,-35,'red',.86); s.hbud(-2.8,28.0,3.6,-120,'crim'); s.hb(5.6,43.2,11.6,30,'crim',.92); s.hbud(14.8,45.2,3.8,-72,'red'); s.hb(17.4,57.4,10.6,55,'red',.84)
        s.hb(-9.8,47.6,10.4,-150,'rose',.88); s.hb(1.6,67.6,9.4,160,'red',.80); s.hb(-18.0,79.4,11.2,-175,'crim',.90); s.hbud(-20.4,68.6,3.6,-92,'red'); s.hbud(19.8,74.6,3.8,-58,'rose'); s.hb(11.2,88.4,11.4,65,'rose',.92); s.hb(-8.6,95.0,9.8,-20,'red',.86); s.hbud(-22.0,99.4,3.6,130,'red')
        for a in((24,41.4,3.6,40,'red'),(23.4,99,3.6,-30,'rose'),(-24,34.6,3.4,70,'crim')): s.pe(*a)
    else:
        s.rp(18.4,49.4,7.4,3.1,d); s.rp(16.8,72.6,8.4,4.0,d)
        s.st([(-11,27),(-5,30.4),(1.4,30),(5.6,35.4),(4.0,43),(7.0,50.4),(5.4,58.6)],1.30,.40,knobs=3,wob=.14); s.st([(4.0,32.6),(10.4,31),(15.6,27.4)],.55,.28,knobs=1); s.st([(4.2,42),(-1.6,46.4),(-7.4,48.4)],.55,.28,knobs=1); s.st([(6.8,50),(11.8,56.4)],.36,.2)
        s.st([(6.4,107.5),(5.6,98),(.6,91.6),(2.2,83),(-1.0,75.6)],1.40,.42,knobs=3,wob=.14); s.st([(1.4,88),(8.6,84.6),(14.6,86.4)],.60,.3,knobs=1); s.st([(1.2,92.4),(-6.4,91),(-13.4,86)],.62,.3,knobs=1); s.st([(5.6,99),(-3,101),(-10,99.6)],.5,.26,knobs=1); s.st([(-6.6,48.2),(-12,53.6),(-12.4,58.4)],.32,.18); s.st([(9,84.6),(13.6,79.6),(19.6,79)],.32,.18); s.st([(-1.8,29.8),(-1.6,24.6),(1.2,19.8)],.36,.2)
        for a in((-9,29,6.8,170),(-12,27.4,6.2,-130),(-7,30.6,6.6,70),(3,31,5.6,-60),(5.6,36,6.4,15),(4.2,44,6.0,170),(7,50,5.8,-15),(12,31,6.8,60),(16,27.6,6.4,-25),(14.4,28,5.8,-100),(-6,48,6.8,110),(-8,48.6,6.6,190),(5.6,58,6.8,160),(6.4,60,6.6,60),(5.2,59,6.0,10),(-1,77,6.2,-140),(-.4,76,6.4,-20),(13,86.4,7.0,75),(16,86,6.6,10),(12,85.4,5.8,-120),(-12,87,7.0,115),(-14,86,6.4,-160),(5.8,99,6.2,30),(3,95.6,5.4,150),(-9,99.8,6.4,60),(-10,99.6,6.6,200),(11,57,4.6,20),(-1.6,25,4.4,-150)): s.lf(*a,serr=.16,col='deep' if (int(a[0]*10)%3) else 'olive')
        s.hb(-11.6,29.6,11.4,-160,'crim',.90); s.hbud(1.6,19.2,3.8,-62,'red'); s.hb(17.0,29.6,10.6,20,'rose',.88); s.hb(4.8,39.4,9.8,150,'red',.84); s.hb(-8.0,50.2,10.2,140,'red',.88); s.hbud(-12.4,59.0,3.6,95,'crim'); s.hb(6.2,61.8,11.6,70,'crim',.92); s.hbud(12.2,57.0,3.6,40,'red')
        s.hb(-1.4,73.2,9.6,-70,'rose',.84); s.hb(15.2,88.4,11.2,45,'red',.90); s.hbud(20.2,79.0,3.8,-8,'crim'); s.hb(-14.0,85.0,11.2,-150,'red',.90); s.hb(4.6,97.6,10.2,20,'crim',.86); s.hb(-11.2,101.2,8.8,165,'rose',.86)
        for a in((23.4,62,3.6,30,'crim'),(-24.6,70,3.6,100,'rose'),(23.6,101,3.4,10,'red')): s.pe(*a)
    return s,d
MELUR=dict(name='melur',ramp=['#dcdedd','#8d9cb0','#465a7f','#1d2e50','#0c142a'],yarn=dict(warp=.045,weft=.056,crown=.20,jit=.075,weftd=.26,speck=.02),
 wash=dict(base=.07,thigh=.24,knee=.10,shin=.05,seat=.18,whisk=.10,honey=.10,cloud=.035,seam=.28,hem=.32,rip=.12),weft=('#f6efe0','#cfc3aa'),fringe=('#1c2b4c','#7f8fa8'),backing='#4a3b37')
def melur(leg):
    s=S2(leg,21 if leg=='R' else 22); d=MELUR; T=lambda *k:k
    if leg=='R':
        s.st([(-12,107.5),(-8.6,97),(-4.6,87),(1.2,78),(3.2,67),(1.8,56),(5.4,46),(4.4,36)],.75,.34,VINE,knobs=3,wob=.10)
        s.spray(4.4,37,-68,17,6,(T(.78,1.2,5.4,'cream'),T(.98,-.8,4.8,'cream'),T(.56,-1.6,4.6,'ivory'))); s.spray(5.0,47,-28,15,6,(T(.74,-1.2,5.2,'cream'),T(.95,.9,5.6,'cream'),T(.44,1.4,4.4,'ivory'))); s.spray(1.8,57,-152,17,6,(T(.72,1.4,5.6,'cream'),T(.95,-.8,5.0,'ivory')))
        s.spray(3.0,66,12,17,6,(T(.66,-1.5,5.4,'cream'),T(.88,1.0,5.8,'cream'),T(1.02,-1.2,4.4,'ivory'))); s.spray(.8,78.6,-170,18,6,(T(.70,1.2,5.4,'cream'),T(.92,-1.2,5.6,'ivory'))); s.spray(-3.6,85.6,22,19,6,(T(.62,1.6,5.2,'ivory'),T(.82,-1.,5.8,'cream'),T(1.0,1.2,4.8,'cream'))); s.spray(-8.4,97,-162,15,6,(T(.74,-1.1,5.4,'cream'),T(.96,1.,4.8,'cream'))); s.spray(-7.6,95,48,13,5,(T(.95,0,5.2,'cream'),))
        for a in((2.6,52.4,5.6),(4.8,43.8,5.0),(1.6,73.6,5.8),(-6.6,91.6,5.8),(3.4,62.2,4.6),(-10.2,101.4,5.2),(23.6,30.6,4.4),(24.2,56,4.0),(-23.6,36.4,4.6),(-26,64.4,4.0),(19.4,100.8,4.8),(23.6,82.4,3.8)): s.ja(*a,ang=a[0]*17)
    else:
        s.st([(-8,24.6),(-3,30),(2.6,34),(3.0,43),(6.4,52)],.70,.30,VINE,knobs=2,wob=.10); s.st([(9,107.5),(7,97),(1.8,88.6),(1.0,79),(4.4,70)],.75,.30,VINE,knobs=3,wob=.10)
        s.spray(-2.6,30,-150,15,6,(T(.70,1.3,5.4,'cream'),T(.94,-1.,5.6,'cream'))); s.spray(-1,31.6,-62,13,5,(T(.76,1.,5.2,'ivory'),T(.98,-.8,4.8,'cream'))); s.spray(2.6,35,-8,17,6,(T(.64,-1.3,5.4,'cream'),T(.86,1.2,5.8,'cream'),T(1.02,-.9,4.6,'ivory'))); s.spray(3.0,43.4,152,17,6,(T(.72,1.2,5.6,'cream'),T(.95,-1.,5.0,'ivory'))); s.spray(6.4,52,58,17,6,(T(.55,-1.4,5.0,'ivory'),T(.78,1.2,5.8,'cream'),T(1.,-.8,5.2,'cream')))
        s.spray(4.4,71,-140,14,5,(T(.76,-1.,5.4,'cream'),T(.98,.8,4.8,'ivory'))); s.spray(1.0,80,-24,17,6,(T(.70,1.2,5.6,'cream'),T(.94,-1.,5.4,'cream'))); s.spray(1.4,86.6,-176,19,7,(T(.62,-1.5,5.2,'ivory'),T(.82,1.1,5.8,'cream'),T(1.,-1.1,5.0,'cream'))); s.spray(6.8,96,-14,15,6,(T(.72,1.1,5.6,'cream'),T(.96,-.9,5.0,'ivory'))); s.spray(6.4,97,164,17,6,(T(.74,-1.,5.4,'cream'),T(.96,1.,5.2,'cream')))
        for a in((1.6,33.4,5.8),(4.6,48.0,5.4),(4.6,68.6,5.4),(1.2,83.6,5.8),(6.0,92.2,5.6),(-6.4,26.4,5.0),(8.4,102.6,5.0),(23.8,24.4,4.4),(-22.8,58,4.6),(-24.4,74,4.0),(23.4,69,4.2),(-24.6,40.4,3.9)): s.ja(*a,ang=a[0]*17)
    return s,d
ALL=dict(tecoma=tecoma,bungaraya=bungaraya,melur=melur)
