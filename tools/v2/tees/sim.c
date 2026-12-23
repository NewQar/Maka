// XPBD cloth (small steps): stretch, isometric bending, body field with friction, self-collision between particles.
#include <math.h>
#include <stdlib.h>
#include <string.h>
static inline float smp(const float*S,int sx,int sy,int sz,const float*lo,float h,const float*p,float*g){
 float a=(p[0]-lo[0])/h,b=(p[1]-lo[1])/h,c=(p[2]-lo[2])/h;if(a<0||b<0||c<0||a>=sx-1.001f||b>=sy-1.001f||c>=sz-1.001f){g[0]=g[1]=g[2]=0;return 1;}
 int i=a,j=b,k=c;a-=i;b-=j;c-=k;const float*q=S+((long)i*sy+j)*sz+k;long X=(long)sy*sz,Y=sz;
 float c00=q[0]*(1-c)+q[1]*c,c01=q[Y]*(1-c)+q[Y+1]*c,c10=q[X]*(1-c)+q[X+1]*c,c11=q[X+Y]*(1-c)+q[X+Y+1]*c;
 float d0=c00*(1-b)+c01*b,d1=c10*(1-b)+c11*b;g[0]=(d1-d0)/h;g[1]=((c01-c00)*(1-a)+(c11-c10)*a)/h;
 float e0=(q[0]*(1-b)+q[Y]*b)*(1-a)+(q[X]*(1-b)+q[X+Y]*b)*a,e1=(q[1]*(1-b)+q[Y+1]*b)*(1-a)+(q[X+1]*(1-b)+q[X+Y+1]*b)*a;g[2]=(e1-e0)/h;
 float l=sqrtf(g[0]*g[0]+g[1]*g[1]+g[2]*g[2])+1e-9f;g[0]/=l;g[1]/=l;g[2]/=l;return d0*(1-a)+d1*a;}
