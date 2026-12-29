'use strict';
const {performance}=require('node:perf_hooks');
const assert=require('node:assert/strict');
const {plan,orchard,defaults,digest,legacy,variant}=require('./bridge.cjs');
const {prepare}=require('./reports.cjs');
function briefs(count=24){
  let seed=260729;
  const random=()=> (seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296;
  return Array.from({length:count},()=>plan.targets[0].map(z=>Math.round((z-2+5*random())*1000)/1000));
}
function timed(fn){
  const t=performance.now(),value=fn();
  return {value,ms:performance.now()-t};
}
function bench(){
  const targets=briefs(),runs=[],warm=[],samples=16;
  let reference;
  // Both paths produce the station vector, height, RMS, nominal and eight
  // corner reports for EVERY distinct winner. Neither writes a card here.
  for(let round=0;round<3;round++) {
    const start=timed(()=>legacy.compile(orchard,defaults,{materials:true}));
    const batch=start.value;
    const ranking=timed(()=>targets.map(t=>batch.rank(t)[0]));
    assert.equal(new Set(ranking.value.map(x=>String(x.stations))).size,targets.length);
    const load=timed(()=>prepare()),index=load.value;
    function old(){
      return timed(()=>targets.map(t=>batch.confirm(t).attempts[0]));
    }
    function fast(){
      return timed(()=>index.select(targets));
    }
    let prior,now;
    if(round%2){now=fast();prior=old()}
    else {prior=old();now=fast()}
    assert.deepEqual(now.value,prior.value);
    assert.equal(digest(now.value),digest(prior.value));
    if(reference)assert.deepEqual(prior.value,reference);
    reference=prior.value;
    for(let k=0;k<samples;k++){
      const r=fast();
      warm.push(r.ms);
      assert.deepEqual(r.value,reference);
    }
    const verify=timed(()=>index.verify(now.value[0].stations));
    assert.equal(verify.value.accepted,true);
    assert.deepEqual(verify.value.design,variant(orchard,defaults.controls,prior.value[0].stations));
    runs.push({batchSetup:start.ms,rankOnly:ranking.ms,allDirect:prior.ms,pulseSetup:load.ms,
      firstComposition:now.ms,fullRecheckOne:verify.ms});
    console.error('Validated all fields, round',round+1);
  }
  const median=x=>{const y=x.slice().sort((a,b)=>a-b);return (y[Math.floor(y.length/2)]+y[Math.ceil(y.length/2)-1])/2};
  const batch=median(runs.map(t=>t.batchSetup+t.allDirect));
  const pulse=median(runs.map(t=>t.pulseSetup+t.firstComposition));
  const one=median(runs.map(t=>t.pulseSetup+t.firstComposition+t.fullRecheckOne));
  const lookup=median(warm);
  const build=timed(()=>prepare(orchard,defaults,{fresh:true}));
  assert.deepEqual(build.value.select(targets),reference);
  return {node:process.version,baseline:'FoldScript Batch c7ec48ea1aba0aacba1b94eed9fcddd11469a815',
    scope:'In-process numerical review of distinct Orchard targets, all nine reports per winner. Composition reuses local solves. Only the final selected winner gets a new unpartitioned replay in Pulse.',
    excluded:'Process startup, checkout, source module import, model inference, file output, media, physical work. Table generation is listed separately.',
    distinctTargets:targets.length,distinctWinners:targets.length,matchingCompleteReports:9*targets.length,
    targetsSHA256:digest(targets),numericReportsSHA256:digest(reference),
    reusedNominal:66,reusedStock:496,rawMs:runs,warmSamples:warm.length,
    medianMs:{batch,pulseWithTableLoad:pulse,warmComposition:lookup,pulseWithOneFullRecheck:one},
    speedup:{allDirectVsCompositionIncludingLoad:batch/pulse,allDirectVsWarmComposition:median(runs.map(t=>t.allDirect))/lookup,
      allDirectVsCompositionAndOneFullRecheck:batch/one},freshLocalBuildMs:build.ms,
    warning:'Batch ranking alone already avoids full replays. The multipliers apply only to the stated review workload.'};
}
if(require.main===module) console.log(JSON.stringify(bench(),null,2));
module.exports={briefs,bench};
