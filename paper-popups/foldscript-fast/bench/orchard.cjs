'use strict';
const {performance}=require('node:perf_hooks'),assert=require('node:assert/strict');
const {batch,orchard,vary,inspect}=require('../orchard.cjs');
const drafts=Array.from({length:37},(_,i)=>vary(orchard,'Y',16+i/4));
function run(fn){
  const t=performance.now();
  const result=drafts.map(d=>{try{return fn(d)}catch(e){return {rejection:e.message}}});
  return {seconds:(performance.now()-t)/1000,result};
}
const single=[],grouped=[];
let checks=0,passing=0;
for(let i=0;i<3;i++){
  const b=batch();
  const [x,y]=i%2?[run(b.evaluate),run(inspect)]:[run(inspect),run(b.evaluate)];
  assert.deepEqual(x.result,y.result);
  if(!i)passing=x.result.filter(r=>!r.rejection).length;
  single.push((i%2?y:x).seconds);
  grouped.push((i%2?x:y).seconds);
  checks+=x.result.length;
}
const median=a=>a.slice().sort((a,b)=>a-b)[1];
console.log(JSON.stringify({node:process.version,scope:'37 different Y attachment stations, 16 through 25 mm in 0.25 mm steps. Nominal screens only. New group cache per round. Finalist confirmation and 8 corners separate.',fullSeconds:single,groupSeconds:grouped,medianSpeedup:median(single)/median(grouped),exactAgreements:checks,passingPerBatch:passing},null,2));
