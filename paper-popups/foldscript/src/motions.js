'use strict';
// The same admission rules run on-device and in the proposal writer.
const {compile}=require('./compiler');
const {state,dot,sub,add,mul,length}=require('./geometry');
const {frame}=require('./coupled');
const {layout,paths,pages}=require('./print');
const limit=.105;
const check=(ok,why)=>{if(!ok)throw Error(why);};
function sheets(m){
  const all=layout(m);
  check(all.flat().length===m.parts.length,'Missing piece in sheet layout.');
  for(const [i,s] of all.entries()){
    const svg=paths(m,i);
    for(const [j,{p,x,y,w,h}] of s.entries()){
      check(x>=0&&x+w<=253.001&&y>=0&&y+h<=178.001,'Pattern overflows a sheet.');
      for(const q of s.slice(0,j))check(x+w+2.99<=q.x||q.x+q.w+2.99<=x||y+h+2.99<=q.y||q.y+q.h+2.99<=y,'Parts too close on sheet.');
      const graph=new Map();
      for(const {a,b} of p.cuts){
        const [u,v]=[a,b].map(pt=>pt.map(x=>Math.round(x*1e6)).join(','));
        for(const [k,l] of [[u,v],[v,u]])graph.set(k,[...graph.get(k)||[],l]);
      }
      const seen=new Set(),queue=[graph.keys().next().value];
      while(queue.length){
        const k=queue.pop();
        if(seen.has(k))continue;
        seen.add(k);check(graph.get(k)?.length===2,'Broken perimeter on '+p.id);
        queue.push(...graph.get(k));
      }
      check(seen.size===graph.size&&p.folds.length===p.faces.length-1,'Disconnected net '+p.id);
      check(svg.includes('id="score-'+p.id+'"')&&svg.includes('id="cut-'+p.id+'"'),'Missing tool path.');
    }
  }
  for(const format of ['A4','Letter'])for(const page of pages(m,format)){
    check(page.svg.includes('25.4 mm')&&!/NaN|Infinity|undefined/.test(page.svg),'Invalid print page.');
  }
  return all.length;
}
// Compare tip displacement and changes in orientation in the book bisector
// frame. Strip translations along the spine, scale and left/right reflection.
function trace(m){
  const tracks=m.nodes.map(n=>({id:n.id,type:n.type,carried:!!n.parent,series:[],swing:0}));
  for(let i=0;i<=12;i++){
    const p=state(m,15*i),e=[0,p.c,p.s],q=[0,-p.s,p.c];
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
  return {title:m.title,tracks};
}
function compare(a,b){
  if(a.type!==b.type)return Infinity;
  let direct=0,reverse=0;
  a.series.forEach((v,i)=>{
    const [x,y,z,h,k,r,s]=b.series[i];
    const b2=a.type==='plume'?[x,y,-z,h,k,-r]:[x,y,-z,r,-s,h,-k];
    for(let j=0;j<v.length;j++){
      const weight=j<3?1:.5;
      direct+=weight*(v[j]-b.series[i][j])**2;
      reverse+=weight*(v[j]-b2[j])**2;
    }
  });
  return Math.sqrt(Math.min(direct,reverse)/12);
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
function qualify(m,archive){
  check(m.nodes.length&&m.nodes.some(n=>n.parent),'Use a ridge carrying another moving ridge or plume. Standalone mechanisms are already represented.');
  check(m.nodes.every(n=>n.parent||n.type==='ridge'),'Only a carrier ridge can start a new motion.');
  check(m.report.margin>=3-1e-7,'Allow at least 3 mm at the folded edge.');
  check(m.report.peak>=17,'Give the mechanism at least 17 mm open height.');
  const signature=trace(m),best=score(signature,archive);
  check(best,'Give a carried tip at least 6 mm of travel relative to the book bisector.');
  check(best.distance>=limit,'Repeated motion. Closest to '+best.match+' ('+best.distance.toFixed(3)+' < '+limit+'). Change the hinge route or its travel.');
  check(!archive.some(rec=>rec.title.trim().toLowerCase()===m.title.trim().toLowerCase()),'Choose an unused title.');
  return {signature,best};
}
function admit(src,archive=[]){
  check(typeof src==='string'&&src.length<=2400&&!/[#<>\x00-\x09\x0b\x0c\x0e-\x1f\x7f]/.test(src),'Submit only FoldScript data without comments, markup or control codes.');
  const m=compile(src,720);
  return {model:m,...qualify(m,archive),sheets:sheets(m)};
}
const index=sources=>sources.map(src=>trace(compile(src,12)));
module.exports={index,limit,trace,compare,qualify,score,sheets,admit};
