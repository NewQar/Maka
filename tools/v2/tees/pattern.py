"""Flat pattern -> conforming mesh. A panel is a closed list of named edges; bands (hem, neckline) get their own straight rows so hems stay ruler-crisp."""
import numpy as np
from scipy.spatial import Delaunay,cKDTree
from matplotlib.path import Path
def arc(P): return np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
def at(P,s): a=arc(P); return np.c_[np.interp(s,a,P[:,0]),np.interp(s,a,P[:,1])]
def ln(P): return arc(P)[-1]
class Panel: pass
def panel(name,segs,counts,h,bands={},inner_lines=()):
    """segs: ordered [(name,polyline)] counter-clockwise. counts: name->number of intervals. bands: seg name->(rows,dr). returns Panel with P (n,2), F, tag per face, seg[name]=vertex ids (with ends), par[name]=fractions"""
    p=Panel(); p.name=name; names=[s[0] for s in segs]; pl={k:np.asarray(v,float) for k,v in segs}; n=len(segs); cut={k:[0,ln(pl[k])] for k in names}
    for b,(r,dr) in bands.items(): i=names.index(b); cut[names[i-1]][1]-=r*dr; cut[names[(i+1)%n]][0]+=r*dr
    pts=[];p.seg={};p.par={}
    def add(q): pts.append(q); return len(pts)-1
    corner={}
    chain=[] # boundary of the interior region
    ids={}
    # sample every segment: optional low piece, main, high piece
    for i,k in enumerate(names):
        a,b=cut[k]; L=ln(pl[k]); prv,nxt=names[i-1],names[(i+1)%n]; s=[]
        if a>0: r,dr=bands[prv]; s+=[j*dr for j in range(r)]
        s+=list(np.linspace(a,b,counts[k]+1))
        if b<L-1e-9: r,dr=bands[nxt]; s+=[b+(j+1)*dr for j in range(r)]
        s=np.array(s); q=at(pl[k],s); I=[]
        for j,(x,t) in enumerate(zip(q,s)):
            if j==0 and i>0: I.append(ids[prv][-1]); continue
            if j==len(q)-1 and i==n-1: I.append(ids[names[0]][0]); continue
            I.append(add(x))
        ids[k]=I; p.seg[k]=np.array(I); p.par[k]=s/L
    F=[];tag=[];rowline={}; p.rows={}
    for b,(r,dr) in bands.items():
        i=names.index(b); A=ids[b]; m=len(A)-1; prv,nxt=ids[names[i-1]],ids[names[(i+1)%n]]; rows=[A]; X=np.array([pts[j] for j in A]); t=np.gradient(X,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); nr=np.c_[-t[:,1],t[:,0]]
        for j in range(1,r+1):
            row=[prv[-1-j]]; e0=np.array(pts[prv[-1-j]])-X[0]-nr[0]*j*dr; e1=np.array(pts[nxt[j]])-X[-1]-nr[-1]*j*dr
            for c in range(1,m): f=c/m; fall=np.exp(-c/3); fal2=np.exp(-(m-c)/3); row.append(add(X[c]+nr[c]*j*dr+e0*fall+e1*fal2))
            row.append(nxt[j]); rows.append(row)
        for j in range(r):
            for c in range(m):
                a0,a1,b0,b1=rows[j][c],rows[j][c+1],rows[j+1][c],rows[j+1][c+1]
                if (c+j)%2: F+=[(a0,a1,b1),(a0,b1,b0)]
                else: F+=[(a0,a1,b0),(a1,b1,b0)]
                tag+=[b,b]
        rowline[b]=rows[-1]; p.rows[b]=np.array(rows)
    ring=[]
    for i,k in enumerate(names):
        I=ids[k]; prv,nxt=names[i-1],names[(i+1)%n]
        if k in bands: ring+=rowline[k][:-1]; continue
        a=bands[prv][0] if prv in bands else 0; b=bands[nxt][0] if nxt in bands else 0; I=I[a:len(I)-b]; ring+=I[:-1] 
    ring=[r for j,r in enumerate(ring) if r!=ring[j-1]]; R=np.array([pts[i] for i in ring]); path=Path(R); lo,hi=R.min(0),R.max(0)
    gx=np.arange(lo[0]-h,hi[0]+h,h); gy=np.arange(lo[1]-h,hi[1]+h,h*.8660254); G=np.stack(np.meshgrid(gx,gy,indexing='ij'),-1); G[:,1::2,0]+=h/2; cx=(lo[0]+hi[0])/2; G=G.reshape(-1,2); G=G[path.contains_points(G)]
    dn=np.vstack([R+(np.roll(R,-1,0)-R)*f for f in(0,.25,.5,.75)]); G=G[cKDTree(dn).query(G)[0]>.62*h]; nR=len(R)
    for it in range(14):
        Q=np.vstack([R,G]); D=Delaunay(Q).simplices; D=D[path.contains_points(Q[D].mean(1))]
        if it==13: break
        e=np.vstack([D[:,[0,1]],D[:,[1,2]],D[:,[2,0]]]); S=np.zeros_like(Q);c=np.zeros(len(Q)); 
        for a,b in((0,1),(1,0)): np.add.at(S,e[:,a],Q[e[:,b]]); np.add.at(c,e[:,a],1)
        G=G+.8*(S[nR:]/c[nR:,None]-G)
    e1=Q[D[:,1]]-Q[D[:,0]];e2=Q[D[:,2]]-Q[D[:,0]]; cr=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; D=D[np.abs(cr)>1e-9]; cr=cr[np.abs(cr)>1e-9]; D[cr<0]=D[cr<0][:,::-1]
    base=len(pts); mp=np.r_[np.array(ring),base+np.arange(len(G))]; p.P=np.vstack([np.array(pts),G]); F=np.array(F,int).reshape(-1,3); p.F=np.vstack([F,mp[D]]); p.tag=np.array(tag+['main']*len(D)); p.bands=bands; return p
