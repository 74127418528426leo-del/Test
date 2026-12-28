'use strict';
const {solve,unit}=require('./engine');
// Sample each channel independently. Ignore names, phase origin of the ruler,
// amplitude, reflection, copies, and reordering of outputs. A changed driver
// curve is useful evidence to inspect, never a certificate of invention.
function traces(c){
  const rows=Array.from({length:181},(_,i)=>solve(c,i).values);
  return c.outputs.map((o,i)=>{
    const x=rows.map(r=>r[i]-rows[0][i]);
    const span=Math.max(...x)-Math.min(...x);
    return {label:o.label,unit:unit(o),span,y:x.map(v=>span<1e-7?0:v/span)};
  });
}
function compare(c,history){
  const library=history.flatMap(h=>traces(h).map(t=>({...t,id:h.id})));
  return traces(c).map(t=>{
    let closest=null;
    for(const p of library){
      const rms=s=>Math.sqrt(p.y.reduce((sum,v,i)=>sum+(v-s*t.y[i])**2,0)/p.y.length);
      const d=Math.min(rms(1),rms(-1));
      if(!closest||d<closest.rms-1e-10)closest={id:p.id,label:p.label,unit:p.unit,rms:d};
    }
    return {label:t.label,unit:t.unit,span:t.span,closest};
  });
}
// Hash a canonical picture of all moving material, excluding descriptions,
// output choices, the alternate control and parameter/node names.
function signature(c){
  const sort=arr=>arr.map(x=>JSON.stringify(x)).sort();
  const {width,depth,spine,deck,window}=c.book,{paper,guide,friction,jointRelief}=c.stock;
  const rails=sort(c.nodes.filter(n=>n.op==='slide').map(n=>[n.track,n.lane,n.width]));
  const rows=Array.from({length:181},(_,i)=>sort(solve(c,i).bars.map(b=>[
    b.lane,b.width,...sort([b.p,b.q].map(p=>p.map(x=>+x.toFixed(5))))])));
  return JSON.stringify([width,depth,spine,deck,window,paper,guide,friction,jointRelief,rails,rows]);
}
module.exports={compare,signature};
