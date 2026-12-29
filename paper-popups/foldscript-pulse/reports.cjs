'use strict';
// FoldScript Pulse. Compose the extrema of verified component reports, then
// send the selected geometry to the original unpartitioned gate.
const assert=require('node:assert/strict');
const path=require('node:path');
const {isDeepStrictEqual:equal}=require('node:util');
const {check,legacy,variant,model,gate,orchard,defaults,digest,source,problem,status}=require('./bridge.cjs');
const tableHash='a3096b1f758bc94af1146fc552854786575ca39e63d5a158d1c9fe2624c7dc7c';
const fields=['spineMargin','minHingeSeparation','minCircleAltitude','minimumRidgeTravel',
  'worstResidual','reverseMismatch','peakRidgeHeight','maxJump'];
const edgeFields=['minEdgeMargin','minZ','maxZ','maxTilt'];
function vector(r){
  if(r.error) return r.error;
  const v=[...fields.map(k=>r[k]),...edgeFields.map(k=>r.closure[k])];
  check(v.every(Number.isFinite)&&r.angles===765&&r.reversePoses===721&&r.overlaps===0,'Unexpected local report');
  return v;
}
function stations(controls,action,vals=[]){
  if(vals.length===controls.length) return action(vals);
  for(const q of controls[vals.length].stations) stations(controls,action,vals.concat(q));
}
function materialList(card){
  const entries=[];
  for(const dp of [-.02,.02]) for(const dg of [-.1,.1]) for(const dm of [-.03,.03])
    entries.push({paper:card.paper+dp,gap:card.gap+dg,mount:card.mount+dm});
  return entries;
}
// Group ordering and ownership come directly from the pinned Batch layout.
// In each group all fixed ancestors, pads, rims and covers remain present.
function build(card=orchard,spec=defaults) {
  const {groups,sweeps}=legacy.layout(card,spec);
  let corners=0;
  const local=groups.map(g=>{
    const entries=[];
    stations(g.local,q=>{
      const part=variant({...card,parts:g.parts},g.local,q);
      let r;
      try{r=gate.inspect(part)}
      catch(e){entries.push({q,error:problem(e)});return}
      const trials=legacy.corners(part);
      corners+=trials.length;
      entries.push({q,h:legacy.heights(part,spec.angles,g.local),
        v:[vector(r),...trials.map(row=>vector(row.screen??row))]});
    });
    return {ix:g.ix,entries};
  });
  return {format:1,source:digest([card,spec]),sweeps,corners,local};
}
function loadTable(){
  const stored=source(path.join(__dirname,'reports.json'),500000);
  check(stored.sha256===tableHash&&stored.data.source===digest([orchard,defaults]),'Untrusted report table');
  return stored.data;
}
function commonFields(card){
  const depth=gate.validate(card),f=model.pose(card,0);
  return {status:'numerical screen only',physicalTrial:false,certified:false,foldedStrips:card.parts.length,
    panels:card.parts.length*2,roots:card.parts.filter(p=>p.parent===null).length,stages:depth,
    plates:f.plates.length,screenedPairsPerPose:model.pairs(f.plates).length,angles:765,reversePoses:721,overlaps:0};
}
function measure(local,slot,base,thickness){
  const v=local[0].v[slot].slice();
  for(let i=1;i<local.length;i++){
    const row=local[i].v[slot];
    for(let j=0;j<12;j++) v[j]=(j<4||j===8||j===9)?Math.min(v[j],row[j]):Math.max(v[j],row[j]);
  }
  // Preserve V5 field order as well as values for byte-level comparison.
  return {...base,spineMargin:v[0],
    closure:{outsideThickness:thickness,minEdgeMargin:v[8],minZ:v[9],maxZ:v[10],maxTilt:v[11]},
    minHingeSeparation:v[1],minCircleAltitude:v[2],worstResidual:v[4],reverseMismatch:v[5],
    peakRidgeHeight:v[6],minimumRidgeTravel:v[3],maxJump:v[7]};
}
function prepare(input=orchard,recipe=defaults,{fresh=false}={}){
  const card=structuredClone(input),spec=structuredClone(recipe);
  const shape=legacy.layout(card,spec);
  const common=commonFields(card),stocks=materialList(card);
  const reuse=!fresh&&equal(card,orchard)&&equal(spec,defaults);
  const data=reuse?loadTable():build(card,spec);
  check(data.local.length===shape.groups.length&&data.sweeps===shape.sweeps,'Layout mismatch');
  const {angles,controls}=spec;
  const order=new Map(controls.map((c,i)=>[c.id,i]));
  const failures=[];
  let total=1n,valid=1n,nominal=1n;
  const groups=data.local.map(({ix,entries},j)=>{
    assert.deepEqual(ix,shape.groups[j].ix);
    const lookup=new Map(),ids=ix.map(k=>controls[k].id);
    let n=0,pass=0;
    for(const e of entries){
      const issues=[];
      if(e.error) issues.push({stage:'nominal',error:e.error});
      else {
        n++;
        check(e.v.length===9,'Missing material result');
        e.v.slice(1).forEach((v,i)=>{if(typeof v==='string') issues.push({stage:'stock',...stocks[i],error:v})});
      }
      if(issues.length) failures.push({ids,stations:e.q,issues});
      else pass++;
      const key=JSON.stringify(e.q);
      check(!lookup.has(key),'Duplicated group');
      lookup.set(key,{...e,issues});
    }
    total*=BigInt(entries.length);valid*=BigInt(pass);nominal*=BigInt(n);
    return {ix,ids,lookup};
  });
  const summary={configurations:String(total),nominal:String(nominal),material:String(valid),groups:groups.length,
    localChecks:data.sweeps,cornerChecks:data.corners,reused:reuse,failures};
  function review(values){
    check(Array.isArray(values)&&values.length===controls.length&&values.every(Number.isFinite),'Station vector size or value');
    const local=[],blocked=[],h=new Array(values.length*angles.length);
    for(const group of groups){
      const q=group.ix.map(k=>values[k]),entry=group.lookup.get(JSON.stringify(q));
      check(entry,'Station outside indexed grid');
      if(entry.issues.length) blocked.push({ids:group.ids,stations:q,issues:entry.issues});
      else {
        local.push(entry);
        group.ix.forEach((k,i)=>{
          for(let j=0;j<angles.length;j++) h[k*angles.length+j]=entry.h[i*angles.length+j];
        });
      }
    }
    if(blocked.length) return {blocked:structuredClone(blocked)};
    return {stations:values.slice(),heights:h,nominal:measure(local,0,common,card.gap+2*card.cover),
      materials:stocks.map((stock,i)=>({...stock,screen:measure(local,i+1,common,stock.gap+2*card.cover)}))};
  }
  function verify(values) {
    const report=review(values);
    const design=variant(card,controls,values);
    let nominal;
    try{nominal=gate.inspect(design)}
    catch(e){
      const issue=problem(e);
      check(report.blocked?.some(g=>g.issues.some(i=>i.stage==='nominal')),'Unexpected full-card rejection '+issue);
      return {...status,accepted:false,issue,nominal:null,materials:null};
    }
    const materials=legacy.corners(design);
    if(report.blocked){
      check(!report.blocked.some(g=>g.issues.some(i=>i.stage==='nominal')),'Unexpected nominal pass');
      for(const m of materials) {
        const failed=report.blocked.some(g=>g.issues.some(i=>i.paper===m.paper&&i.gap===m.gap&&i.mount===m.mount));
        check(failed===Boolean(m.error),'Material decision mismatch');
      }
      return {...status,accepted:false,nominal,materials};
    }
    assert.deepEqual(report.nominal,nominal);
    assert.deepEqual(report.materials,materials);
    assert.deepEqual(report.heights,legacy.heights(design,angles,controls));
    return {...status,accepted:true,design,nominal,materials};
  }
  // Custom data has already paid for its local solves. When each group's
  // controls are contiguous, minimize its block in the original floating-
  // point accumulation order. Each suffix is monotone in its input. Resolve
  // even ties introduced by the final sqrt in original station order.
  const blocks=groups.filter(g=>g.ix.length).sort((a,b)=>a.ix[0]-b.ix[0]);
  const ordered=blocks.flatMap(g=>g.ix).every((i,k)=>i===k);
  const n=controls.length*angles.length;
  function choose(t){
    check(Array.isArray(t)&&t.length===n&&t.every(v=>Number.isFinite(v)&&v>=0&&v<=500),'Invalid target heights');
    if(!valid) return null;
    function add(sum,row,i){
      let offset=blocks[i].ix[0]*angles.length;
      for(const y of row.h) sum+=(y-t[offset++])**2;
      return sum;
    }
    function suffix(start,sum){
      for(let i=start;i<blocks.length;i++){
        let best=Infinity;
        for(const row of blocks[i].lookup.values()) if(!row.issues.length)
          best=Math.min(best,add(sum,row,i));
        sum=best;
      }
      return Math.sqrt(sum/n);
    }
    const score=suffix(0,0),q=[];
    let prefix=0;
    for(let i=0;i<blocks.length;i++) for(const row of blocks[i].lookup.values()){
      if(row.issues.length) continue;
      const sum=add(prefix,row,i);
      if(suffix(i+1,sum)===score){q.push(...row.q);prefix=sum;break}
    }
    check(q.length===controls.length,'Unresolved tie');
    const result=review(q);
    return {stations:q,heights:result.heights,rmseMm:score,nominal:result.nominal,materials:result.materials};
  }
  // Keep the existing ranker for the fast Orchard path and when a coupled
  // group has interleaved controls. Never change input order to force a split.
  let ranker;
  function select(targets){
    check(Array.isArray(targets)&&targets.length>0&&targets.length<=4096,'Use 1..4096 targets');
    if(!reuse&&ordered) return targets.map(choose);
    ranker??=legacy.compile(card,spec,{materials:true,fresh});
    check(ranker.summary.nominalSurvivors===String(nominal)&&ranker.summary.materialSurvivors===String(valid),
      'Batch and Pulse disagree on acceptance');
    return targets.map(t=>{
      const r=ranker.rank(t)[0];
      if(!r) return null;
      const result=review(r.stations);
      assert.deepEqual(result.heights,r.heights);
      return {...r,nominal:result.nominal,materials:result.materials};
    });
  }
  return {summary:structuredClone(summary),order:[...order.keys()],review,verify,select};
}
module.exports={build,loadTable,prepare,tableHash};
if(require.main===module) process.stdout.write(JSON.stringify(build())+'\n');
