// MAKA stitch + denim engine. gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC stitch.c -o stitch.so -lm
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned int u32;
static inline float clampf(float a,float l,float h){return a<l?l:a>h?h:a;}
static inline u32 hsh(int x,int y,int s){u32 h=x*374761393u+y*668265263u+s*2246822519u;h=(h^(h>>13))*1274126177u;h^=h>>16;h*=2654435761u;return h^(h>>15);}
static inline float rnd(int x,int y,int s){return (hsh(x,y,s)&0xffffff)/16777215.f;}
static inline float sm(float t){return t*t*(3-2*t);}
static float vn(float x,float y,int s){int i=(int)floorf(x),j=(int)floorf(y);float u=sm(x-i),v=sm(y-j);
 float a=rnd(i,j,s),b=rnd(i+1,j,s),c=rnd(i,j+1,s),d=rnd(i+1,j+1,s);return (a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v;}
static float vn1(float x,int k,int s){int i=(int)floorf(x);float u=sm(x-i);float a=rnd(i,k,s),b=rnd(i+1,k,s);return a+(b-a)*u;}
static float bil(const float*m,int w,int h,float x,float y){x=clampf(x,0,w-1.001f);y=clampf(y,0,h-1.001f);int i=(int)x,j=(int)y;float u=x-i,v=y-j;const float*p=m+j*w+i;
 return (p[0]*(1-u)+p[1]*u)*(1-v)+(p[w]*(1-u)+p[w+1]*u)*v;}

/* threads: n x 18 floats:
 0-5 quad bezier x0 y0 cx cy x1 y1 (cm)  6,7 radius start/end (cm)  8-10 rgb 0..1  11,12 z start/end (mm) 13 arch (mm)
 14 order  15 seed  16 kind 0 satin rayon,1 cotton weft,2 fringe cotton  17 sheen mult
 out: rgb (w*h*3) , z , ord (init -1), all float */
void threads(const float*T,int n,float X0,float Y0,int w,int h,float ppc,float*rgb,float*zb,float*ob){
 const float LX=-.42f,LY=-.58f,LZ=.70f; float HX=LX,HY=LY,HZ=LZ+1;{float m=1/sqrtf(HX*HX+HY*HY+HZ*HZ);HX*=m;HY*=m;HZ*=m;}
 const float xm=X0+w/ppc,ym=Y0+h/ppc;
 for(int k=0;k<n;k++){const float*t=T+k*18;
  float rm=fmaxf(t[6],t[7]); 
  float x_0=fminf(t[0],fminf(t[2],t[4]))-rm,x_1=fmaxf(t[0],fmaxf(t[2],t[4]))+rm,y_0=fminf(t[1],fminf(t[3],t[5]))-rm,y_1=fmaxf(t[1],fmaxf(t[3],t[5]))+rm;
  if(x_1<X0||x_0>xm||y_1<Y0||y_0>ym)continue;
  float len=hypotf(t[2]-t[0],t[3]-t[1])+hypotf(t[4]-t[2],t[5]-t[3]); if(len<1e-4f)continue;
  float dev=hypotf(t[0]-2*t[2]+t[4],t[1]-2*t[3]+t[5]); int ns=1+(int)(sqrtf(dev/.0045f)); if(ns>40)ns=40;
  float px=t[0],py=t[1]; int kind=(int)t[16]; float seed=t[15]*6.283f; float twp=kind==0?.075f:.11f, twa=kind==0?.06f:.13f;
  for(int s=0;s<ns;s++){float a0=(float)s/ns,a1=(float)(s+1)/ns,b=1-a1; float qx=b*b*t[0]+2*b*a1*t[2]+a1*a1*t[4],qy=b*b*t[1]+2*b*a1*t[3]+a1*a1*t[5];
   float dx=qx-px,dy=qy-py,sl=sqrtf(dx*dx+dy*dy)+1e-9f,tx=dx/sl,ty=dy/sl;
   int i0=(int)floorf((fminf(px,qx)-rm-X0)*ppc),i1=(int)ceilf((fmaxf(px,qx)+rm-X0)*ppc),j0=(int)floorf((fminf(py,qy)-rm-Y0)*ppc),j1=(int)ceilf((fmaxf(py,qy)+rm-Y0)*ppc);
   if(i0<0)i0=0;if(j0<0)j0=0;if(i1>w)i1=w;if(j1>h)j1=h;
   for(int j=j0;j<j1;j++)for(int i=i0;i<i1;i++){float x=X0+(i+.5f)/ppc-px,y=Y0+(j+.5f)/ppc-py; float l=(x*tx+y*ty); 
     float lo=0,hi=sl; float e=0; if(l<lo){if(s)continue;e=l;l=0;} else if(l>hi){if(s<ns-1){ if(l>hi+.004f)continue; l=hi;}else{e=l-hi;l=hi;}}
     float a=a0+(a1-a0)*l/sl; float r=t[6]+(t[7]-t[6])*a; float d=-x*ty+y*tx; float dd=sqrtf(d*d+e*e); if(dd>=r)continue;
     float c=d/r,q=1-(dd/r)*(dd/r); q=sqrtf(q);
     float z=t[11]+(t[12]-t[11])*a+t[13]*4*a*(1-a)+r*10*q; int o=j*w+i; float key=t[14]*1000+z; if(key<=ob[o])continue;
     // shading
     float sz=((t[12]-t[11])+t[13]*4*(1-2*a))/(len*10); float m=1/sqrtf(1+sz*sz); float Tx=tx*m,Ty=ty*m,Tz=sz*m;
     float nx=-ty*c,ny=tx*c,nz=q; // approx normal, tilt by slope
     nx-=Tz*tx*.8f; ny-=Tz*ty*.8f; float nm=1/sqrtf(nx*nx+ny*ny+nz*nz+1e-6f); float df=(nx*LX+ny*LY+nz*LZ)*nm; if(df<0)df=0;
     float th=Tx*HX+Ty*HY+Tz*HZ; float sp=1-th*th; sp*=sp;sp*=sp; float sp2=sp*sp;sp2*=sp2; 
     float tl=Tx*LX+Ty*LY+Tz*LZ; float kd=sqrtf(fmaxf(0,1-tl*tl));
     float along=a*len; float tw=sinf(6.283f*(along/twp+c*.32f)+seed);
     float sh; if(kind==0) sh=(.50f+.50f*q)*(.52f+.34f*kd+.26f*df)*(1+twa*tw); else sh=(kind==1?(.62f+.38f*q)*(.90f+.24f*df):(.55f+.45f*q)*(.76f+.36f*df))*(1+twa*.7f*tw);
     float hl=t[17]*(.10f*sp+.26f*sp2)*(.35f+.65f*q);
     float*p=rgb+o*3; for(int v=0;v<3;v++){float cc=t[8+v]; float f=cc*sh; f+=hl*(.35f+.65f*cc); p[v]=clampf(f,0,1);} 
     zb[o]=z+.02f*tw*q; ob[o]=key;}
   px=qx;py=qy;}}
}

/* denim. ramp: 5 stops rgb (0 = undyed .. 1 = full indigo). fade,dye maps mw*mh at mp px/cm (origin sheet 0,0) */
void denim(float X0,float Y0,int w,int h,float ppc,const float*fade,int mw,int mh,float mp,const float*ramp,const float*P,float*rgb,float*zb){
 const float pw=P[0],pf=P[1],crownw=P[2],jit=P[3],weftd=P[4],speck=P[5]; const int seed=(int)P[6]; const int per=(int)P[7];
#pragma omp parallel for schedule(dynamic,16)
 for(int j=0;j<h;j++)for(int i=0;i<w;i++){float x=X0+(i+.5f)/ppc,y=Y0+(j+.5f)/ppc; float F=bil(fade,mw,mh,x*mp-.5f,y*mp-.5f);
  float gx=x,gy=y; if(per){} 
  float wx,wy; if(per){wx=gx+.010f*sinf(6.2831853f*(gy/per*7+vn(0,0,1)));wy=gy+.012f*sinf(6.2831853f*(gx/per*5));}
  else {wx=gx+.030f*(vn(gx*.8f,gy*.35f,seed)-.5f)+.010f*(vn(gx*3,gy*5,seed+1)-.5f);wy=gy+.045f*(vn(gx*.3f,gy*.8f,seed+2)-.5f)+.012f*(vn(gx*4,gy*4,seed+3)-.5f);}
  float ux=wx/pw,uy=wy/pf; int iw=(int)floorf(ux),jf=(int)floorf(uy); int hi=iw,hj=jf; if(per){int nw=(int)lroundf(per/pw),nf=(int)lroundf(per/pf);hi=((iw%nw)+nw)%nw;hj=((jf%nf)+nf)%nf;}
  float wj=rnd(hi,1,seed+5),wj2=rnd(hi,2,seed+5); 
  float slub=per?sinf(6.2831853f*(gy/per*(1+(int)(wj*3))+wj2)):2*vn1(gy*.55f+wj*37,hi,seed+6)-1; float slubf=per?0:2*vn1(gx*.45f,hj,seed+7)-1;
  float cx=(ux-iw-.5f)*2,cy=(uy-jf-.5f)*2; cx/=(1.0f+.06f*slub);
  // right-hand twill 3/1: weft shows once in four, diagonal rising to the right
  float ph=uy+iw; ph-=4*floorf(ph/4); // 0..4, weft visible centre at .5
  float dg=fabsf(ph-.5f); if(dg>2)dg=4-dg; // 0 at gap centre .. 2 middle of float
  float up=clampf((dg-.42f)/.35f,0,1); up=sm(up); float flo=clampf(dg/2,0,1); float arch=sqrtf(clampf(1-(1-flo)*(1-flo),0,1));
  float cyx=sqrtf(clampf(1-cx*cx,0,1)),cyy=sqrtf(clampf(1-cy*cy,0,1));
  float zw=(.05f+.17f*arch)*(.35f+.65f*cyx),zf=.05f+.10f*cyy; float crown=arch*cyx;
  // dye left in warp
  float fib=vn(gx*90,gy*22,seed+8)-.5f; float cl=per?0:(vn(gx*9,gy*6,seed+9)-.5f);
  float d=(1-F)*(1+jit*(wj-.5f)*2+.045f*slub+.07f*cl)+fib*.13f*(1-.4f*F); d-=crownw*crown*crown*(.35f+.65f*F)*(1-.55f*F); if(rnd((int)(gx*60),(int)(gy*30),seed+10)<speck)d-=.22f;
  d=clampf(d,0,1);
  float dw=clampf(weftd*(1-.6f*F)+.05f*slubf+.08f*fib,0,1);
  float D=d*up+dw*(1-up); float zz=zw*up+zf*(1-up)+.008f*slub;
  float q=D*4;int k=(int)q;if(k>3)k=3;q-=k; float occ=up*(.60f+.40f*cyx)+(1-up)*(.60f+.22f*cyy); occ*=.90f+.12f*arch;
  float lit=1+.10f*(-cx*.6f*up); occ*=lit; 
  float*o=rgb+(size_t)(j)*w*3+i*3; for(int v=0;v<3;v++)o[v]=clampf((ramp[k*3+v]*(1-q)+ramp[k*3+3+v]*q)*occ*1.12f,0,1);
  zb[(size_t)j*w+i]=zz; }
}
