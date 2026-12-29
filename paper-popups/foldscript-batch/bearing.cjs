'use strict';
const {performance}=require('node:perf_hooks');
const {fast:f,calibration,check,status,hash}=require('./sources.cjs');
const EPS=1e-7;
const tolerances=[.001,.005,.01,.02];
const directions=[[1,0],[-1,0],[0,1],[0,-1],[1,1],[1,-1],[-1,1],[-1,-1]];
const actual=(v,bias)=>Math.hypot(v[2]-v[0],4-v[3]-v[1])+bias;

// If each component of the translation error is <= e, its norm is <= sqrt(2)e.
// The change in radius of either rigid link cannot exceed that norm.
// This test can disprove an endpoint. It cannot prove reachability or contact.
function bound(input) {
  const s=f.settings(input);
  let largest=0,link=null,end=null;
  for(const [i,v] of s.links.entries()) {
    const [y,z,b,k]=v,L=actual(v,s.lengthOffsets[i]);
    check(L>0,'Nonpositive length');
    const closed=Math.abs(s.lengthOffsets[i]);
    const open=Math.abs(Math.hypot(-.2-b-y,k-z)-L);
    if(Math.max(closed,open)>largest) {
      largest=Math.max(closed,open);
      link=i;end=open>closed?'open':'closed';
    }
  }
  // Guard for roundoff in this bounded, millimetre-scale model. Ambiguous
  // cases always go to the pinned solver, including tangencies.
  const lowerBoundMm=Math.max(0,(largest-1e-10)/Math.SQRT2);
  return {impossible:lowerBoundMm>EPS,lowerBoundMm,link,end};
}
function fit(input,i,L) {
  const s=f.settings(input);
  check((i===0||i===1)&&Number.isFinite(L)&&L>0,'Need link 0 or 1 and positive measured length');
  const [a,h,b,k]=s.links[i];
  const dy=(-.2-b)-b,dz=k-(4-k),d=Math.hypot(dy,dz);
  check(d>1e-12&&L>=d/2,'Link cannot span the two bearing locations');
  const r=Math.sqrt(L*L-d*d/4);
  const midY=(b+(-.2-b))/2,midZ=((4-k)+k)/2;
  const roots=[1,-1].map(sign=>[midY-sign*r*dz/d,midZ+sign*r*dy/d]);
  roots.sort((u,v)=>Math.hypot(u[0]-a,u[1]-h)-Math.hypot(v[0]-a,v[1]-h));
  const [y,z]=roots[0];
  s.links[i]=[y,z,b,k];
  s.lengthOffsets[i]=0;
  check(Math.abs(actual(s.links[i],0)-L)<1e-10&&Math.abs(Math.hypot(-.2-b-y,k-z)-L)<1e-10,
    'Fitted bearing changed the link length');
  return f.settings(s);
}
function cases() {
  const fitted=[],misplaced=[];
  for(const field of ['baseY','baseZ','rearY','rearDepth']) for(const i of [0,1]) for(const delta of [-.05,.05]) {
    const {model}=calibration.matchEndpoints(f.shift({},i,field,delta),i,field);
    for(const residual of [-.01,.01]) {
      const physical=f.shift(model,i,'length',residual);
      const length=actual(physical.links[i],physical.lengthOffsets[i]);
      const settings=fit(physical,i,length);
      const id=fitted.length;
      fitted.push({id,field,linkIndex:i,delta,residual,length,settings});
      for(const tolerance of tolerances) for(const [x,y] of directions) {
        const dy=x*tolerance,dz=y*tolerance;
        const test=f.shift(f.shift(settings,i,'baseY',dy),i,'baseZ',dz);
        check(Math.abs(actual(test.links[i],test.lengthOffsets[i])-length)<1e-10,'Length drift');
        misplaced.push({case:id,linkIndex:i,tolerance,dy,dz,settings:test});
      }
    }
  }
  return {fitted,misplaced};
}
function endpoints(engine) {
  const c=engine.pose(0),o=engine.pose(180);
  if(c.error||o.error) return null;
  return Math.max(Math.abs(c.origin[0]),Math.abs(c.origin[1]-4),Math.abs(o.origin[0]+.2),Math.abs(o.origin[1]));
}
function replay(settings) {
  const engine=f.compile(settings);
  let failed=0,unsolved=0,contacts=0,first=null,maxOverlap=0;
  for(const [leg,angles] of Object.entries(f.cycles)) for(const angle of angles) {
    const p=engine.pose(angle);
    if(p.error) unsolved++;
    if(p.hits.length) contacts++;
    if(p.error||p.hits.length) {
      failed++;
      first??={leg,angle,issue:p.error||p.hits[0]};
      for(const hit of p.hits) maxOverlap=Math.max(hit[2],maxOverlap);
    }
  }
  const closure=f.inspectClosure(engine),endpointError=endpoints(engine);
  return {failed,unsolved,contacts,first,maxOverlap,endpointError,stopClearance:closure.stopClearanceMm,
    registration:closure.registrationMm,exposed:closure.exposed,sideOpeningMm:closure.sideOpeningMm,
    spineBreakMm:closure.spineBreakMm,stackMm:closure.stackMm};
}
function decide(input) {
  const proof=bound(input);
  if(proof.impossible) return {...status,proof,action:'REJECT ENDPOINT',contacts:null,poses:0};
  const decision=f.evaluate(input),endpointError=endpoints(f.compile(input));
  const first=Object.values(decision.cycle).find(c=>c.failed)?.first_failure[0]??null;
  const result={...decision,endpointError,first};
  return {...status,proof,result,action:endpointError===null||endpointError>EPS?
    'REJECT ENDPOINT':decision.decision,errors:decision.errors,poses:2162};
}
function sweep(mode='screen') {
  check(['screen','audit'].includes(mode),'Expected screen or audit');
  const t=performance.now();
  const {fitted,misplaced}=cases();
  const rows=[];
  let skipped=0;
  for(const {settings,...params} of [...fitted,...misplaced]) {
    const proof=bound(settings);
    const result=(mode==='audit'||!proof.impossible)?replay(settings):null;
    if(!result) skipped++;
    if(result&&result.endpointError!==null) {
      check(proof.lowerBoundMm<=result.endpointError+1e-10,'Invalid endpoint bound');
      check(!proof.impossible||result.endpointError>EPS,'False rejection');
    }
    rows.push({...params,proof,result});
  }
  const counts=[0,...tolerances].map(mm=>{
    const a=rows.filter(r=>(r.tolerance??0)===mm);
    const done=a.filter(x=>x.result);
    return {mm,cases:a.length,boundRejects:a.filter(x=>x.proof.impossible).length,
      replays:done.length,collisionCases:done.length?done.filter(x=>x.result.contacts).length:null,
      unsolvedCases:done.length?done.filter(x=>x.result.unsolved).length:null,
      endpointFailures:a.filter(x=>x.proof.impossible||x.result.endpointError===null||x.result.endpointError>EPS).length,
      firstContact:done.find(x=>x.result.contacts)?.result.first??null};
  });
  return {summary:{...status,mode,criterionMm:EPS,cases:rows.length,skipped,replays:rows.length-skipped,
    posesPerReplay:2162,counts,decisionsSHA256:hash(JSON.stringify(rows.map(x=>x.proof.impossible||
      x.result.endpointError===null||x.result.endpointError>EPS))),elapsedMs:performance.now()-t,
    warning:'Exact endpoint criterion only. Untested contacts are null. The 0.50 mm side opening and 4.30 mm spine break remain at nominal fit. No physical measurements.'},rows};
}
module.exports={bound,fit,cases,endpoints,replay,decide,sweep};
