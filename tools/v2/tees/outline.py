import numpy as np,cv2
W='/home/claude/work/tees/'
def loop(F):
    e=np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]; k=np.sort(e,1); u,ix,c=np.unique(k,axis=0,return_index=True,return_counts=True); b=e[ix[c==1]]; nx=dict(b.tolist()); 
    s=b[0,0]; L=[s]; 
    while nx[L[-1]]!=s: L.append(nx[L[-1]])
    return np.array(L)
def pan(name,blocks,sc,lab):
    d=np.load(W+name+'.npz'); im=np.full((1100,2400,3),255,np.uint8); x0=50; 
    for b in blocks:
        s=d['B']==b; T=d['T'][s]; L=loop(T); P=d['VT'][L]*sc[b]; F=d['F'][s]; m=dict(zip(T.ravel(),F.ravel())); X=d['V'][[m[i] for i in L]]*(2.536 if name=='over' else .001)
        P=P-P.min(0); q=(P*[1,-1]*900+[x0,900]).astype(int); cv2.polylines(im,[q],True,(0,0,0),1)
        # resample & corner angle
        a=np.roll(P,3,0)-P; c=np.roll(P,-3,0)-P; ang=np.degrees(np.arccos(np.clip((a*c).sum(1)/np.linalg.norm(a,axis=1)/np.linalg.norm(c,axis=1),-1,1)))
        cor=[i for i in range(len(L)) if ang[i]<150 and ang[i]==min(ang[(i+np.arange(-4,5))%len(L)])]
        print(name,b,'size',P.max(0).round(3),'n',len(L)); 
        for i in cor: print('   c',i,P[i].round(3),'ang %.0f'%ang[i],'3d',X[i].round(3)); cv2.circle(im,tuple(q[i]),5,(0,0,255),-1); cv2.putText(im,str(i),tuple(q[i]+5),0,.5,(255,0,0))
        np.savez(W+f'loop-{name}-{b}.npz',P=P,X=X,cor=cor); x0+=int(P[:,0].max()*900)+40
    cv2.imwrite(W+f'pat-{name}.png',im)
pan('over',[3,0,9,6,12,15],{b:np.array([1.93,1.93]) for b in(0,3,6,9,12,15)},'')
pan('classic',[8,11,4,2,9,10,3,1,0],{**{b:np.array([1,1.]) for b in(8,9,10,11)},**{b:np.array([1.15,1.15]) for b in(0,1,2,3,4)}},'')