// rest: 3D-embedded flat coords used only to skip near neighbours (panel-aware graph distances given as exclusion list ex/exi)
int run(int n,float*x,float*v,const float*w,int ne,const int*E,const float*L,const float*ca,int nb,const int*Bq,const float*Kq,const float*cb,
 const float*S,const float*SA,const float*jt,float an0,float an1,float sh0,float sh1,const int*sd,const float*lo,float h,const float*off,float mu,const float*g,float damp,float rs,const int*exi,const int*ex,int steps,float dt,float vmax,const float*pin,float pinc){
 float*p=malloc(12*n);float dt2=dt*dt;int np=0,cap=n*24;int*pr=malloc(8*cap);
 int HS=1<<16;int*head=malloc(4*HS),*nxt=malloc(4*n);
 for(int s=0;s<steps;s++){
  float an=an0+(an1-an0)*(s+1)/steps,ca_=cosf(an),sa_=sinf(an),shr=sh0+(sh1-sh0)*(s+1)/steps;
  float dm=1-damp*dt;if(dm<0)dm=0;
  for(int i=0;i<n;i++){for(int k=0;k<3;k++){v[3*i+k]=(v[3*i+k]+(w[i]>0?g[k]*dt:0))*dm;}
   float q=sqrtf(v[3*i]*v[3*i]+v[3*i+1]*v[3*i+1]+v[3*i+2]*v[3*i+2]);if(q>vmax)for(int k=0;k<3;k++)v[3*i+k]*=vmax/q;
   for(int k=0;k<3;k++){p[3*i+k]=x[3*i+k];x[3*i+k]+=v[3*i+k]*dt;}}
  if(rs>0&&s%8==0){ // neighbour pairs
   float r=rs*1.35f+16*vmax*dt*.35f,ih=1/r;memset(head,255,4*HS);np=0;
   #define HK(a,b,c) ((unsigned)((a)*73856093^(b)*19349663^(c)*83492791)&(HS-1))
   for(int i=0;i<n;i++){int a=floorf(x[3*i]*ih),b=floorf(x[3*i+1]*ih),c=floorf(x[3*i+2]*ih);
    for(int da=-1;da<2;da++)for(int db=-1;db<2;db++)for(int dc=-1;dc<2;dc++){for(int j=head[HK(a+da,b+db,c+dc)];j>=0;j=nxt[j]){
      if((int)floorf(x[3*j]*ih)!=a+da||(int)floorf(x[3*j+1]*ih)!=b+db||(int)floorf(x[3*j+2]*ih)!=c+dc)continue;
      float d0=x[3*i]-x[3*j],d1=x[3*i+1]-x[3*j+1],d2=x[3*i+2]-x[3*j+2];if(d0*d0+d1*d1+d2*d2>r*r)continue;int bad=0;for(int k=exi[i];k<exi[i+1];k++)if(ex[k]==j){bad=1;break;}if(bad)continue;if(np<cap){pr[2*np]=i;pr[2*np+1]=j;np++;}}}
    int q=HK(a,b,c);nxt[i]=head[q];head[q]=i;}}
  for(int e=0;e<ne;e++){int i=E[2*e],j=E[2*e+1];float d0=x[3*i]-x[3*j],d1=x[3*i+1]-x[3*j+1],d2=x[3*i+2]-x[3*j+2],l=sqrtf(d0*d0+d1*d1+d2*d2)+1e-12f,C=l-L[e];
   float c=ca[e];if(C<0)c*=8; float q=C/((w[i]+w[j])+c/dt2)/l;x[3*i]-=w[i]*q*d0;x[3*i+1]-=w[i]*q*d1;x[3*i+2]-=w[i]*q*d2;x[3*j]+=w[j]*q*d0;x[3*j+1]+=w[j]*q*d1;x[3*j+2]+=w[j]*q*d2;}
  for(int b=0;b<nb;b++){const int*I=Bq+4*b;const float*K=Kq+4*b;float c[3]={0,0,0},W=0;for(int a=0;a<4;a++){W+=w[I[a]]*K[a]*K[a];for(int k=0;k<3;k++)c[k]+=K[a]*x[3*I[a]+k];}
   float q=1/(W+cb[b]/dt2);for(int a=0;a<4;a++)for(int k=0;k<3;k++)x[3*I[a]+k]-=w[I[a]]*K[a]*q*c[k];}
  if(rs>0)for(int k=0;k<np;k++){int i=pr[2*k],j=pr[2*k+1];float d0=x[3*i]-x[3*j],d1=x[3*i+1]-x[3*j+1],d2=x[3*i+2]-x[3*j+2],q=d0*d0+d1*d1+d2*d2;if(q<rs*rs){float l=sqrtf(q)+1e-9f,t=.5f*(rs-l)/l*.6f;x[3*i]+=t*d0;x[3*i+1]+=t*d1;x[3*i+2]+=t*d2;x[3*j]-=t*d0;x[3*j+1]-=t*d1;x[3*j+2]-=t*d2;}}
  if(pin)for(int i=0;i<n;i++)if(pin[4*i+3]>0){float q=pin[4*i+3]*pinc;for(int k=0;k<3;k++)x[3*i+k]+=q*(pin[4*i+k]-x[3*i+k]);}
  for(int i=0;i<n;i++){float G[3];float d=smp(S,sd[0],sd[1],sd[2],lo,h,x+3*i,G);
   { // arm: field turned about the shoulder (an = extra lift away from the body)
    int R=x[3*i]>0;const float*j=jt+(R?0:3);float c_=ca_,s_=R?sa_:-sa_,q[3],H[3],dx=x[3*i]-j[0],dy=x[3*i+1]-j[1];q[0]=j[0]+c_*dx+s_*dy;q[1]=j[1]-s_*dx+c_*dy;q[2]=x[3*i+2];
    float e=smp(SA,sd[0],sd[1],sd[2],lo,h,q,H)+shr;if(e<d){d=e;G[0]=c_*H[0]-s_*H[1];G[1]=s_*H[0]+c_*H[1];G[2]=H[2];}}
   d-=off[i];if(d<0){float m=-d;if(m>.004f)m=.004f;for(int k=0;k<3;k++)x[3*i+k]+=m*G[k];
    float t[3],tn=0;for(int k=0;k<3;k++)t[k]=x[3*i+k]-p[3*i+k];for(int k=0;k<3;k++)tn+=t[k]*G[k];float tl=0;for(int k=0;k<3;k++){t[k]-=tn*G[k];tl+=t[k]*t[k];}tl=sqrtf(tl)+1e-12f;float f=mu*(-d)/tl;if(f>1)f=1;for(int k=0;k<3;k++)x[3*i+k]-=f*t[k];}}
  for(int i=0;i<3*n;i++)v[i]=(x[i]-p[i])/dt;
 }
 free(p);free(pr);free(head);free(nxt);return np;}
