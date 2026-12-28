#!/usr/bin/env node
'use strict';
// Re-run both screens in chronological order, never comparing a card
// against itself or using a future proposal as prior art.
const {audit,catalogue,baseline,summary}=require('./luna');
const {standard,report}=require('../src/originality');
function retrospective(db=audit()){
  const start=catalogue.length+3,end=catalogue.length+baseline.count;
  const rows=[];
  for(let i=start;i<end;i++){
    const e=db.entries[i],r=report(e.model,e.signature,db.archive.slice(0,i));
    rows.push({file:e.key,title:e.model.title,poses:e.model.report.poses,historicalDistance:+e.best.distance.toFixed(6),...summary(r)});
  }
  const count=f=>rows.filter(f).length;
  return {through:baseline,standard,scope:'0004–0103 in proposal order, excluding each design and every later design from its comparison set',
    totals:{records:rows.length,historicalPass:rows.length,mechanicalPass:count(r=>!r.failures.length),
      fullPass:count(r=>r.status==='motion candidate'),twoDistinctBeforeVisibility:count(r=>r.parts.filter(p=>p.distinct).length>=2),
      carried:rows.flatMap(r=>r.parts).length,distinct:rows.flatMap(r=>r.parts).filter(p=>p.distinct).length,
      newCoupling:count(r=>r.checks.newCoupling),uniqueCaptions:new Set(db.entries.slice(start,end).map(e=>e.model.text)).size,
      simulatedPoses:rows.reduce((a,r)=>a+r.poses,0),projections:rows.reduce((a,r)=>a+r.projections,0),
      passByCheck:Object.fromEntries(Object.keys(rows[0].checks).map(k=>[k,count(r=>r.checks[k])]))},rows};
}
if(require.main===module)console.log(JSON.stringify(retrospective(),null,2));
module.exports={retrospective};
