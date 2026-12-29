'use strict';
const assert=require('node:assert/strict');
const {orchard}=require('./sources.cjs');
const {requests}=require('./benchmark.cjs');
const {batch}=require('./run.cjs');
const {compile}=require('./index.cjs');
const {factor}=require('../foldscript-fast/grid.cjs');
const bearing=require('./bearing.cjs');

function recovery() {
  const plan=requests(),{targets,controls,angles}=plan;
  const result=batch(orchard,plan,'batch');
  const {grid,confirmation,ranks}=result.details;
  const orig=compile(orchard,{angles,controls});
  const changed=ranks.filter((r,i)=>r.stations.join()!==orig.rank(targets[i])[0].stations.join()).length;
  const m=confirmation.attempts[0];
  return {...result.summary,changedWinners:changed,targets:targets[0],original:orig.rank(targets[0])[0],
    firstThreeBlocked:orig.rank(targets[0],3),materialFailures:grid.materialFailures,
    replacement:{stations:m.stations,heights:m.heights,rmseMm:m.rmseMm,nominal:m.nominal,
      corners:m.materials.map(c=>({paper:c.paper,gap:c.gap,mount:c.mount,angles:c.screen.angles,
        reverse:c.screen.reversePoses,overlaps:c.screen.overlaps,maxTilt:c.screen.closure.maxTilt}))}};
}
function verifyMask() {
  const {controls,angles}=requests();
  const idx=compile(orchard,{controls,angles});
  const {rows}=factor(orchard,{angle:180,controls:controls.map(c=>({...c,targetHeight:100}))});
  let blocked=0;
  const ordered=controls.map(c=>c.id);
  for(const row of rows) {
    const rejected=idx.summary.localFailures.some(f=>f.controls.every((id,k)=>
      row.stations[ordered.indexOf(id)]===f.stations[k]));
    assert.equal(!!row.rejected,rejected);
    if(rejected) {blocked++;continue}
    const winner=idx.rank(row.heights)[0];
    assert.equal(winner.rmseMm,0);
    assert.deepEqual(winner.stations,row.stations);
    assert.deepEqual(winner.heights,row.heights);
  }
  return {compared:rows.length,blocked,exactPassingRows:rows.length-blocked};
}
function bearings() {
  const times={screen:[],audit:[]},records={};
  for(let i=0;i<3;i++) for(const mode of i===1?['screen','audit']:['audit','screen']) {
    const {summary}=bearing.sweep(mode);
    times[mode].push(summary.elapsedMs);records[mode]=summary;
  }
  assert.equal(records.screen.decisionsSHA256,records.audit.decisionsSHA256);
  const median=x=>x.slice().sort((a,b)=>a-b)[1];
  return {node:process.version,scope:'Elapsed ms in process. Same endpoint decisions. Only audit records every collision. Screen leaves skipped contacts unknown.',
    rawMs:times,speedupEndpointDecision:median(times.audit)/median(times.screen),...records};
}
if(require.main===module) {
  if(process.argv[2]==='bearing') console.log(JSON.stringify(bearings(),null,2));
  else {
    const repair=recovery(),mask=verifyMask();
    assert.deepEqual(repair,require('./results/recovery.json'));
    assert.deepEqual(mask,{compared:46656,blocked:7776,exactPassingRows:38880});
    console.log(JSON.stringify({mask,changed:repair.changedWinners,replacement:repair.replacement},null,2));
  }
}
module.exports={recovery,verifyMask,bearings};
