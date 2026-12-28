'use strict';
const {state,dot,sub,add,mul,length}=require('./geometry');
const {frame}=require('./coupled');
// Compare tip displacement and changes in orientation in the book bisector
// frame. Strip translations along the spine, scale and left/right reflection.
function sample(m,steps){
  const tracks=m.nodes.map(n=>({id:n.id,type:n.type,carried:!!n.parent,series:[],swing:0}));
  for(let i=0;i<=steps;i++){
    const p=state(m,180*i/steps),e=[0,p.c,p.s],q=[0,-p.s,p.c];
    m.nodes.forEach((n,k)=>{
      const t=tracks[k],f=frame(n,p),v=n.type==='plume';
      const tip=v?add(f.O,mul(f.U,n.ridge)):f.P;
      const bearing=v?[Math.abs(f.U[0]),dot(f.U,e),dot(f.U,q)]:
        [dot(f.N,e),dot(f.N,q),dot(f.D,e),dot(f.D,q)];
      const vec=[Math.abs(tip[0]),dot(tip,e),dot(tip,q)];
      if(!i){t.scale=length(tip);t.origin=vec;t.start=bearing;}
      const d=sub(vec,t.origin);
      t.swing=Math.max(t.swing,length(d));
      t.series.push([...mul(d,1/t.scale),...bearing.map((a,j)=>a-t.start[j])]);
    });
  }
  return tracks;
}
function compare(a,b,steps=12){
  if(a.type!==b.type)return Infinity;
  let direct=0,reverse=0;
  for(let i=1;i<=steps;i++){
    const v=a.series[i];
    const [x,y,z,h,k,r,s]=b.series[i];
    const b2=a.type==='plume'?[x,y,-z,h,k,-r]:[x,y,-z,r,-s,h,-k];
    for(let j=0;j<v.length;j++){
      const weight=j<3?1:.5;
      direct+=weight*(v[j]-b.series[i][j])**2;
      reverse+=weight*(v[j]-b2[j])**2;
    }
  }
  return Math.sqrt(Math.min(direct,reverse)/steps);
}
function score(ref,archive){
  const metrics=[];
  for(const t of ref.tracks.filter(t=>t.carried&&t.swing>=6)){
    let nearest=Infinity,match=null;
    for(const prev of archive)for(const b of prev.tracks){
      const d=compare(t,b);
      if(d<nearest){nearest=d;match=prev.title+' / '+b.id;}
    }
    metrics.push({part:t.id,match,distance:Number.isFinite(nearest)?nearest:2,swing:t.swing});
  }
  return metrics.sort((a,b)=>b.distance-a.distance||b.swing-a.swing)[0];
}
const reflect=s=>s.replace(/[af]/g,k=>k==='a'?'f':'a');
const route=n=>n.parent?route(n.parent)+n.port[0]:'';
const root=n=>n.parent?root(n.parent):n.id;
const chain=n=>n.parent?[...chain(n.parent),n.id]:[n.id];
const normalized=s=>[s,reflect(s)].sort()[0];
function area(poly){
  return Math.abs(poly.reduce((s,[x,y],i)=>s+x*poly.at(i-1)[1]-y*poly.at(i-1)[0],0))/2;
}
// A sibling pair, a series pair, and two branches which diverge higher
// up the tree are different. Renumbering nodes and flipping leaves are free.
function joint(a,b){
  let depth=0;
  while(depth<Math.min(a.path.length,b.path.length)&&a.path[depth]===b.path[depth])depth++;
  const codes=[a.code,b.code];
  return depth+'|'+[codes.slice().sort().join('+'),codes.map(reflect).sort().join('+')].sort()[0];
}
function shape(nodes){
  function forest(parent,flip){
    const strings=nodes.filter(n=>n.parent===parent).map(n=>{
      const face=n.port?.[0]||'';
      return (flip?reflect(face):face)+n.type[0]+'('+forest(n,flip)+')';
    });
    return [...new Set(strings)].sort().join(',');
  }
  return [forest(undefined,false),forest(undefined,true)].sort()[0];
}
function trace(m){
  const tracks=sample(m,12),dense=sample(m,72);
  for(const [i,t] of tracks.entries()){
    const n=m.nodes[i],code=n.type[0]+route(n);
    Object.assign(t,{dense:dense[i].series.filter((v,k)=>k%2===0),midpoints:dense[i].series.filter((v,k)=>!k||k%2===1),code,role:normalized(code),path:chain(n),root:root(n),
      area:m.faces.filter(f=>f.part===n.id&&['slope','feather'].includes(f.kind)).reduce((a,f)=>a+area(f.poly),0)});
  }
  const pairs=new Set();
  for(const [i,t] of tracks.entries())if(t.carried)
    for(const u of tracks.slice(0,i))if(u.carried&&u.root===t.root)pairs.add(joint(t,u));
  return {title:m.title,caption:m.text,tracks,shape:shape(m.nodes),pairs:[...pairs]};
}
module.exports={trace,compare,score,joint,area};
