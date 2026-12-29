'use strict';
// Apply errors to all strips together. Distinct nonzero binary columns give
// balanced signs for any two factors. Higher-order interactions remain aliased.
const {check,status}=require('./bridge.cjs');
const {prepare,inspect,fullStudy}=require('./relay.cjs');
function sign(row,column){
  let bits=row&column,s=1;
  while(bits){s=-s;bits&=bits-1}
  return s;
}
function plan(card,change){
  const fixed=prepare(card,change);
  const fields=card.parts.flatMap(p=>['q','L'].map(k=>[p.id,k]));
  const n=fields.length;
  // Odd columns include the low bit and span all active bits even when
  // the mismatch is zero. Do not count a repeated sign pattern as a trial.
  const rows=mismatch=>2**Math.ceil(Math.log2(2*n+(mismatch?1:0)));
  function instance(row,mismatch,exhaustive=false){
    check([0,.001,.005,.01].includes(mismatch),'Unexpected residual');
    check(!exhaustive||(n<=14&&mismatch===0),'Exhaustive mode is for at most 14 common signs');
    check(Number.isInteger(row)&&row>=0&&row<(exhaustive?2**n:rows(mismatch)),'Unexpected row');
    const parts=Object.create(null);
    for(const id of Object.keys(fixed)) parts[id]=structuredClone(fixed[id]);
    for(const [i,[id,k]] of fields.entries()){
      const common=.05*(exhaustive?((row>>i)&1?1:-1):sign(row,2*i+1));
      parts[id][k][0]+=common;
      parts[id][k][1]+=common+mismatch*sign(row,2*i+2);
    }
    return {id:change.id,parts:{...parts}};
  }
  return {fields,rows,instance};
}
function study(card,change,mode){
  check(mode==='triage'||mode==='stack','Unknown stress mode');
  const {fields,rows,instance}=plan(card,change);
  const closedOnly=mode==='triage';
  let exhaustive=null;
  if(!closedOnly&&fields.length<=14){
    exhaustive={cases:2**fields.length,passed:0,first:null};
    for(let mask=0;mask<exhaustive.cases;mask++){
      const {first}=inspect(card,instance(mask,0,true),true);
      if(first)exhaustive.first??={mask,...first};
      else exhaustive.passed++;
    }
  }
  const groups=[];
  for(const mismatch of [0,.001,.005,.01]){
    const samples=[];
    for(let row=0;row<rows(mismatch);row++){
      const result=fullStudy(card,instance(row,mismatch),closedOnly);
      const reports=[result.nominal,...result.corners.map(c=>c.report)];
      const faults=reports.flatMap((r,index)=>{
        if(!r.first)return [];
        const stock=index?result.corners[index-1]:card;
        return [{index,paper:stock.paper,gap:stock.gap,mount:stock.mount,...r.first}];
      });
      samples.push({row,poses:reports.reduce((sum,r)=>sum+r.samples,0),faults});
    }
    const hit=samples.find(r=>r.faults.length);
    groups.push({mismatch,cases:samples.length,passedNominal:samples.filter(r=>!r.faults.some(f=>!f.index)).length,
      passedAll:samples.filter(r=>!r.faults.length).length,stockChecks:8*samples.length,
      stockPasses:8*samples.length-samples.reduce((n,r)=>n+r.faults.filter(f=>f.index).length,0),
      first:hit?{row:hit.row,...hit.faults[0]}:null,samples});
  }
  return {...status,fields,commonMm:.05,closedOnly,exhaustive,groups,
    limits:(closedOnly?'0 degrees only. No motion sweeps. ':'Sampled motion. An exhaustive count, when present, covers common signs at nominal closure only. ')+
      'Balanced rows test simultaneous errors. Higher-order interactions can be missed. No yield estimate.'};
}
module.exports={plan,study};
