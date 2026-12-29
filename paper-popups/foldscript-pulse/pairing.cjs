'use strict';
// Falsifiable stock-handling experiment. A common error moves BOTH cut marks
// by the same signed amount. A separate mismatch then moves only side 1.
// Every perturbation is frozen before motion. No geometric refitting.
const {status,check}=require('./bridge.cjs');
const {prepare,challenge,fullStudy}=require('./relay.cjs');
function paired(card,change,mm=.05){
  check(Number.isFinite(mm)&&mm>0&&mm<=1,'Expected an offset up to 1 mm');
  const dims=prepare(card,change),samples=[];
  const independent=challenge(card,change,[mm]);
  const offsets=[0,-.001,.001,-.005,.005,-.01,.01];
  for(const residual of offsets)for(const p of card.parts)for(const field of ['q','L'])for(const common of [-mm,mm]){
    const d=structuredClone(dims[p.id]);
    d[field][0]+=common;
    d[field][1]+=common+residual;
    const fixed={id:change.id,parts:{...change.parts,[p.id]:d}};
    const result=fullStudy(card,fixed);
    samples.push({id:p.id,field,common,residual,...result});
  }
  const counts=[0,.001,.005,.01].map(mismatch=>{
    const cases=samples.filter(r=>Math.abs(r.residual)===mismatch);
    const bad=cases.find(r=>r.nominal.first||r.corners.some(c=>c.report.first));
    return {mismatch,cases:cases.length,nominal:cases.filter(c=>!c.nominal.first).length,
      cornerChecks:8*cases.length,cornerPasses:cases.reduce((n,r)=>n+r.corners.filter(c=>!c.report.first).length,0),
      passAll:cases.filter(r=>!r.nominal.first&&r.corners.every(c=>!c.report.first)).length,
      first:bad?{id:bad.id,field:bad.field,common:bad.common,residual:bad.residual,
        nominal:bad.nominal.first,corner:bad.corners.find(c=>c.report.first)??null}:null};
  });
  return {...status,mm,independent,counts,samples,
    limitations:'One dimension pair at a time. Shared offsets and residuals are prescribed inputs, not measured cutting capability. Early failures stop at their first detected problem. No hardware or paper trial.'};
}
module.exports={paired};
