// Small-step XPBD cloth: stretch edges, isometric bending hinges (rest = flat pattern, optional crease), body distance field, self collision. gcc -O3 -march=native -ffast-math -shared -fPIC
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef float f;
static inline int samp(const f*S,const int*n,const f*o,f h,const f*p,f*g){
  f x=(p[0]-o[0])/h,y=(p[1]-o[1])/h,z=(p[2]-o[2])/h; int i=(int)x,j=(int)y,k=(int)z; if(x<0||y<0||z<0||i>=n[0]-1||j>=n[1]-1||k>=n[2]-1) return 0;
  x-=i;y-=j;z-=k; const f*q=S+((size_t)i*n[1]+j)*n[2]+k; size_t a=n[2],b=(size_t)n[1]*n[2];
  #define L(u,v,t) ((u)+((v)-(u))*(t))
  f c00=L(q[0],q[1],z),c01=L(q[a],q[a+1],z),c10=L(q[b],q[b+1],z),c11=L(q[b+a],q[b+a+1],z); f c0=L(c00,c01,y),c1=L(c10,c11,y); g[3]=L(c0,c1,x); g[0]=(c1-c0)/h; g[1]=L(c01-c00,c11-c10,x)/h;
  f d0=L(q[1]-q[0],q[a+1]-q[a],y),d1=L(q[b+1]-q[b],q[b+a+1]-q[b+a],y); g[2]=L(d0,d1,x)/h; return 1; }
