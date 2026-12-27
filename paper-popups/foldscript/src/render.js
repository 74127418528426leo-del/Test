'use strict';
// Canvas-independent orthographic rasterizer. The same depth test, shadow
// pass, texture sampling, paper backs and fold branch run in Node and on phone.
const {pose,rad,dot,mul,cross,sub,add,bounds}=require('./geometry');
const {texture}=require('./art');
async function textures(m,decode,ppm=6){
  const result={};
  for(const part of m.parts)for(const f of part.faces){
    const t=await decode(texture(m,part,f),Math.ceil(f.box.w*ppm),Math.ceil(f.box.h*ppm));
    result[f.id]=t;
  }
  return result;
}
function axes(yaw,pitch){
  const a=yaw*rad,b=pitch*rad,s=Math.sin(a),c=Math.cos(a),u=Math.sin(b),v=Math.cos(b);
  return [[c,-s,0],[s*u,c*u,-v],[s*v,c*v,u]];
}
function camera(faces,frame,w,h,zoom,center=null,scale=null){
  const points=faces.flatMap(f=>f.xyz);
  const flat=points.map(p=>frame.map(v=>dot(v,p)));
  const b=bounds(flat);
  const k=scale||zoom*Math.min(w/(b.w||1),h/(b.h||1));
  const cx=w/2-k*(center?dot(frame[0],center):b.x+b.w/2);
  const cy=h/2-k*(center?dot(frame[1],center):b.y+b.h/2);
  return {k,frame,project:q=>[cx+k*dot(frame[0],q),cy+k*dot(frame[1],q),dot(frame[2],q)]};
}
const light=axes(-36,57);
function prepare(m,tex,angle,opt={}){
  const faces=pose(m,angle);
  // In the closed stack the two outer covers occlude every internal face.
  return faces.filter(f=>angle>1e-5||f.part==='BASE').map(f=>{
    const paper=tex[f.id];
    const normal=cross(f.u,f.v);
    const layer=f.kind==='rear'?0:f.kind==='front'?1:2;
    return {...f,paper,normal,layer};
  });
}
function pass(faces,cam,w,h,rgba,shadow,options){
  const zbuf=new Float32Array(w*h).fill(-1e6);
  const view=cam.frame[2],ground=!!rgba&&options.floor;
  const sCam=shadow&&shadow.cam;
  const tap=shadow?.w;
  if(rgba){
    if(ground){
      for(let i=0,k=0;i<h;i++){
        const v=247-13*i/h;
        for(let j=0;j<w;j++,k+=4){
          const n=Math.imul(1234567,k+89123)>>>26;
          const c=v+(n-32)*.041;
          rgba[k]=c-4;rgba[k+1]=c-2;rgba[k+2]=c+4;rgba[k+3]=255;
        }
      }
    }else rgba.fill(0);
  }
  const shade=!!rgba&&shadow;
  const show=options.inspect;
  for(const f of faces){
    const map=cam.project,o=map(f.o);
    const faceDot=dot(f.normal,view);
    const planeNormal=faceDot<0?mul(f.normal,-1):f.normal;
    const lit=.81+.23*Math.max(0,dot(planeNormal,light[2]));
    const back=faceDot<0;
    const {x,y,w:uw,h:vh}=f.box;
    const {data,width:tw,height:th}=f.paper;
    const A=sub(map(add(f.o,f.u)),o),B=sub(map(add(f.o,f.v)),o);
    const det=A[0]*B[1]-B[0]*A[1];
    if(Math.abs(det)<1e-7)continue;
    const p=map(f.at(x,y)),b=bounds(f.xyz.map(map));
    const x1=Math.max(0,Math.floor(b.x)),x2=Math.min(w,Math.ceil(b.x+b.w));
    const y1=Math.max(0,Math.floor(b.y)),y2=Math.min(h,Math.ceil(b.y+b.h));
    const du=B[1]/det,dv=-A[1]/det;
    const glue=['foot','tab','vtab'].includes(f.kind);
    const bias=(glue?(back?-.012:.012):0)+(options.closed?(back?.01:-.01):0);
    const shadowOrigin=shade?sCam.project(f.at(x,y)):null;
    const sa=shade?sub(sCam.project(add(f.o,f.u)),sCam.project(f.o)):null;
    const sb=shade?sub(sCam.project(add(f.o,f.v)),sCam.project(f.o)):null;
    const ink=show&&['leg','bridge','tab','vtab','foot'].includes(f.kind);
    const fac=tw/uw,fb=th/vh;
    for(let j=y1;j<y2;j++){
      const dx=x1+.5-p[0],dy=j+.5-p[1];
      let u=dx*du-dy*B[0]/det,v=dx*dv+dy*A[0]/det;
      for(let i=x1,k=j*w+x1;i<x2;i++,k++,u+=du,v+=dv){
        if(u<0||v<0||u>=uw||v>=vh)continue;
        const z=p[2]+A[2]*u+B[2]*v+bias;
        if(z<zbuf[k])continue;
        const tx=u*fac,ty=v*fb;
        const a=4*((ty|0)*tw+(tx|0));
        if(data[a+3]<110)continue;
        zbuf[k]=z;
        if(!rgba)continue;
        let intensity=lit;
        if(shade){
          const sx=(shadowOrigin[0]+sa[0]*u+sb[0]*v)|0;
          const sy=(shadowOrigin[1]+sa[1]*u+sb[1]*v)|0;
          const sz=shadowOrigin[2]+sa[2]*u+sb[2]*v+1.2;
          const l=sy*tap+sx,Z=shadow.z;
          const hits=(Z[l]>sz)+(Z[l-1]>sz)+(Z[l+1]>sz)+(Z[l-tap]>sz)+(Z[l+tap]>sz);
          intensity*=1-.065*hits;
        }
        const dest=k*4;
        const grain=((Math.imul(a+89,1597334677)>>>26)-31)*.1;
        if(ink){
          rgba[dest]=251*intensity;rgba[dest+1]=138*intensity;rgba[dest+2]=44*intensity;
        }else if(back){
          rgba[dest]=253*intensity+grain;rgba[dest+1]=246*intensity+grain;rgba[dest+2]=226*intensity+grain;
        }else{
          for(let n=0;n<3;n++)rgba[dest+n]=data[a+n]*intensity+grain;
        }
        rgba[dest+3]=255;
      }
    }
  }
  return zbuf;
}
function render(m,tex,w,h,options={}){
  const {angle=180,yaw=-20,pitch=25,zoom=1,quality=true,floor=false}=options;
  const faces=prepare(m,tex,angle);
  const cam=camera(faces,axes(yaw,pitch),w,h,.87*zoom);
  const rgba=new Uint8ClampedArray(4*w*h);
  const opts={...options,closed:angle<1e-5};
  let shadow;
  if(quality&&angle>1){
    const n=Math.max(320,Math.min(1200,Math.round(.72*w)));
    const sc=camera(faces,light,n,n,.94);
    shadow={w:n,cam:sc,z:pass(faces,sc,n,n,null,null,opts)};
  }
  const z=pass(faces,cam,w,h,rgba,shadow,opts);
  // Contact shadow for the floor and a slender exposed paper edge.
  const radius=Math.max(1,Math.round(cam.k*.44));
  const cast=!!floor&&pitch>=0;
  for(let j=radius;j<h-radius;j++)for(let i=radius,k=j*w+i;i<w-radius;i++,k++){
    if(z[k]<-1e5){
      let sh=0;
      if(z[k-w*radius]>-1e5)sh=.71;
      else if(cast&&j>radius*18){
        for(let n=1;n<=16;n++){
          const off=k-radius*(n*w+(n>>1));
          if(z[off]>-1e5){sh=.24*(1-n/17);break;}
        }
      }
      if(sh){
        const idx=4*k;
        if(!floor){rgba[idx]=130;rgba[idx+1]=112;rgba[idx+2]=104;rgba[idx+3]=sh*255;}
        else for(let u=0;u<3;u++)rgba[idx+u]*=1-sh;
      }
    }
  }
  return {width:w,height:h,data:rgba,project:cam.project,faces};
}
function motion(time){
  const t=((time%1)+1)%1, ease=x=>(1-Math.cos(Math.PI*Math.max(0,Math.min(1,x))))/2;
  return 180*ease(Math.min(t,1-t)/.39);
}
module.exports={textures,render,motion};
