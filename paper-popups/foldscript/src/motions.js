'use strict';
// The same admission rules run on-device and in the proposal writer.
const {compile}=require('./compiler');
const {trace,compare,score}=require('./kinematics');
const {report,standard}=require('./originality');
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
function legacy(src,archive=[]){
  check(typeof src==='string'&&src.length<=2400&&!/[#<>\x00-\x09\x0b\x0c\x0e-\x1f\x7f]/.test(src),'Submit only FoldScript data without comments, markup or control codes.');
  const m=compile(src,720);
  return {model:m,...qualify(m,archive),sheets:sheets(m)};
}
function admit(src,archive){
  check(archive?.length,'A comparison archive is required.');
  const entry=legacy(src,archive),evidence=report(entry.model,entry.signature,archive);
  if(evidence.status!=='motion candidate'){
    const err=Error('Originality v3 · '+evidence.reasons.join('. ')+'.');
    err.evidence=evidence;throw err;
  }
  return {...entry,evidence};
}
const index=sources=>sources.map(src=>trace(compile(src,12)));
module.exports={index,limit,trace,compare,qualify,score,sheets,standard,legacy,admit};
