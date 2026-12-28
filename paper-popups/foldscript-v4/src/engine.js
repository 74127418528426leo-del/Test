'use strict';
// All geometry is in mm. The spine runs along x. Linkages solve in (y,z)
// and occupy a band along x. Submitted data never becomes executable code.
const rad=Math.PI/180,eps=1e-8;
const plus=(p,q)=>[p[0]+q[0],p[1]+q[1]],minus=(p,q)=>[p[0]-q[0],p[1]-q[1]],
  dot=(p,q)=>p[0]*q[0]+p[1]*q[1],scale=(p,k)=>[p[0]*k,p[1]*k],turn=p=>[-p[1],p[0]],
  norm=p=>Math.hypot(...p),distance=(p,q)=>norm(minus(p,q));
function check(ok,message){if(!ok)throw Error(message);}
function fields(o,names,where='document'){
  check(o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).sort().join('\n')===names.split(' ').sort().join('\n')&&
    Object.keys(o).every(k=>/^[a-zA-Z][a-zA-Z0-9]*$/.test(k)),where+' must contain only '+names+'.');
}
function range(v,lo,hi,label='Value'){check(Number.isFinite(v)&&v>=lo&&v<=hi,label+' must be between '+lo+' and '+hi+'.');}
function line(s,lo,hi){check(typeof s==='string'&&s.trim().length>=lo&&s.length<=hi&&!/[<>\p{C}]/u.test(s),'Use plain text of '+lo+'–'+hi+' characters.');}
function tuple(x,n){check(Array.isArray(x)&&x.length===n,'Expected '+n+' values.');}
function idOK(id){check(typeof id==='string'&&/^[a-z][a-z0-9]*(-[a-z0-9]+)*$/.test(id)&&id.length<=42,'Use a short lowercase id.');}
function validate(c){
  fields(c,'format id title hypothesis book stock parameters nodes outputs prediction control');
  check(c.format==='foldlab/1','Use foldlab/1.');idOK(c.id);line(c.title,3,48);line(c.hypothesis,28,400);
  fields(c.book,'width depth spine deck window');range(c.book.spine,0,15);range(c.book.deck,0,c.book.spine);const {width,depth}=c.book;range(width,35,220);range(depth,25,110);
  tuple(c.book.window,3);
  const [centre,gap,reach]=c.book.window;
  if(gap===0)check(centre===0&&reach===0,'Use zeroes for a solid leaf.');
  else {range(gap,2,width/3);range(centre,gap/2+6,width-gap/2-6);range(reach,1,depth-6);}
  fields(c.stock,'paper guide friction jointRelief');
  const {paper,guide,friction,jointRelief}=c.stock;
  range(paper,.08,1);range(guide,.1,3);range(friction,0,1);range(jointRelief,.25,3);
  check(c.parameters&&typeof c.parameters==='object'&&!Array.isArray(c.parameters),'Parameters must be named dimensions.');
  const seen=new Map(),used=new Set(),driven=new Set(),parents=new Set(),edges=new Set();
  const param=k=>{check(typeof k==='string'&&/^[A-Za-z][a-zA-Z0-9]{0,19}$/.test(k)&&Object.hasOwn(c.parameters,k),'Unknown parameter '+k);
    range(c.parameters[k],.1,160,k);used.add(k);};
  const ref=id=>{check(typeof id==='string'&&seen.has(id),'Expected an earlier point, got '+id);parents.add(id);};
  const band=(x,w)=>{range(w,1,80,'Band width');range(x,w/2,width-w/2,'Band centre');};
  const bond=(a,b)=>edges.add([a,b].sort().join('-'));
  check(Array.isArray(c.nodes)&&c.nodes.length>=2&&c.nodes.length<=20,'Use 2–20 ordered nodes.');
  for(const n of c.nodes){
    check(typeof n.id==='string'&&/^[A-Z][A-Z0-9]{0,4}$/.test(n.id)&&!seen.has(n.id),'Duplicate or invalid point.');
    if(n.op==='anchor'||n.op==='page'){
      fields(n,'id op at',n.id);param(n.at);range(c.parameters[n.at],.1,depth);
      if(n.op==='page')driven.add(n.id);
    }else if(n.op==='slide'){
      fields(n,'id op from length branch track lane width',n.id);ref(n.from);param(n.length);tuple(n.track,6);
      const [y,z,dy,dz,lo,hi]=n.track;[y,z,dy,dz,lo,hi].forEach(x=>range(x,-200,200));
      check(Math.abs(Math.hypot(dy,dz)-1)<eps&&hi-lo>=1,'Invalid guide axis or end stops.');
      for(const s of [lo,hi]){
        range(y+s*dy,-eps,depth+eps,'Guide end');range(z+s*dz,-eps,depth+eps,'Guide height');
      }
      check(driven.has(n.from),'A slide needs a moving input.');band(n.lane,n.width);bond(n.from,n.id);driven.add(n.id);
    }else if(n.op==='pin'){
      fields(n,'id op a b length tie branch lanes widths',n.id);ref(n.a);ref(n.b);param(n.length);param(n.tie);
      check(n.a!==n.b&&(driven.has(n.a)||driven.has(n.b)),'Use two centres, at least one driven.');
      tuple(n.lanes,2);tuple(n.widths,2);for(let i=0;i<2;i++)band(n.lanes[i],n.widths[i]);
      bond(n.a,n.id);bond(n.b,n.id);driven.add(n.id);
    }else if(n.op==='point'){
      fields(n,'id op a b fraction offset',n.id);ref(n.a);ref(n.b);
      check(edges.has([n.a,n.b].sort().join('-')),'A coupler point must lie in the frame of a rigid link.');
      range(n.fraction,-2,3);range(n.offset,-40,40);
      check(n.offset!==0||![0,1].includes(n.fraction),'Redundant coupler point.');
      driven.add(n.id);
    }else throw Error('Unsupported constraint. Record a hypothesis before extending the solver.');
    if(n.op==='slide'||n.op==='pin')check([1,-1].includes(n.branch),'Choose an assembly branch of 1 or -1.');
    seen.set(n.id,n);
  }
  check(c.nodes.some(n=>n.op==='page')&&edges.size,'A book input and driven rigid links are required.');
  check(Object.keys(c.parameters).length===used.size,'Unused parameters are not allowed.');
  check(c.control&&typeof c.control==='object'&&!Array.isArray(c.control)&&Object.keys(c.control).length>0,'Provide a changed control.');
  for(const [k,v] of Object.entries(c.control)){check(used.has(k)&&v!==c.parameters[k],'The control must change active dimensions.');range(v,.1,160);}
  check(Array.isArray(c.outputs)&&c.outputs.length>=1&&c.outputs.length<=6,'Record 1–6 outputs.');
  check(new Set(c.outputs.map(o=>o.label)).size===c.outputs.length,'Name each output separately.');
  for(const o of c.outputs){
    line(o.label,1,22);ref(o.to);
    if(o.mode==='angle'){fields(o,'label mode from to');ref(o.from);check(edges.has([o.from,o.to].sort().join('-')),'Measure across a rigid link.');}
    else{fields(o,'label mode to');check(o.mode==='position'&&seen.get(o.to).op==='slide','Position must be on a slide.');}
    check(driven.has(o.to),'Output must be driven by the book.');
  }
  check(c.nodes.every(n=>parents.has(n.id)),'Every branch must feed another constraint or a measured output.');
  const q=c.prediction;fields(q,'channel event window returnMin');
  check(Number.isInteger(q.channel)&&c.outputs[q.channel]&&['peak','trough'].includes(q.event),'Choose a peak or trough in an output.');
  tuple(q.window,2);range(q.window[0],1,178);range(q.window[1],q.window[0]+1,179);
  check(q.window[1]-q.window[0]<=45,'Prediction window must be 45 degrees or narrower.');range(q.returnMin,1,180);
  return c;
}
function solve(c,angle,params=c.parameters){
  range(angle,0,180,'Book angle');
  const u=[Math.cos(angle*rad),Math.sin(angle*rad)],points=Object.create(null),slides={},bars=[],dead=[];
  let residual=0;
  function bar(a,b,expected,lane,width){
    const p=points[a],q=points[b];
    const err=Math.abs(distance(p,q)-expected);check(err<1e-7,'Link length error on '+a+'–'+b);
    residual=Math.max(residual,err);bars.push({a,b,p,q,lane,width,length:expected,id:a+'–'+b});
  }
  const root=(h,n)=>{check(h>=-eps,n.id+' unreachable at '+angle+'°');if(h<eps)dead.push(n.id);return n.branch*Math.sqrt(Math.max(0,h));};
  for(const n of c.nodes){
    const k=n.id,L=params[n.length];
    if(n.op==='page'||n.op==='anchor'){
      range(params[n.at],.01,c.book.depth);points[k]=n.op==='page'?plus([0,c.book.spine],scale(u,params[n.at])):[params[n.at],c.book.deck];
    }else if(n.op==='slide'){
      const [y,z,dy,dz,lo,hi]=n.track,v=[dy,dz],base=[y,z],w=minus(points[n.from],base),perp=dot(w,turn(v));
      const run=root(L*L-perp*perp,n),s=dot(w,v)+run;
      check(s>=lo-eps&&s<=hi+eps,k+' hits an end stop at '+angle+'°');
      points[k]=plus(base,scale(v,s));
      slides[k]={s,margin:Math.min(s-lo,hi-s),reserve:(Math.abs(run)-c.stock.friction*Math.abs(perp))/L};
      bar(n.from,k,L,n.lane,n.width);
    }else{
      const base=points[n.a],v=minus(points[n.b],base),d=norm(v);
      check(d>eps,'Coincident centres at '+angle+'°');const e=scale(v,1/d);
      if(n.op==='point'){points[k]=plus(plus(base,scale(v,n.fraction)),scale(turn(e),n.offset));continue;}
      const l=params[n.tie],a=(d*d+(L-l)*(L+l))/(2*d);
      points[k]=plus(plus(base,scale(e,a)),scale(turn(e),root(L*L-a*a,n)));
      bar(n.a,k,L,n.lanes[0],n.widths[0]);bar(k,n.b,l,n.lanes[1],n.widths[1]);
    }
  }
  const values=c.outputs.map(o=>{
    if(o.mode==='position')return slides[o.to].s;
    const [y,z]=minus(points[o.to],points[o.from]);return Math.atan2(z,y)/rad;
  });
  return {angle,points,u,slides,bars,values,residual,dead};
}
const unit=o=>o.mode==='angle'?'°':'mm';
module.exports={validate,solve,unit,check,range,fields,line,idOK,rad,plus,minus,scale,turn,norm,dot,distance};
