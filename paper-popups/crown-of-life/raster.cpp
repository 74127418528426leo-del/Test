#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
// Orthographic textured triangle rasterizer. All coordinates are in pixels,
// except depth, which is measured in millimetres toward the viewer.
extern "C" void raster(int mode,int W,int H,int N,const float* V,const float* UV,
 const float* SH,const float* shade,const int* ids,const int* flags,
 const uint8_t* tex,const int64_t* offsets,const int* tw,const int* th,
 float* depth,uint8_t* rgb,const float* shadow,int SW,int SHH) {
 for(int k=0;k<N;k++){
  const float* p=V+9*k; const float* uv=UV+6*k; const float* s=SH+9*k;
  float x0=p[0],y0=p[1],z0=p[2],x1=p[3],y1=p[4],z1=p[5],x2=p[6],y2=p[7],z2=p[8];
  float det=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0); if(fabs(det)<1e-7f)continue;
  float inv=1.f/det,ax=(y2-y0)*inv,ay=-(x2-x0)*inv,bx=-(y1-y0)*inv,by=(x1-x0)*inv;
  int xmin=std::max(0,(int)floorf(std::min({x0,x1,x2})));
  int xmax=std::min(W-1,(int)ceilf(std::max({x0,x1,x2})));
  int ymin=std::max(0,(int)floorf(std::min({y0,y1,y2})));
  int ymax=std::min(H-1,(int)ceilf(std::max({y0,y1,y2})));
  int id=ids[k], flag=flags[k];float lit=shade[k];
  for(int y=ymin;y<=ymax;y++)for(int x=xmin;x<=xmax;x++){
   float dx=x+.5f-x0,dy=y+.5f-y0;
   float a=ax*dx+ay*dy,b=bx*dx+by*dy,c=1-a-b;
   if(a<-.00001f||b<-.00001f||c<-.00001f)continue;
   float z=c*z0+a*z1+b*z2;int pos=y*W+x;
   if(z<=depth[pos])continue;
   float R=0,G=0,B=0;
   if(id>=0){
    float u=c*uv[0]+a*uv[2]+b*uv[4],v=c*uv[1]+a*uv[3]+b*uv[5];
    int ix=std::clamp((int)u,0,tw[id]-1),iy=std::clamp((int)v,0,th[id]-1);
    const uint8_t* t=tex+offsets[id]+4*(iy*tw[id]+ix);
    if(t[3]<120)continue;
    if(flag==1){float grain=(float)((ix*17+iy*29)%11)*.4f;R=224+grain;G=209+grain;B=170+grain;}
    else {R=t[0];G=t[1];B=t[2];}
   }else if(id==-1){R=231;G=210;B=164;}
   else {R=221;G=207;B=183;}
   depth[pos]=z;
   if(mode==0)continue;
   float sh=1;
   if(shadow && SW>0){
    float sx=c*s[0]+a*s[3]+b*s[6],sy=c*s[1]+a*s[4]+b*s[7],sz=c*s[2]+a*s[5]+b*s[8];
    int ix=(int)sx,iy=(int)sy;float hit=0;
    if(ix>1&&ix<SW-2&&iy>1&&iy<SHH-2){
     const int ox[4]={-1,1,-1,1},oy[4]={-1,-1,1,1};
     for(int q=0;q<4;q++) if(shadow[(iy+oy[q])*SW+ix+ox[q]]>sz+.48f)hit+=.25f;
     sh=1-.39f*hit;
    }
   }
   float grain=1.f;
   if(id==-2){
    float xx=(x-W*.48f)/W,yy=(y-H*.42f)/H;
    float v=std::max(.72f,1.04f-.29f*(xx*xx+yy*yy));
    unsigned h=(unsigned)(x*73856093u)^(unsigned)(y*19349663u);
    grain=v*(.989f+(h%23)*.001f);
   }
   float f=lit*sh*grain;
   rgb[pos*3+0]=(uint8_t)std::clamp(R*f,0.f,255.f);
   rgb[pos*3+1]=(uint8_t)std::clamp(G*f,0.f,255.f);
   rgb[pos*3+2]=(uint8_t)std::clamp(B*f,0.f,255.f);
  }
 }
}
