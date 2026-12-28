'use strict';
// The hinge of a moving part becomes the spine of its passenger.
// Axis and origin are in book space. The contact maps stay in net space.
const {rad,X,F,add,sub,mul,dot,cross,length,unit,rect,plane,offset,finish}=require('./geometry');
const turn=([,y,z])=>[0,-z,y],neg=a=>mul(a,-1),tab=5;
const {sin,cos,sqrt}=Math;
function must(n,ok,why){if(!ok)throw Error('Line '+n.line+' · '+n.id+' · '+why);}
function frame(n,p){
  p.frames??=new Map();
  if(p.frames.has(n))return p.frames.get(n);
  let O=[0,0,0],A=F,B=p.R;
  if(n.parent){
    const f=frame(n.parent,p);
    if(n.port==='fore'){O=f.L;A=f.A;B=f.N;}
    if(n.port==='aft'){O=f.H;A=f.D;B=f.B;}
    if(n.port==='inside'){O=f.P;A=neg(f.D);B=neg(f.N);}
  }
  const delta=Math.atan2(Math.max(0,dot(turn(A),B)),dot(A,B));
  const c=cos(delta/2),s=sin(delta/2),e=add(mul(A,c),mul(turn(A),s));
  const f={O,A,B,delta,e};
  if(n.type==='ridge'){
    const {a,b,l,r,reach}=n,L=add(O,mul(A,a)),H=add(O,mul(B,b));
    let P;
    if(delta<1e-10)P=add(O,mul(A,reach));
    else if(a===b)P=add(O,mul(e,a*c+sqrt(l*l-(a*s)**2)));
    else{
      // Intersection of the two rigid link circles, with a stable height at closure.
      const u=unit(sub(H,L)),d=length(sub(H,L)),t=(l*l-r*r+d*d)/(2*d);
      P=sub(add(L,mul(u,t)),mul(turn(u),s*sqrt(a*b*((l+r)**2-d*d))/d));
    }
    const N=unit(sub(P,L)),D=unit(sub(P,H));
    must(n,dot(turn(A),D)>=-1e-8&&dot(turn(N),B)>=-1e-8,'Ridge folds through its support.');
    Object.assign(f,{L,H,P,N,D});
  }else{
    const axis=mul(X,n.sign),a=n.alpha*rad,b=n.beta*rad;
    const V=add(mul(axis,cos(a)),mul(A,sin(a))),W=add(mul(axis,cos(b)),mul(B,sin(b)));
    const i=cos(n.lambda*rad-a),j=cos(n.lambda*rad-b);
    let U;
    if(a===b){
      const g=Math.atan2(sin(a)*c,cos(a))+Math.acos(i/Math.hypot(cos(a),sin(a)*c));
      U=add(mul(axis,cos(g)),mul(e,sin(g)));
    }else if(delta<1e-10)U=add(mul(axis,cos(n.lambda*rad)),mul(A,sin(n.lambda*rad)));
    else{
      // Two small circles on the sphere. Factoring the Gram determinant
      // keeps the signed solution stable for very small openings.
      const w=dot(V,W),d=1-w*w,base=add(mul(V,(i-w*j)/d),mul(W,(j-w*i)/d));
      const h=2*sin(a)*sin(b)*s*s*(w-cos(2*n.lambda*rad-a-b))/d;
      must(n,h>=-1e-9,'Plume cannot reach both anchor rays.');
      U=add(base,mul(unit(cross(V,W)),-n.sign*sqrt(Math.max(0,h))));
    }
    must(n,dot(turn(A),U)>=-1e-7&&dot(turn(U),B)>=-1e-7,'Feather passes through its mount.');
    Object.assign(f,{V,W,U});
  }
  p.frames.set(n,f);return f;
}
function sides(n,m){
  if(n.mount==='book')return [{id:'front',size:m.depth,map:(x,t)=>[x,t]},{id:'rear',size:m.depth,map:(x,t)=>[x,-t]}];
  const w=n.parent,{l,r,a,b}=w;
  const rest=(s,k)=>({...s,size:s.size-k,map:(x,t)=>s.map(x,t+k)});
  if(n.port==='fore')return [rest(w.sides[0],a),{id:w.id+'f',size:l,map:(x,t)=>[x,-t]}];
  if(n.port==='aft')return [{id:w.id+'r',size:r,map:(x,t)=>[x,-l-r+t]},rest(w.sides[1],b)];
  return [{id:w.id+'r',back:true,size:r,map:(x,t)=>[x,-l-t]},
    {id:w.id+'f',back:true,size:l,map:(x,t)=>[x,-l+t]}];
}
function pad(m,n,i,id,coords){
  const s=n.sides[i],on=s.id,back=!!s.back;
  const support=m.parts.find(p=>p.faces.some(f=>f.id===on));
  const lo=support.id==='BASE'?0:support.x,hi=lo+(support.id==='BASE'?m.width:support.width);
  for(const [x,t] of coords){
    must(n,t>=1&&t<=s.size-1,'Tab '+id+' runs off '+on+'. Shorten or move it inboard.');
    must(n,x>=lo+1&&x<=hi-1,'Tab '+id+' misses the width of '+on+'.');
  }
  const center=[0,1].map(i=>coords.reduce((a,v)=>a+v[i],0)/coords.length);
  m.pads.push({id,on,back,center,owner:n.id,poly:coords.map(c=>s.map(...c))});
}
function ridge(n,m){
  const {x,width:w,id,a,b,reach}=n;
  must(n,w>=16&&x>=3&&x+w<=m.width-3,'Use a ridge at least 16 mm wide with 3 mm edge relief.');
  must(n,reach>=a+b+3,'Use a reach at least 3 mm greater than both offsets added together.');
  if(n.port==='inside')must(n,reach<=Math.min(...n.sides.map(s=>s.size))-2,'Reduce the inverted reach to stay inside the roof.');
  const l=n.l=reach-a,r=n.r=reach-b,k=l+r;
  pad(m,n,0,id+'a',rect(x,a,w,tab));pad(m,n,1,id+'b',rect(x,b,w,tab));
  return [
    {id:id+'a',kind:'tab',poly:rect(x,0,w,tab),at:p=>{const f=frame(n,p);return plane(f.L,X,f.A);}},
    {id:id+'f',kind:'slope',poly:rect(x,-l,w,l),at:p=>{const f=frame(n,p);return plane(f.L,X,neg(f.N));}},
    {id:id+'r',kind:'slope',poly:rect(x,-k,w,r),at:p=>{const f=frame(n,p);return plane(add(f.H,mul(f.D,k)),X,f.D);}},
    {id:id+'b',kind:'tab',poly:rect(x,-k-tab,w,tab),at:p=>{const f=frame(n,p);return plane(sub(f.H,mul(f.B,k)),X,neg(f.B));}}
  ];
}
function plume(n,m){
  const {id,x,direction,lambda,ray,ridge}=n;
  must(n,['right','left'].includes(direction),'Use left or right.');
  must(n,lambda>=n.alpha+n.beta+6,'Use λ at least 6° beyond the sum of the anchor angles.');
  must(n,n.alpha===n.beta||Math.abs(n.alpha-n.beta)>=2,'Separate unequal angles by at least 2°.');
  if(n.parent)must(n,x>=n.parent.x+1&&x<=n.parent.x+n.parent.width-1,'Place the root on the carrier width.');
  const sign=n.sign=direction==='right'?1:-1,faces=[];
  for(const i of [0,1]){
    const h=id+(i?'b':'a'),k=sign*(i?-1:1),a=(i?n.beta:n.alpha)*rad,g=lambda*rad-a;
    const b=[cos(g),k*sin(g)],d=[-sin(g),k*cos(g)],O=[0,0],T=[ridge,0],E=offset(O,b,ray);
    const start=Math.ceil((n.port==='fore'&&!i||n.port==='aft'&&i?6.5:2.5)/sin(a));
    must(n,ray-start>=10,'Give the glue strip at least 8 mm of length.');
    const P=offset(O,b,start),Q=offset(O,b,ray-2);
    const edge=Array.from({length:9},(_,j)=>{
      const t=(j+1)/10,c=1.52*t*(1-t);
      return offset([(c+(1-t)**2)*ridge,0],E,c+t*t);
    });
    const poly=[O,T,...edge,E,Q,P],strip=[P,Q,offset(Q,d,tab),offset(P,d,tab)];
    const transform=(p,isTab)=>{
      const f=frame(n,p),V=i?f.W:f.V,origin=add(f.O,mul(X,x));
      if(!isTab)return plane(origin,f.U,mul(sub(V,mul(f.U,cos(g))),k/sin(g)));
      const tangent=sub(mul(i?f.B:f.A,cos(a)),mul(X,sign*sin(a)));
      return plane(origin,sub(mul(V,cos(g)),mul(tangent,sin(g))),mul(add(mul(V,sin(g)),mul(tangent,cos(g))),k));
    };
    faces.push({id:h,kind:'feather',poly,at:p=>transform(p,false)},
      {id:h+'t',kind:'vtab',poly:strip,at:p=>transform(p,true)});
    pad(m,n,i,h+'t',[[start,0],[ray-2,0],[ray-2,tab],[start,tab]].map(([u,v])=>
      [x+sign*(u*cos(a)-v*sin(a)),u*sin(a)+v*cos(a)]));
  }
  return faces;
}
// Open-sided notches leave at least 2 mm beyond pads and a 9 mm web.
function reveal(m){
  for(const part of m.parts){
    if(part.type!=='ridge'||!m.nodes.some(n=>n.parent?.id===part.id&&n.port==='inside'))continue;
    for(const f of part.faces.filter(f=>f.kind==='slope')){
      const {x,y,w,h}=f.box,along=t=>f.id.endsWith('r')?y+h-t:y+t;
      const ends=m.pads.filter(p=>p.on===f.id).map(p=>p.poly.map(pos=>Math.abs(pos[1]-along(0))));
      let lo=4,hi=h-4;
      for(const points of ends){
        if(Math.min(...points)<h/2)lo=Math.max(lo,Math.max(...points)+2);
        else hi=Math.min(hi,Math.min(...points)-2);
      }
      if(hi-lo<10)continue;
      const d=(w-Math.max(9,.24*w))/2;
      const side=(a,k)=>[[a,along(0)],[a,along(lo)],[a+k*d,along(lo+3)],[a+k*d,along(hi-3)],[a,along(hi)],[a,along(h)]];
      f.poly=[...side(x,1),...side(x+w,-1).reverse()];
    }
    finish(part);
  }
}
function attach(m){
  must(m.nodes[0],m.nodes.length<=12,'Use at most 12 moving pieces.');
  const seen=new Map();
  for(const n of m.nodes){
    if(n.mount!=='book'){
      const match=/^([A-Z][A-Z0-9]{0,2})\.(fore|aft|inside)$/.exec(n.mount);
      const parent=match&&seen.get(match[1]);
      must(n,parent?.type==='ridge','Mount on book or on an earlier ridge, e.g. A.fore, A.aft or A.inside.');
      n.parent=parent;n.port=match[2];
      must(n,parent.port!=='inside','An inverted ridge must be terminal.');
    }
    n.sides=sides(n,m);
    const faces=n.type==='ridge'?ridge(n,m):plume(n,m);
    const part=finish({...n,faces});
    must(n,part.folds.length===3,'Incomplete fold graph.');
    m.parts.push(part);seen.set(n.id,n);
  }
  reveal(m);m.faces=m.parts.flatMap(p=>p.faces);
}
// Clip convex faces against each other's planes. For coplanar contacts,
// use edge separating axes. Shared crease and point contacts are legal.
const eps=1e-7;
function distances(a,b){return a.xyz.map(p=>dot(sub(p,b.xyz[0]),b.normal));}
function coplanar(a,b){
  for(const f of [a,b])for(let i=0;i<f.xyz.length;i++){
    const axis=unit(cross(f.normal,sub(f.xyz[i],f.xyz.at(i-1))));
    const p=a.xyz.map(v=>dot(v,axis)),q=b.xyz.map(v=>dot(v,axis));
    if(Math.max(...p)<=Math.min(...q)+eps||Math.max(...q)<=Math.min(...p)+eps)return false;
  }
  return true;
}
function interval(f,ds,axis){
  const xs=[];
  for(let i=0;i<ds.length;i++){
    const a=f.xyz.at(i-1),b=f.xyz[i],u=ds.at(i-1),v=ds[i];
    if(Math.abs(v)<eps)xs.push(dot(b,axis));
    if(u*v<0)xs.push(dot(add(a,mul(sub(b,a),u/(u-v))),axis));
  }
  return [Math.min(...xs),Math.max(...xs)];
}
function penetrates(a,b){
  const u=distances(a,b),v=distances(b,a);
  if(u.every(d=>Math.abs(d)<eps)&&v.every(d=>Math.abs(d)<eps))return coplanar(a,b);
  if(Math.min(...u)>=-eps||Math.max(...u)<=eps||Math.min(...v)>=-eps||Math.max(...v)<=eps)return false;
  const axis=unit(cross(a.normal,b.normal)),i=interval(a,u,axis),j=interval(b,v,axis);
  return Math.min(i[1],j[1])-Math.max(i[0],j[0])>eps;
}
function intersections(m,solved,deg){
  const all=solved.slice(2);
  for(let i=0;i<all.length;i++){
    let f=all[i];
    if(f.kind==='slope'&&f.xyz.length>4){
      const {x,y,w,h}=f.box;
      f=all[i]={...f,xyz:rect(x,y,w,h).map(v=>f.at(...v))};
    }
    f.normal=cross(f.u,f.v);
    f.range=[0,1,2].map(k=>{const p=f.xyz.map(v=>v[k]);return [Math.min(...p),Math.max(...p)];});
    for(let j=0;j<i;j++){
      const g=all[j];
      if(f.part===g.part||f.range.some(([l,h],k)=>l>g.range[k][1]+eps||h<g.range[k][0]-eps))continue;
      if(m.pads.some(p=>(p.id===f.id&&p.on===g.id)||(p.id===g.id&&p.on===f.id)))continue;
      if(penetrates(f,g))throw Error('Collision between '+f.id+' and '+g.id+' at '+Number(deg.toFixed(2))+'°. Move their anchors apart.');
    }
  }
}
module.exports={attach,frame,intersections};
