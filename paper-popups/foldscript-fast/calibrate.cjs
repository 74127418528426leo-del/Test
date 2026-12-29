#!/usr/bin/env node
'use strict';
// Controls for the two-link carrier. A calculated adjustment is a prediction.
// No measured assembly, tolerance credit or hole redrilling is implied.
const f=require('./fast.cjs');
function matchEndpoints(input,index,field){
  const d=f.settings(input),pivot=d.links[index];
  const [a,h,b,k]=pivot,openY=-.2;
  const moving=field==='rearY'?0:2;
  const fixed=moving===0?b:a;
  // Equal squared lengths at closed O=(0,4) and open O=(-.2,0).
  // (openY-2a)(openY-2b)=(4-2h)(4-2k)
  const next=(openY-(4-2*h)*(4-2*k)/(openY-2*fixed))/2;
  const shift=next-pivot[moving];
  pivot[moving]=next;
  const manufactured=Math.hypot(a-b,4-h-k)+d.lengthOffsets[index];
  const target=Math.hypot(pivot[0]-pivot[2],4-h-k);
  d.lengthOffsets[index]=0;
  return {model:d,secondCoordinate:moving===0?'baseY':'rearY',shiftMm:shift,
    oldLengthMm:manufactured,targetLengthMm:target,lengthChangeMm:target-manufactured};
}
function check(input){
  const e=f.compile(input);
  const closed=e.pose(0),open=e.pose(180);
  if(closed.error||open.error)throw Error('Endpoint unsolved');
  const errors=[Math.abs(closed.origin[0]),Math.abs(closed.origin[1]-4),Math.abs(open.origin[0]+.2),Math.abs(open.origin[1])];
  const sweep=f.replay(input);
  const failed=Object.values(sweep).reduce((n,x)=>n+x.failed,0);
  return {failedSamples:failed,maximumEndpointErrorMm:Math.max(...errors),openHeightErrorMm:errors[3],closedRegistrationErrorMm:errors[0]};
}
function testRepairs(){
  const rows=[];
  for(const {field,linkIndex:i,delta} of f.stress().rows){
    const off=f.shift({},i,field,delta);
    const actual=f.compile(off).pose(0).origin[1];
    const row={field,linkIndex:i,delta,
      unadjusted:check(off),stopsOnly:check({...off,stopHeight:actual})};
    if(field!=='length'){
      const cut=f.settings(off);cut.lengthOffsets[i]=0;
      row.lengthOnly=check(cut);
      const {model,...adjustment}=matchEndpoints(off,i,field);
      row.adjustment=adjustment;
      row.paired=check(model);
      row.residuals=[-.01,.01].map(error=>({linkLengthErrorMm:error,...check(f.shift(model,i,'length',error))}));
    }
    rows.push(row);
  }
  const collect=arr=>({
    cases:arr.length,
    casesWithFailedSamples:arr.filter(q=>q.failedSamples).length,
    offTargetEndpoints:arr.filter(q=>q.maximumEndpointErrorMm>1e-7).length,
    maximumEndpointErrorMm:Math.max(...arr.map(q=>q.maximumEndpointErrorMm))
  });
  const pivots=rows.filter(r=>r.adjustment);
  return {study:'Sensitivity controls only. Each case has 2162 sampled poses. The edge gaps remain in every case.',
    allErrors:{unadjusted:collect(rows.map(r=>r.unadjusted)),stopsOnly:collect(rows.map(r=>r.stopsOnly))},
    pivotErrorsOnly:{lengthOnly:collect(pivots.map(r=>r.lengthOnly)),paired:collect(pivots.map(r=>r.paired)),
      residualLengthError:collect(pivots.flatMap(r=>r.residuals)),
      maximumSecondShiftMm:Math.max(...pivots.map(r=>Math.abs(r.adjustment.shiftMm)))},
    certified:false,physicalBuilds:0,inventionCredit:0,rows};
}
if(require.main===module)console.log(JSON.stringify(testRepairs(),null,2));
module.exports={matchEndpoints,testRepairs};
