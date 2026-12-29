'use strict';
const {execFileSync}=require('node:child_process'), {performance}=require('node:perf_hooks');
const assert=require('node:assert/strict'),path=require('node:path');
const expected=require('../results/sprint.json');
const measurements=[];
for(let i=0;i<3;i++){
  const t=performance.now();
  const out=execFileSync(process.execPath,[path.join(__dirname,'../sprint.cjs')],{encoding:'utf8',stdio:['ignore','pipe','inherit']});
  measurements.push((performance.now()-t)/1000);
  const {details,...summary}=JSON.parse(out);
  assert.deepEqual(summary,expected);
  console.error('Scratch evidence',details);
}
console.log(JSON.stringify({node:process.version,scope:'Cold sprint including output files. Original tools had no corresponding combined run.',seconds:measurements,medianSeconds:measurements.slice().sort((a,b)=>a-b)[1]},null,2));
