#!/usr/bin/env node
'use strict';
// Batch V5 design tuning. Leave the pinned solver intact. Reuse only complete
// full-angle results from exactly equal independent axial groups.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'../foldscript-v5');
const pinned={
 'src/model.js':'754dbe55055efc2803387e01b0f043e304766b38cfbd54abfdfcf7cdc1e345b2',
 'src/gate.js':'0f156dcbbb61f33c9979c9f5094eb53514cb6d6145786926dc61ede38129f91c',
 'orchard.json':'8b085f07fe2dc50b55580b72877593a3e307a93ffdbf23a780017215d6756d08'
};
for(const [key,sum] of Object.entries(pinned)){
  const file=path.join(root,key);
  if(!fs.lstatSync(file).isFile()||crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')!==sum)
    throw Error('Unexpected V5 source '+key+'. Stop for maintainer review.');
}
const {check,pose,pairs}=require(root+'/src/model.js');
const {validate,inspect,closed}=require(root+'/src/gate.js');
const orchard=require(root+'/orchard.json');
function partition(s){
  // Every part has a constant x interval. Root shims fit inside that interval.
  // A child attaches within its parent's x span. Covers and stops are present
  // in every call to inspect. Merge even touching intervals conservatively.
  const sorted=s.parts.slice().sort((a,b)=>a.x-b.x);
  let last=-Infinity,group=-1;
  const component=new Map(),rows=[];
  for(const p of sorted){
    if(p.x>last){group++;rows.push([])}
    component.set(p.id,group);
    last=Math.max(last,p.x+p.w);
  }
  for(const p of s.parts){
    const k=component.get(p.id);
    check(!p.parent||component.get(p.parent)===k,'Unexpected cross-group support');
    rows[k].push(p);
  }
  return rows;
}
function batch(){
  const cache=new Map(),stats={solvedGroups:0,reusedGroups:0};
  function evaluate(s){
    const depth=validate(s),f=pose(s,0),bounds=closed(s,f);
    const reports=[];
    for(const parts of partition(s)){
      const piece={...s,parts},key=JSON.stringify(piece);
      let row=cache.get(key);
      if(row)stats.reusedGroups++;
      else{
        stats.solvedGroups++;
        try{row={value:inspect(piece)}}catch(e){row={error:e.message}}
        if(cache.size>=512)cache.delete(cache.keys().next().value);
        cache.set(key,row);
      }
      if(row.error)throw Error(row.error);
      reports.push(row.value);
    }
    const merged={...reports[0],foldedStrips:s.parts.length,panels:s.parts.length*2,
      roots:s.parts.filter(p=>!p.parent).length,stages:depth,plates:f.plates.length,screenedPairsPerPose:pairs(f.plates).length,
      closure:bounds};
    for(const k of ['spineMargin','minHingeSeparation','minCircleAltitude','minimumRidgeTravel'])
      merged[k]=Math.min(...reports.map(r=>r[k]));
    for(const k of ['worstResidual','reverseMismatch','peakRidgeHeight','maxJump'])
      merged[k]=Math.max(...reports.map(r=>r[k]));
    return merged;
  }
  return {evaluate,stats};
}
function vary(s,id,q){
  check(s.parts.some(p=>p.id===id),'Unknown strip '+id);
  return {...s,parts:s.parts.map(p=>p.id===id?{...p,q}:p)};
}
function allMaterials(s){
  const rows=[];
  for(const dt of [-.02,.02])for(const dg of [-.1,.1])for(const dm of [-.03,.03]){
    const test={...s,paper:s.paper+dt,gap:s.gap+dg,mount:s.mount+dm};
    const r=inspect(test);
    rows.push({paper:test.paper,gap:test.gap,mount:test.mount,edge:r.closure.minEdgeMargin,tilt:r.closure.maxTilt});
  }
  return rows;
}
function tune(id='Y',lo=16,hi=25,step=.25,card=orchard){
  validate(card);
  const n=Math.floor((hi-lo)/step+1e-9)+1;
  check(step>0&&Number.isInteger(n)&&n>0&&n<=2000&&lo>=5&&hi<=150,'Use 1 to 2000 attachment stations in range');
  const session=batch(),passing=[],failed=[],rejectedCorners=[];
  for(let i=0;i<n;i++){
    const q=lo+i*step,s=vary(card,id,q);
    try{
      const r=session.evaluate(s);
      passing.push({q,openHeight:pose(s,180).joints[id].tip[1],margin:r.closure.minEdgeMargin,tilt:r.closure.maxTilt});
    }catch(e){failed.push({q,reason:e.message})}
  }
  passing.sort((a,b)=>b.openHeight-a.openHeight);
  let selected=null;
  for(const item of passing){
    const variant=vary(card,id,item.q);
    const checked=inspect(variant);
    try{
      const corners=allMaterials(variant);
      selected={...item,wholeCardAngles:checked.angles,reverse:checked.reversePoses,materialCorners:corners};break;
    }catch(e){rejectedCorners.push({q:item.q,reason:e.message})}
  }
  return {id,objective:'maximum open ridge height for this strip on the requested grid',tried:n,nominalSurvivors:passing.length,
    nominalRejections:failed,cornerRejections:rejectedCorners,selected,stats:session.stats,
    caution:'Sensitivity experiment. The issued exterior spindle remains visible. Recompute the exact study, print lands and physical tests before review.',
    certified:false,inventionCredit:0};
}
if(require.main===module)try{
  const [id,low,high,inc,file,...extra]=process.argv.slice(2);
  check(!extra.length,'Usage: node orchard.cjs Y 16 25 0.25 [design.json]');
  let card=orchard;
  if(file){
    const st=fs.lstatSync(file);
    check(st.isFile()&&st.size<=100000,'Expected small regular file');
    card=JSON.parse(fs.readFileSync(file,'utf8'));
  }
  console.log(JSON.stringify(tune(id,low===undefined?16:+low,high===undefined?25:+high,inc===undefined?.25:+inc,card),null,2));
}catch(e){console.error(e.message);process.exitCode=1}
module.exports={batch,tune,vary,partition,orchard,inspect};
