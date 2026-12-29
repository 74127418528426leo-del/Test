#!/usr/bin/env node
'use strict';
// Exact product search for independent paper lanes in V5. Only q changes.
// Each component sees the real covers, barrel, stops and all its own neighbors.
const fs=require('node:fs');
const {orchard,inspect,partition}=require('./orchard.cjs');
const {pose,pairs,check}=require('../foldscript-v5/src/model.js');
const {validate}=require('../foldscript-v5/src/gate.js');
const example=require('./grid.json');
function dimensions(card,spec){
  const keys=(obj,s)=>obj&&Object.keys(obj).sort().join(' ')===s;
  check(keys(spec,'angle controls')&&Number.isFinite(spec.angle)&&spec.angle>=0&&spec.angle<=180,'Expected angle and controls');
  check(Array.isArray(spec.controls)&&spec.controls.length>0&&spec.controls.length<=20,'Use 1 to 20 controls');
  const used=new Set();
  let count=1;
  for(const c of spec.controls){
    check(keys(c,'id stations targetHeight')&&card.parts.some(p=>p.id===c.id)&&!used.has(c.id),'Invalid or repeated strip');
    check(Array.isArray(c.stations)&&c.stations.length>0&&c.stations.every(v=>Number.isFinite(v)&&v>=5&&v<=150)
      &&new Set(c.stations).size===c.stations.length,'Expected unique stations in [5,150] mm');
    check(Number.isFinite(c.targetHeight)&&c.targetHeight>=0&&c.targetHeight<=500,'Target height outside 0 to 500 mm');
    used.add(c.id);count*=c.stations.length;
  }
  check(count<=50000,'Limit search to 50000 combinations');
}
function product(controls,fn){
  const v=[];
  function visit(i){
    if(i===controls.length)return fn(v.slice());
    for(const q of controls[i].stations){v[i]=q;visit(i+1)}
  }
  visit(0);
}
function variant(card,controls,stations){
  const updates=new Map(controls.map((c,i)=>[c.id,stations[i]]));
  return {...card,parts:card.parts.map(p=>updates.has(p.id)?{...p,q:updates.get(p.id)}:p)};
}
function factor(card,spec){
  const depth=validate(card);
  dimensions(card,spec);
  const base=pose(card,0);
  const common={foldedStrips:card.parts.length,panels:card.parts.length*2,roots:card.parts.filter(p=>!p.parent).length,
      stages:depth,plates:base.plates.length,screenedPairsPerPose:pairs(base.plates).length};
  let sweeps=0;
  const components=partition(card).map(parts=>{
    const ids=new Set(parts.map(p=>p.id));
    const ix=spec.controls.flatMap((c,i)=>ids.has(c.id)?[i]:[]);
    const controls=ix.map(i=>spec.controls[i]);
    const n=controls.reduce((r,c)=>r*c.stations.length,1);
    sweeps+=n;check(sweeps<=2000,'Too many coupled local configurations');
    return {parts,ix,controls,lookup:new Map()};
  });
  const localFailures=[];
  for(const {parts,ix,controls,lookup} of components){
    product(controls,stations=>{
      const local=variant({...card,parts},controls,stations);
      try{
        const report=inspect(local),f=pose(local,spec.angle);
        lookup.set(JSON.stringify(stations),{report,heights:controls.map(c=>f.joints[c.id].tip[1])});
      }catch(e){
        if(!(e instanceof Error)||e.constructor!==Error)throw e;
        localFailures.push({controls:ix.map(i=>spec.controls[i].id),stations,reason:e.message});
      }
    });
  }
  const rows=[];
  product(spec.controls,stations=>{
    const heights=[],reports=[];
    for(const g of components){
      const result=g.lookup.get(JSON.stringify(g.ix.map(i=>stations[i])));
      if(!result){rows.push({stations,rejected:true});return}
      reports.push(result.report);g.ix.forEach((k,i)=>{heights[k]=result.heights[i]});
    }
    const report={...reports[0],...common,closure:{...reports[0].closure}};
    for(const k of ['spineMargin','minHingeSeparation','minCircleAltitude','minimumRidgeTravel'])
      report[k]=Math.min(...reports.map(r=>r[k]));
    for(const k of ['worstResidual','reverseMismatch','peakRidgeHeight','maxJump'])
      report[k]=Math.max(...reports.map(r=>r[k]));
    for(const k of ['minEdgeMargin','minZ'])report.closure[k]=Math.min(...reports.map(r=>r.closure[k]));
    for(const k of ['maxTilt','maxZ'])report.closure[k]=Math.max(...reports.map(r=>r.closure[k]));
    rows.push({stations,report,heights});
  });
  return {rows,groups:components.length,sweeps,localFailures};
}
function rank(card,spec){
  const {rows,groups,sweeps,localFailures}=factor(card,spec);
  const score=e=>Math.sqrt(e.heights.reduce((a,x,i)=>a+(x-spec.controls[i].targetHeight)**2,0)/e.heights.length);
  const survivors=rows.filter(r=>!r.rejected).sort((a,b)=>score(a)-score(b));
  const finalFailures=[];
  let selection=null;
  // Full unpartitioned confirmation and the same eight V5 stock cases.
  for(const row of survivors.slice(0,3)){
    const design=variant(card,spec.controls,row.stations);
    const whole=inspect(design);
    require('node:assert/strict').deepEqual(whole,row.report);
    try{
      let corners=0;
      for(const dp of [-.02,.02])for(const dg of [-.1,.1])for(const dm of [-.03,.03]){
        inspect({...design,paper:design.paper+dp,gap:design.gap+dg,mount:design.mount+dm});corners++;
      }
      selection={attachmentMm:Object.fromEntries(spec.controls.map((c,i)=>[c.id,row.stations[i]])),
        heightsMm:row.heights,rmseMm:score(row),angles:whole.angles,reverse:whole.reversePoses,nominalInsetMm:whole.closure.minEdgeMargin,corners};
      break;
    }catch(e){finalFailures.push({stations:row.stations,issue:e.message})}
  }
  return {objective:'Smallest RMS target-height error at '+spec.angle+' degrees. Confirm up to the first three finalists.',
    groups,sweeps,combinations:rows.length,nominalSurvivors:survivors.length,localFailures,finalFailures,selection,
    physicalBuilds:0,inventionCredit:0,certified:false,warning:'Digital sensitivity study only. Any modification needs new print artwork and an independent physical test.'};
}
module.exports={factor,rank,variant};
if(require.main===module)try{
  const read=file=>{
    const stat=fs.lstatSync(file);check(stat.isFile()&&stat.size<=100000,'Use a small regular JSON file');
    return JSON.parse(fs.readFileSync(file,'utf8'));
  };
  const [recipe,source,...extra]=process.argv.slice(2);
  check(!extra.length,'node grid.cjs [grid.json] [card.json]');
  console.log(JSON.stringify(rank(source?read(source):orchard,recipe?read(recipe):example),null,2));
}catch(e){console.error('Stopped: '+e.message);process.exitCode=1}
