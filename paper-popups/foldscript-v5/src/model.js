'use strict';
// X is along the binding. All other coordinates are measured in the YZ section.
// The hinge datum is [0,gap/2]. The closed rear inner face is at z=gap.
const add=(a,b)=>[a[0]+b[0],a[1]+b[1]],sub=(a,b)=>[a[0]-b[0],a[1]-b[1]];
const mul=(a,k)=>[a[0]*k,a[1]*k],rot=a=>[-a[1],a[0]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1];
const len=a=>Math.hypot(...a),advance=(a,d,s)=>add(a,mul(d,s)),degree=Math.PI/180;
function check(condition,why){if(!condition)throw Error(why);}
function section(s,angle){
  check(Number.isFinite(angle)&&angle>=0&&angle<=180,'Book opening outside range');
  const t=degree*angle,r=s.gap/2,o=[0,r],u=[Math.cos(t),Math.sin(t)],v=mul(rot(u),-1);
  return {o,angle,leaf:[{p:[0,0],u:[1,0],v:[0,1]},{p:advance(o,v,-r),u,v}],
    bis:[Math.cos(t/2),Math.sin(t/2)]};
}
function pose(s,angle){
  const frame=section(s,angle),plates=[],joints=Object.create(null);
  function plate(id,p,u,n,length,x,w,t,role,side,part){
    const center=advance(advance(p,u,length/2),n,t/2);
    const item={id,p,u,n,length,x,w,t,role,side,part,center,axes:[u,n],h:[length/2,t/2]};
    plates.push(item);return item;
  }
  frame.leaf.forEach(({p,u,v},side)=>plate(side?'back':'front',advance(p,u,s.start),u,mul(v,-1),s.depth,0,s.width,s.cover,'leaf',side));
  // Three edges of the book have opaque, fixed height stops on the base.
  for(const x of [0,s.width-5])plate('rim'+x,[s.start,0],[1,0],[0,1],s.depth,x,5,s.gap,'rim',0);
  for(const x of [5,s.width/2])plate('end'+x,[s.start+s.depth-4,0],[1,0],[0,1],4,x,s.width/2-5,s.gap,'rim',0);
  for(const obj of s.parts){
    const {id,x,w,L,q,parent}=obj;
    const feet=[0,1].map(side=>{
      if(parent){
        const f=joints[parent].walls[side];
        return advance(advance(f.p,f.u,q),f.n,s.paper);
      }
      const {p,u,v}=frame.leaf[side],f=advance(p,u,q);
      plate(id+'-pad'+side,advance(f,u,-s.pad),u,v,s.pad,x+(w-obj.foot)/2,obj.foot,s.mount,'pad',side,obj);
      return advance(f,v,s.mount);
    });
    const d=sub(feet[1],feet[0]),span=len(d),radicand=L*L-span*span*.25;
    check(span>1e-7&&radicand>0,'Dead or unreachable ridge '+id);
    const h=Math.sqrt(radicand),m=mul(add(...feet),.5);
    // Circle intersection on the outer side of the two moving feet.
    const tip=advance(m,rot(d),-h/span);
    const walls=feet.map((f,i)=>{
      const u=mul(sub(tip,f),1/L),n=mul(rot(u),i?1:-1);
      return plate(id+'-'+i,f,u,n,L,x,w,s.paper,'wall',i,obj);
    });
    joints[id]={feet,walls,tip,span,h};
  }
  return {...frame,plates,joints};
}
function vertices(b){
  const get=(k,f)=>advance(advance(b.p,b.u,b.length*k),b.n,b.t*f);
  return [get(0,0),get(1,0),get(1,1),get(0,1)];
}
function intersects(a,b,eps=1e-7){
  if(a.x+a.w<=b.x+eps||b.x+b.w<=a.x+eps)return false;
  const y=b.center[0]-a.center[0],z=b.center[1]-a.center[1];
  for(let i=0;i<4;i++){
    const c=i<2?a:b,d=i<2?b:a,n=c.axes[i%2];
    if(Math.abs(n[0]*y+n[1]*z)>=c.h[i%2]+Math.abs(dot(d.u,n))*d.h[0]+Math.abs(dot(d.n,n))*d.h[1]-eps)return false;
  }
  return true;
}
function pairs(plates){
  const out=[];
  for(let i=0;i<plates.length;i++)for(let j=0;j<i;j++){
    const a=plates[i],b=plates[j];
    if(a.x+a.w>b.x+1e-7&&b.x+b.w>a.x+1e-7)out.push([i,j]);
  }
  return out;
}
const api={add,sub,mul,rot,dot,len,advance,degree,check,section,pose,vertices,intersects,pairs};
if(typeof module!=='undefined')module.exports=api;
