#!/usr/bin/env node
'use strict';
// Re-run both screens in chronological order, never comparing a card
// against itself or using a future proposal as prior art.
const {audit,catalogue,baseline,summary,claims}=require('./luna');
const {standard,report}=require('../src/originality');
const {compare,limit}=require('../src/motions');
function retrospective(db=audit()){
  const start=catalogue.length+3,end=catalogue.length+baseline.count;
  const rows=[];
  for(let i=start;i<end;i++){
    const e=db.entries[i],r=report(e.model,e.signature,db.archive.slice(0,i));
    const legacyCount=e.signature.tracks.filter(t=>t.carried&&t.swing>=6&&
      db.archive.slice(0,i).every(prev=>prev.tracks.every(u=>compare(t,u)>=limit))).length;
    rows.push({legacyCount,file:e.key,title:e.model.title,poses:e.model.report.poses,historicalDistance:+e.best.distance.toFixed(6),...summary(r)});
  }
  const count=f=>rows.filter(f).length;
  const group=db.entries.slice(start,end),captions=group.map(e=>e.model.text);
  const proof=claims(db.entries.slice(0,end));
  return {through:baseline,standard,scope:'0004–0103 in proposal order, excluding each design and every later design from its comparison set',
    totals:{records:rows.length,reusedCaptions:captions.filter(c=>captions.indexOf(c)!==captions.lastIndexOf(c)).length,
      oneCarried:count(r=>r.legacyCount===1),nearOldCutoff:group.filter(e=>e.best.distance>=limit&&e.best.distance<.120).length,
      newPrimitiveTypes:proof.newPrimitiveTypes.length,documentedPhysicalTrials:group.filter(e=>e.model.report.physicalTrial!=='pending').length,historicalPass:rows.length,mechanicalPass:count(r=>!r.failures.length),
      fullPass:count(r=>r.status==='motion candidate'),twoDistinctBeforeVisibility:count(r=>r.parts.filter(p=>p.distinct).length>=2),
      carried:rows.flatMap(r=>r.parts).length,distinct:rows.flatMap(r=>r.parts).filter(p=>p.distinct).length,
      newCoupling:count(r=>r.checks.newCoupling),uniqueCaptions:new Set(db.entries.slice(start,end).map(e=>e.model.text)).size,
      simulatedPoses:rows.reduce((a,r)=>a+r.poses,0),projections:rows.reduce((a,r)=>a+r.projections,0),
      passByCheck:Object.fromEntries(Object.keys(rows[0].checks).map(k=>[k,count(r=>r.checks[k])]))},rows};
}
if(require.main===module)console.log(JSON.stringify(retrospective(),null,2));
module.exports={retrospective};
