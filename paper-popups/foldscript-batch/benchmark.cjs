'use strict';
// Same nominal decision. Give both baselines the entire grid once in memory.
// Keep whole-card and material confirmation out of ALL query timings.
const assert=require('node:assert/strict');
const {performance}=require('node:perf_hooks');
const {orchard,model,hash}=require('./sources.cjs');
const {factor}=require('../foldscript-fast/grid.cjs');
const {compile}=require('./index.cjs');
const ids=['AL3','BL3','CL3','EL3','IL3','Y'];
function requests(n=256) {
  const f=model.pose(orchard,180);
  const controls=ids.map(id=>({id,stations:[-3,-2,-1,0,1,2].map(d=>d+orchard.parts.find(p=>p.id===id).q)}));
  let seed=34117;
  const random=()=> (seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296;
  const targets=Array.from({length:n},()=>ids.map(id=>Number((f.joints[id].tip[1]+random()*6-3.5).toFixed(4))));
  return {controls,angles:[180],targets};
}
function original(spec, pack) {
  const g={controls:spec.controls.map((c,i)=>({...c,targetHeight:spec.targets[0][i]})),angle:180};
  const base=factor(orchard,g);
  const valid=base.rows.filter(a=>!a.rejected);
  // The original sort and scoring expression, hoisting even the survivor filter.
  function sort(t) {
    g.controls.forEach((c,i)=>{c.targetHeight=t[i]});
    const score=e=>Math.sqrt(e.heights.reduce((a,x,i)=>a+(x-g.controls[i].targetHeight)**2,0)/e.heights.length);
    const row=valid.slice().sort((a,b)=>score(a)-score(b))[0];
    return {stations:row.stations,heights:row.heights,rmseMm:score(row)};
  }
  // A stronger alternative baseline. Pre-pack the numbers and keep only the
  // best rather than sorting. Unroll the six-coordinate query.
  const cells=pack?Float64Array.from(valid.flatMap(x=>x.heights)):null;
  function scan(t) {
    let index=-1,rmseMm=Infinity;
    for(let j=0;j<cells.length;j+=6) {
      const v=Math.sqrt(((cells[j]-t[0])**2+(cells[j+1]-t[1])**2+
        (cells[j+2]-t[2])**2+(cells[j+3]-t[3])**2+(cells[j+4]-t[4])**2+(cells[j+5]-t[5])**2)/6);
      if(v<rmseMm) {rmseMm=v;index=j/6}
    }
    return {stations:valid[index].stations,heights:valid[index].heights,rmseMm};
  }
  return {sort,scan,count:base.rows.length,valid:valid.length,failures:base.localFailures};
}
function timed(fn) {
  const t=performance.now(),value=fn();
  return {ms:performance.now()-t,value};
}
const median=a=>a.toSorted((a,b)=>a-b)[Math.floor(a.length/2)];
const {spawnSync}=require('node:child_process');
const {gate,variant}=require('./sources.cjs');
const {corners,heights}=require('./index.cjs');
const modes=['fast','packed','fresh','indexed'];
function trial(name) {
  const job=requests(),{targets,controls,angles}=job;
  const prepared=timed(()=>{
    if(name==='fast'||name==='packed') {
      const base=original(job,name==='packed');
      return {fn:name==='fast'?base.sort:base.scan,total:base.count,valid:base.valid,
        failures:base.failures.map(({reason,...o})=>({...o,issue:reason}))};
    }
    const index=compile(orchard,{controls,angles},{fresh:name==='fresh'});
    const s=index.summary;
    assert.equal(name==='fresh'?s.sweeps:s.reused,41);
    return {fn:t=>index.rank(t)[0],total:Number(s.configurations),valid:Number(s.nominalSurvivors),failures:s.localFailures};
  });
  const {fn,total,valid,failures}=prepared.value;
  const ranked=timed(()=>targets.map(fn));
  const answers=ranked.value;
  // Confirm the same first brief, no matter which ranker ran. No reuse of
  // a partitioned report here, even when it had passed in an earlier run.
  const final=timed(()=>{
    const d=variant(orchard,controls,answers[0].stations);
    const nominal=gate.inspect(d), materials=corners(d);
    assert.deepEqual(heights(d,angles,controls),answers[0].heights);
    assert.equal(materials.length,8);
    assert.deepEqual(materials.filter(x=>x.error),[
      {paper:.22,gap:3.9,mount:.48,error:'Overlap at 0 degrees, Y-0 / W-0'}]);
    return hash(JSON.stringify({nominal,materials}));
  });
  return {answers,total,valid,failures,confirmedSHA256:final.value,setup:prepared.ms,rank:ranked.ms,confirm:final.ms};
}
function warm() {
  const {targets,controls,angles}=requests();
  const base=original({targets,controls,angles},true),index=compile(orchard,{controls,angles});
  const functions={fast:base.sort,packed:base.scan,indexed:t=>index.rank(t)[0]};
  const times={fast:[],packed:[],indexed:[]};
  const reps={fast:1,packed:1,indexed:64};
  for(const fn of Object.values(functions)) for(const t of targets.slice(0,6)) fn(t);
  let reference;
  for(const order of [['fast','packed','indexed'],['indexed','fast','packed'],['packed','indexed','fast']]) {
    for(const name of order) {
      const {ms,value}=timed(()=>{
        let answers;
        for(let i=0;i<reps[name];i++) answers=targets.map(functions[name]);
        return answers;
      });
      times[name].push(ms/reps[name]);
      if(!reference) reference=value;
      else assert.deepEqual(value,reference);
    }
  }
  const fast=median(times.fast),packed=median(times.packed),indexed=median(times.indexed);
  return {scope:'Ranking only after geometry, per 256 target sets. No confirmation or I/O.',roundsPerSample:reps,
    outputSHA256:hash(JSON.stringify(reference)),msPerBatch:times,medianMsPerBatch:{fast,packed,indexed},
    speedupVsFast:fast/indexed,speedupVsPackedScan:packed/indexed};
}
function benchmark() {
  const job=requests(),times={};
  assert.equal(new Set(job.targets.map(JSON.stringify)).size,job.targets.length);
  let reference;
  for(const name of modes) times[name]=[];
  for(let r=0;r<3;r++) for(const name of modes.slice(r).concat(modes.slice(0,r))) {
    const t=timed(()=>spawnSync(process.execPath,[__filename,'trial',name],{encoding:'utf8'}));
    assert.equal(t.value.status,0,t.value.stderr);
    const {setup,rank,confirm,...proof}=JSON.parse(t.value.stdout);
    if(!reference) reference=proof;
    else assert.deepEqual(proof,reference);
    times[name].push({setup,rank,confirm,processMs:t.ms});
    console.error('Round',r+1,name,t.ms.toFixed(1),'ms');
  }
  const med=Object.fromEntries(modes.map(name=>[name,median(times[name].map(r=>r.processMs))]));
  const warmRank=warm(),outputSHA256=hash(JSON.stringify(reference.answers));
  assert.equal(warmRank.outputSHA256,outputSHA256);
  return {node:process.version,referenceSource:'ab7a100e971754e4132ecca17978b6f595544709',
    scope:'Fresh Node process, build or read index, 256 target sets, one whole-card confirmation with all eight material corners, output and exit. Excludes checkout, prepublication table build and physical work.',
    targets:job.targets.length,uniqueWinners:new Set(reference.answers.map(r=>JSON.stringify(r.stations))).size,
    requestSHA256:hash(JSON.stringify(job)),outputSHA256,confirmationSHA256:reference.confirmedSHA256,
    firstBrief:'Blocked. Y-0 / W-0 at 0 degrees, 0.22 mm paper, 3.9 mm gap, 0.48 mm mount. Seven other material corners passed.',
    exactMatchesPerRound:reference.answers.length,combinations:reference.total,survivors:reference.valid,
    rejected:reference.total-reference.valid,localFailures:reference.failures,localChecks:41,
    cold:{rawMs:times,medianProcessMs:med,speedupVsFast:med.fast/med.indexed,
      speedupVsPackedScan:med.packed/med.indexed,speedupVsFastWithoutTable:med.fast/med.fresh},
    warmRank};
}
if(require.main===module) {
  const [arg,name]=process.argv.slice(2);
  if(arg==='trial'&&modes.includes(name)) console.log(JSON.stringify(trial(name)));
  else console.log(JSON.stringify(benchmark(),null,2));
}
module.exports={requests,benchmark};
