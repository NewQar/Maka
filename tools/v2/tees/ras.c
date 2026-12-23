// tiny z-buffer rasteriser: gcc -O3 -march=native -shared -fPIC ras.c -o ras.so -lm
#include <math.h>
#include <stdlib.h>
// P: n*3 screen x,y (px), z (bigger = nearer). writes zbuf, tri id, bary
void rast(int nf,const int*F,const float*P,int W,int H,float*Z,int*T,float*B){
 for(int f=0;f<nf;f++){const float*a=P+3*F[3*f],*b=P+3*F[3*f+1],*c=P+3*F[3*f+2];float d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);if(fabsf(d)<1e-12f)continue;
 int x0=(int)floorf(fminf(a[0],fminf(b[0],c[0]))),x1=(int)ceilf(fmaxf(a[0],fmaxf(b[0],c[0]))),y0=(int)floorf(fminf(a[1],fminf(b[1],c[1]))),y1=(int)ceilf(fmaxf(a[1],fmaxf(b[1],c[1])));
 if(x0<0)x0=0;if(y0<0)y0=0;if(x1>W-1)x1=W-1;if(y1>H-1)y1=H-1;
 for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float px=x+.5f-a[0],py=y+.5f-a[1];float v=(px*(c[1]-a[1])-py*(c[0]-a[0]))/d,w=((b[0]-a[0])*py-(b[1]-a[1])*px)/d;if(v<-1e-5f||w<-1e-5f||v+w>1.00001f)continue;
  float z=a[2]+v*(b[2]-a[2])+w*(c[2]-a[2]);int i=y*W+x;if(z>Z[i]){Z[i]=z;T[i]=f;B[2*i]=v;B[2*i+1]=w;}}}}
// solid voxel parity along z for a closed mesh. O: nx*ny*nz bytes (toggled)
void parity(int nf,const int*F,const double*V,const double*lo,double h,int nx,int ny,int nz,unsigned char*O){
 for(int f=0;f<nf;f++){const double*a=V+3*F[3*f],*b=V+3*F[3*f+1],*c=V+3*F[3*f+2];double d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);if(d==0)continue;
 double mx=fmin(a[0],fmin(b[0],c[0])),Mx=fmax(a[0],fmax(b[0],c[0])),my=fmin(a[1],fmin(b[1],c[1])),My=fmax(a[1],fmax(b[1],c[1]));
 int x0=(int)ceil((mx-lo[0])/h),x1=(int)floor((Mx-lo[0])/h),y0=(int)ceil((my-lo[1])/h),y1=(int)floor((My-lo[1])/h);if(x0<0)x0=0;if(y0<0)y0=0;if(x1>nx-1)x1=nx-1;if(y1>ny-1)y1=ny-1;
 for(int x=x0;x<=x1;x++)for(int y=y0;y<=y1;y++){double px=lo[0]+x*h-a[0],py=lo[1]+y*h-a[1];double v=(px*(c[1]-a[1])-py*(c[0]-a[0]))/d,w=((b[0]-a[0])*py-(b[1]-a[1])*px)/d;if(v<0||w<0||v+w>1)continue;
  double z=a[2]+v*(b[2]-a[2])+w*(c[2]-a[2]);int k=(int)ceil((z-lo[2])/h);if(k<0)k=0;for(;k<nz;k++)O[((long)x*ny+y)*nz+k]^=1;}}}
