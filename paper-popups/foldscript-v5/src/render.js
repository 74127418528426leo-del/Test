'use strict';
// Parallel projection. Rasterize every single part, even in the closed pose.
// Board faces, fold exteriors and edges share a floating point depth buffer.
const {pose,degree,vertices,advance}=require('./model');
function render(s,atlas,{angle=180,yaw=-14,pitch=26,w=1200,h=720,zoom=1,focus=0}={}){
  const frame=pose(s,angle),a=yaw*degree,e=pitch*degree;
  const ca=Math.cos(a),sa=Math.sin(a),ce=Math.cos(e),se=Math.sin(e);
  let u=0,v=0,k=1;
  function project(x,[y,z]){
    x-=s.width/2;
    const r=x*sa+y*ca;
    return [u+k*(x*ca-y*sa),v+k*(r*se-z*ce),r*ce+z*se];
  }
  let l=Infinity,t=l,r=-l,b=-l;
  for(const p of frame.plates)for(const x of [p.x,p.x+p.w])for(const c of vertices(p)){
    const [X,Y]=project(x,c);l=Math.min(l,X);t=Math.min(t,Y);r=Math.max(r,X);b=Math.max(b,Y);
  }
  k=.9*zoom*Math.min(w/(r-l+4),h/(b-t+4));
  u=w*.5-k*((l+r)*.5+focus);v=h*.493-k*(t+b)*.5;
  const rgba=new Uint8ClampedArray(w*h*4),zbuf=new Float32Array(w*h);zbuf.fill(-Infinity);
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const i=(y*w+x)*4,c=(x/w-.46)**2+(y/h-.41)**2;
    const q=20*c+19*Math.max(se,0)*Math.exp(-3*((x-w*.5)/(k*s.width*.58))**2-3*((y-v-k*se*25)/(k*100))**2);
    rgba[i]=250-q;rgba[i+1]=247-q;rgba[i+2]=237-q;rgba[i+3]=255;
  }
  // A, B and D define a face. Each sample is mapped back into its print piece.
  function quad(A,B,D,color,uv=null,pix=null,shade=1,sign=1,blank=false,flip=false,role=''){
    const ax=A[0],ay=A[1],az=A[2],dx=B[0]-ax,dy=B[1]-ay,dz=B[2]-az,
      gx=D[0]-ax,gy=D[1]-ay,gz=D[2]-az,det=dx*gy-gx*dy;
    if(Math.abs(det)<1e-8)return;
    const x0=Math.max(0,Math.floor(ax+Math.min(0,dx)+Math.min(0,gx))),x1=Math.min(w,Math.ceil(ax+Math.max(0,dx)+Math.max(0,gx)));
    const y0=Math.max(0,Math.floor(ay+Math.min(0,dy)+Math.min(0,gy))),y1=Math.min(h,Math.ceil(ay+Math.max(0,dy)+Math.max(0,gy)));
    const da=gy/det,db=-dy/det;
    for(let y=y0;y<y1;y++){
      let m=(x0+.5-ax)*da-(y+.5-ay)*gx/det,n=(x0+.5-ax)*db+(y+.5-ay)*dx/det;
      for(let x=x0;x<x1;x++,m+=da,n+=db){
        if(m<0||m>=1||n<0||n>=1)continue;
        const idx=y*w+x,depth=az+m*dz+n*gz;if(depth<zbuf[idx]-1e-5)continue;
        let red=color[0],green=color[1],blue=color[2],f=shade;
        if(uv){
          const col=~~((flip?1-m:m)*(uv[2]-1)+.5),row=~~((sign===1?n:1-n)*(uv[3]-1)+.5);
          const j=((uv[1]+row)*atlas.width+uv[0]+col)*4;
          if(pix[j+3]<128)continue;
          if(!blank){red=pix[j];green=pix[j+1];blue=pix[j+2]}
          if(role==='inside')f*=.68+.32*Math.min(1,n*1.8);
          if(role==='fold')f*=.78+.22*Math.min(1,n*3);
        }
        zbuf[idx]=depth;const ci=idx*4;
        rgba[ci]=red*f;rgba[ci+1]=green*f;rgba[ci+2]=blue*f;
      }
    }
  }
  for(const p of frame.plates){
    const wall=p.role==='wall',cover=p.role==='leaf',fn=(x,y,z)=>project(p.x+x,advance(advance(p.p,p.u,y),p.n,z));
    for(let j=0;j<2;j++){
      const H=j*p.t;
      let uv=null,tex=null;
      if(wall){uv=(p.side&&atlas.map['back'+p.part.id])||atlas.map[p.part.id];tex=atlas.walls}
      if(cover){uv=atlas.map['leaf'+(p.side+2*j)];tex=atlas.pages}
      const light=(2*j-1)*(.32*p.n[0]+.8*p.n[1]);
      const tone=wall?[252,232,190]:p.role==='pad'?[26,74,78]:[175,130,57];
      quad(fn(0,0,H),fn(p.w,0,H),fn(0,p.length,H),tone,uv,tex,
        .92+.16*light,wall?-1:1,wall&&!j,cover&&j&&!p.side,wall?'fold':cover&&!j?'inside':'');
    }
    const edges=wall?p.part.out:[[0,0],[p.w,0],[p.w,p.length],[0,p.length]];
    for(let i=0;i<edges.length;i++){
      const [x,y]=edges[i],[X,Y]=edges[(i+1)%edges.length];
      quad(fn(x,y,0),fn(X,Y,0),fn(x,y,p.t),wall?[208,178,111]:cover?[25,58,61]:p.role==='rim'?[122,85,35]:[107,87,59]);
    }
  }
  const R=s.gap/2,pt=(x,t)=>project(x,[R*Math.cos(t),R*(1+Math.sin(t))]);
  for(let i=0;i<32;i++){
    let t=i*Math.PI/16;
    quad(pt(0,t),pt(s.width,t),pt(0,t+Math.PI/16),[195,150,64],null,null,.85+.32*Math.sin(t+.5));
  }
  return rgba;
}
module.exports={render};
