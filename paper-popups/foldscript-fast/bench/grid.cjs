'use strict';
const {performance}=require('node:perf_hooks'),assert=require('node:assert/strict'),fs=require('node:fs');
const {orchard,inspect}=require('../orchard.cjs');
const {pose}=require('../../foldscript-v5/src/model.js');
const spec=require('../grid.json');
function reference(){
  let rows=[];
  function visit(i,card,stations){
    if(i<spec.controls.length){
      const c=spec.controls[i];
      for(const q of c.stations){
        const parts=card.parts.map(p=>p.id===c.id?{...p,q}:p);
        visit(i+1,{...card,parts},[...stations,q]);
      }
      return;
    }
    try{
      const report=inspect(card),f=pose(card,spec.angle);
      const heights=spec.controls.map(c=>f.joints[c.id].tip[1]);
      rows.push({stations,report,heights});
    }catch(e){rows.push({stations,rejected:true})}
  }
  visit(0,orchard,[]);
  return rows;
}
function timed(fn){
  const started=performance.now(),rows=fn(),seconds=(performance.now()-started)/1000;
  return {rows,seconds};
}
function check(baseline){
  const {factor}=require('../grid.cjs');
  const secs=[];
  for(let i=0;i<3;i++){
    const run=timed(()=>factor(orchard,spec).rows);
    assert.deepEqual(run.rows,baseline.rows);
    secs.push(run.seconds);
  }
  console.log(JSON.stringify({node:process.version,scope:'Orchard grid of distinct attachment sets. Same V5 nominal screens and four tip heights. Excludes final whole-card confirmation, material corners and file I/O.',fullSeconds:baseline.seconds,factoredSeconds:secs,
    exactMatchesPerRun:baseline.rows.length,rejected:baseline.rows.filter(r=>r.rejected).length,
    speedupVersusSlowestFactored:baseline.seconds/Math.max(...secs)},null,2));
}
if(process.argv[2]==='--reference')fs.writeFileSync(process.argv[3],JSON.stringify(timed(reference)));
else if(process.argv[2]==='--compare')check(JSON.parse(fs.readFileSync(process.argv[3])));
else check(timed(reference));