// p,v: n*3; w inverse mass; E: ne*2, l, ea compliance; H: nh*4, hk nh*4, ha compliance, hc rest magnitude
void run(int n,f*p,f*v,const f*w,int ne,const int*E,const f*l,const f*ea,int nh,const int*H,const f*hk,const f*ha,const f*hc,
  const f*S,const int*sn,const f*so,f sh,f margin,f mu,const signed char*side,f gap,f ground,
  int steps,f dt,f grav,f damp,f sd,const int*nbS,const int*nbI,f vmax,int bodyon){
  f*q=malloc(sizeof(f)*3*n); int cap=n*24,np=0; int*pr=malloc(sizeof(int)*2*cap); int hs=1; while(hs<n*2)hs<<=1; int*head=malloc(sizeof(int)*hs),*nx=malloc(sizeof(int)*n); int*key=malloc(sizeof(int)*3*n);
  f idt2=1/(dt*dt);
  for(int s=0;s<steps;s++){
    f dk=expf(-damp*dt);
    for(int i=0;i<n;i++){ f*a=p+3*i,*b=v+3*i; q[3*i]=a[0];q[3*i+1]=a[1];q[3*i+2]=a[2]; if(w[i]==0)continue; b[1]-=grav*dt; for(int c=0;c<3;c++){b[c]*=dk; a[c]+=b[c]*dt;} }
    if(sd>0 && s%10==0){ f cs=sd*1.6f; np=0; memset(head,-1,sizeof(int)*hs);
      for(int i=0;i<n;i++){ int x=(int)floorf(p[3*i]/cs),y=(int)floorf(p[3*i+1]/cs),z=(int)floorf(p[3*i+2]/cs); key[3*i]=x;key[3*i+1]=y;key[3*i+2]=z;
        for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++)for(int c=-1;c<=1;c++){ unsigned hh=((unsigned)(x+a)*73856093u^(unsigned)(y+b)*19349663u^(unsigned)(z+c)*83492791u)&(hs-1);
          for(int j=head[hh];j>=0;j=nx[j]){ if(key[3*j]!=x+a||key[3*j+1]!=y+b||key[3*j+2]!=z+c)continue; f dx=p[3*i]-p[3*j],dy=p[3*i+1]-p[3*j+1],dz=p[3*i+2]-p[3*j+2]; if(dx*dx+dy*dy+dz*dz>cs*cs)continue;
            int bad=0; for(int t=nbS[i];t<nbS[i+1];t++) if(nbI[t]==j){bad=1;break;} if(!bad&&np<cap){pr[2*np]=i;pr[2*np+1]=j;np++;} } }
        unsigned hh=((unsigned)x*73856093u^(unsigned)y*19349663u^(unsigned)z*83492791u)&(hs-1); nx[i]=head[hh]; head[hh]=i; } }
    for(int e0=0;e0<ne;e0++){ int e=(s&1)?ne-1-e0:e0; int i=E[2*e],j=E[2*e+1]; f W=w[i]+w[j]; if(W==0)continue; f*a=p+3*i,*b=p+3*j; f d0=a[0]-b[0],d1=a[1]-b[1],d2=a[2]-b[2]; f L_=sqrtf(d0*d0+d1*d1+d2*d2)+1e-12f; f k=-(L_-l[e])/(W+ea[e]*idt2)/L_; f wi=w[i]*k,wj=w[j]*k; a[0]+=wi*d0;a[1]+=wi*d1;a[2]+=wi*d2;b[0]-=wj*d0;b[1]-=wj*d1;b[2]-=wj*d2; }
    for(int e0=0;e0<nh;e0++){ int e=(s&1)?nh-1-e0:e0; const int*h=H+4*e; const f*k=hk+4*e; f s0=0,s1=0,s2=0,W=0; for(int c=0;c<4;c++){ f*a=p+3*h[c]; s0+=k[c]*a[0];s1+=k[c]*a[1];s2+=k[c]*a[2]; W+=w[h[c]]*k[c]*k[c]; } f m=sqrtf(s0*s0+s1*s1+s2*s2); if(m<1e-9f||W==0)continue; f la=-(m-hc[e])/(W+ha[e]*idt2)/m; for(int c=0;c<4;c++){ f z=la*w[h[c]]*k[c]; f*a=p+3*h[c]; a[0]+=z*s0;a[1]+=z*s1;a[2]+=z*s2; } }
    if(sd>0) for(int e=0;e<np;e++){ int i=pr[2*e],j=pr[2*e+1]; f*a=p+3*i,*b=p+3*j; f d0=a[0]-b[0],d1=a[1]-b[1],d2=a[2]-b[2]; f r=d0*d0+d1*d1+d2*d2; if(r>=sd*sd)continue; f W=w[i]+w[j]; if(W==0)continue; r=sqrtf(r)+1e-9f; f k=.5f*(sd-r)/W/r; a[0]+=w[i]*k*d0;a[1]+=w[i]*k*d1;a[2]+=w[i]*k*d2;b[0]-=w[j]*k*d0;b[1]-=w[j]*k*d1;b[2]-=w[j]*k*d2; }
    for(int i=0;i<n;i++){ if(w[i]==0)continue; f*a=p+3*i; f g[4];
      if(side[i]>0&&a[0]<gap)a[0]=gap; if(side[i]<0&&a[0]>-gap)a[0]=-gap;
      if(a[1]<ground){a[1]=ground; a[0]=q[3*i]+(a[0]-q[3*i])*.3f; a[2]=q[3*i+2]+(a[2]-q[3*i+2])*.3f;}
      if(bodyon&&samp(S,sn,so,sh,a,g)&&g[3]<margin){ f m=sqrtf(g[0]*g[0]+g[1]*g[1]+g[2]*g[2])+1e-6f; f d=margin-g[3]; if(d>.004f)d=.004f; f n0=g[0]/m,n1=g[1]/m,n2=g[2]/m; a[0]+=d*n0;a[1]+=d*n1;a[2]+=d*n2;
        f t0=a[0]-q[3*i],t1=a[1]-q[3*i+1],t2=a[2]-q[3*i+2]; f tn=t0*n0+t1*n1+t2*n2; t0-=tn*n0;t1-=tn*n1;t2-=tn*n2; f tl=sqrtf(t0*t0+t1*t1+t2*t2)+1e-9f; f k=mu*d/tl; if(k>1)k=1; a[0]-=k*t0;a[1]-=k*t1;a[2]-=k*t2; } }
    for(int i=0;i<n;i++){ f*a=p+3*i,*b=v+3*i; f m=0; for(int c=0;c<3;c++){ b[c]=(a[c]-q[3*i+c])/dt; m+=b[c]*b[c]; } if(m>vmax*vmax){ m=vmax/sqrtf(m); for(int c=0;c<3;c++)b[c]*=m; } }
  }
  free(q);free(pr);free(head);free(nx);free(key); }
