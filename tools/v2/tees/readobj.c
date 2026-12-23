#include <stdio.h>
#include <stdlib.h>
#include <string.h>
// readobj in.obj out: raw float64 v (n,3), vt (m,2), int32 tri (k,7: v0 v1 v2 t0 t1 t2 block); block names on stdout
int main(int c,char**a){FILE*f=fopen(a[1],"r");char p[512],L[4096];FILE*o[3];const char*x[3]={"v","t","f"};for(int i=0;i<3;i++){sprintf(p,"%s.%s",a[2],x[i]);o[i]=fopen(p,"wb");}int b=-1;
while(fgets(L,4096,f)){if(L[0]=='v'&&L[1]==' '){double d[3];char*q=L+2;for(int i=0;i<3;i++)d[i]=strtod(q,&q);fwrite(d,8,3,o[0]);}
else if(L[0]=='v'&&L[1]=='t'){double d[2];char*q=L+3;for(int i=0;i<2;i++)d[i]=strtod(q,&q);fwrite(d,8,2,o[1]);}
else if(!strncmp(L,"usemtl",6)){b++;L[strcspn(L,"\r\n")]=0;printf("%s\n",L+7);}
else if(L[0]=='f'){int v[8],t[8],n=0;char*q=L+1;while(n<8){while(*q==' ')q++;if(*q<'0')break;v[n]=strtol(q,&q,10)-1;t[n]=-1;if(*q=='/'){q++;if(*q!='/')t[n]=strtol(q,&q,10)-1;if(*q=='/'){q++;strtol(q,&q,10);}}n++;}
for(int i=2;i<n;i++){int r[7]={v[0],v[i-1],v[i],t[0],t[i-1],t[i],b};fwrite(r,4,7,o[2]);}}}
for(int i=0;i<3;i++)fclose(o[i]);return 0;}
