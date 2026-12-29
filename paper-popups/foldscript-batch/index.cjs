'use strict';
const {model,gate,check,exact,partition,variant,status} = require('./sources.cjs');
const {pose}=model;
const count = items => items.reduce((n,x)=>n*BigInt(x.stations.length),1n);

function layout(card, spec) {
  gate.validate(card);
  exact(spec,'angles controls');
  const {angles,controls}=spec;
  check(Array.isArray(angles)&&angles.length>=1&&angles.length<=37&&
    angles.every((x,i)=>Number.isFinite(x)&&x>=0&&x<=180&&(!i||x>angles[i-1])), 'Use 1..37 increasing book angles');
  check(Array.isArray(controls)&&controls.length>=1&&controls.length<=20,'Use 1..20 controls');
  const used=new Set();
  for(const c of controls) {
    exact(c,'id stations');
    check(!used.has(c.id)&&card.parts.some(p=>p.id===c.id),'Unknown or repeated strip');
    used.add(c.id);
    const a=c.stations;
    check(Array.isArray(a)&&a.length>=1&&a.length<=2000&&new Set(a).size===a.length&&
      a.every(x=>Number.isFinite(x)&&x>=5&&x<=150),'Use distinct stations in [5,150] mm');
  }

  // A changed q moves that strip and ALL its descendants. Include both full
  // envelopes and tape lands. V5 permits an epsilon on stock boundaries.
  const groups=[];
  for(const lane of partition(card)) {
    const owner=new Map(), pools=[];
    for(const p of lane) {
      let root=owner.get(p.parent);
      if(!root&&used.has(p.id)) {
        root={left:p.x,right:p.x+p.w};
        pools.push(root);
      }
      if(root) {
        owner.set(p.id,root);
        root.left=Math.min(root.left,p.x);
        root.right=Math.max(root.right,p.x+p.w);
      }
    }
    // Never split two moving subtrees which might touch. Unchanged ancestors
    // still move with the cover, so keep them in every local V5 inspection.
    let end=-Infinity, bucket=-1;
    for(const root of pools.sort((a,b)=>a.left-b.left)) {
      if(root.left>end+1e-6) bucket++;
      root.bucket=bucket;
      end=Math.max(end,root.right);
    }
    for(let j=0;j<=Math.max(0,bucket);j++) {
      const parts=lane.filter(p=>!owner.has(p.id)||owner.get(p.id).bucket===j);
      const ix=controls.flatMap((c,i)=>owner.get(c.id)?.bucket===j?[i]:[]);
      groups.push({parts,ix,local:ix.map(i=>controls[i])});
    }
  }
  check(groups.reduce((n,g)=>n+g.ix.length,0)===controls.length,'Missing dependency');
  const sweeps=groups.reduce((n,g)=>n+count(g.local),0n);
  check(sweeps<=2000n,'More than 2000 coupled local configurations. Narrow the grid.');
  return {groups,sweeps:Number(sweeps)};
}
function enumerate(controls,fn,i=0,q=[],order=[]) {
  if(i===controls.length) return fn(q.slice(),order.slice());
  controls[i].stations.forEach((x,j)=>{q[i]=x;order[i]=j;enumerate(controls,fn,i+1,q,order)});
}
function plainProblem(e) {
  if(!(e instanceof Error)||e.constructor!==Error||e.code) throw e;
  return e.message;
}
const {corners}=require('./materials.cjs');
function heights(card,angles,controls) {
  const frames=angles.map(a=>pose(card,a));
  return controls.flatMap(c=>frames.map(f=>f.joints[c.id].tip[1]));
}
function compile(input, recipe, {fresh=false,materials=false}={}) {
  const card=structuredClone(input), spec=structuredClone(recipe);
  const {groups,sweeps}=layout(card,spec);
  const {controls,angles}=spec, stride=angles.length;
  const lookup=fresh?null:require('./orchard-map.cjs').lookup(card,spec,groups);
  const total=count(controls), failures=[], active=[];
  const stocks=materials&&lookup?require('./materials.cjs').lookup():null;
  const materialFailures=[];
  let feasible=1n,nominal=1n,cornerChecks=0;
  for(const [j,g] of groups.entries()) {
    const options=[];
    enumerate(g.local,(q,order)=>{
      if(lookup) {
        const result=lookup(j,q);
        if(result.issue) failures.push({controls:g.local.map(c=>c.id),stations:q,issue:result.issue});
        else options.push({q,order,h:result.h});
        return;
      }
      const local=variant({...card,parts:g.parts},g.local,q);
      try {gate.inspect(local)}
      catch(e) {
        failures.push({controls:g.local.map(c=>c.id),stations:q,issue:plainProblem(e)});
        return;
      }
      options.push({q,order,h:heights(local,angles,g.local)});
    });
    nominal*=BigInt(options.length);
    const eligible=!materials?options:options.filter(({q})=>{
      const faults=stocks?stocks(j,q):require('./materials.cjs').issues(variant({...card,parts:g.parts},g.local,q));
      cornerChecks+=8;
      if(faults.length) materialFailures.push({controls:g.local.map(c=>c.id),stations:q,faults});
      return !faults.length;
    });
    feasible*=BigInt(eligible.length);
    if(g.ix.length) active.push({ix:g.ix,options:eligible});
  }
  const summary={sweeps:lookup?0:sweeps,reused:lookup?sweeps:0,groups:groups.length,configurations:String(total),nominalSurvivors:String(nominal),
    nominalRejected:String(total-nominal),localFailures:failures,materialFailures,
    materialSurvivors:materials?String(feasible):null,materialRejected:materials?String(nominal-feasible):null,
    cornerSweeps:stocks?0:cornerChecks,cornerReused:stocks?cornerChecks:0,components:active.map(g=>({
      controls:g.ix.map(i=>controls[i].id),valid:g.options.length
    }))};
  const width=controls.length*stride;
  const simple=active.every(g=>g.ix.length===1);
  if(simple) active.sort((a,b)=>a.ix[0]-b.ix[0]);
  function rank(target,k=1) {
    check(Array.isArray(target)&&target.length===width&&target.every(x=>Number.isFinite(x)&&x>=0&&x<=500),
      'Expected '+width+' target heights in [0,500] mm, strip first then angle');
    check(Number.isInteger(k)&&k>=1&&k<=3,'Return 1..3 finalists');
    if(!feasible) return [];
    if(simple&&k===1) return [nearest(active,controls.length,stride,target)];
    return bounded(active,controls.length,stride,target,k);
  }
  // No caller-provided station lists, cached winners or verdicts are trusted.
  function confirm(target) {
    const attempts=[];
    let first=rank(target);
    for(let i=0;i<3&&i<first.length;i++) {
      const row=first[i],design=variant(card,controls,row.stations);
      const nominal=gate.inspect(design);
      const h=heights(design,angles,controls);
      check(h.every((x,j)=>x===row.heights[j]),'Full-card height mismatch');
      const trials=corners(design);
      attempts.push({...row,nominal,materials:trials});
      if(trials.every(x=>x.screen)) return {...status,attempts,design};
      check(!materials,'Local and whole-card material results disagree. Stop for review.');
      if(i===0) first=rank(target,3);
    }
    return {...status,attempts,design:null};
  }
  return {summary,rank,confirm};
}
// Evaluate the same additions and square root in the same order as Fast.
// This matters when two different station choices round to a tie.
function rms(h,t) {
  let s=0;
  for(let i=0;i<h.length;i++) s+=(h[i]-t[i])**2;
  return Math.sqrt(s/h.length);
}
function nearest(groups,n,stride,target) {
  // One independent height per group. For more than one angle, use the
  // general bound below so rounded block sums cannot alter a tie.
  if(stride!==1) return bounded(groups,n,stride,target,1)[0];
  const h=new Array(n), stations=new Array(n), picks=new Array(n);
  for(const g of groups) {
    const i=g.ix[0],wanted=target[i];
    let q=0,min=Infinity;
    for(let j=0;j<g.options.length;j++) {
      const d=(g.options[j].h[0]-wanted)**2;
      if(d<min) {q=j;min=d}
    }
    h[i]=g.options[q].h[0];stations[i]=g.options[q].q[0];picks[i]=[g,q];
  }
  const score=rms(h,target);
  // Monotonic addition of nonnegative terms makes the independent minima
  // globally optimal. Resolve even sub-ulp ties in original product order.
  for(let i=0;i<n;i++) {
    const [g,q]=picks[i],before=h[i];
    for(let j=0;j<q;j++) {
      h[i]=g.options[j].h[0];
      if(rms(h,target)===score) {stations[i]=g.options[j].q[0];break}
      h[i]=before;
    }
  }
  return {stations,heights:h,rmseMm:score};
}
function cmp(a,b) {
  if(a.rmseMm!==b.rmseMm) return a.rmseMm-b.rmseMm;
  for(let i=0;i<a.order.length;i++) if(a.order[i]!==b.order[i]) return a.order[i]-b.order[i];
  return 0;
}
function bounded(groups,n,stride,target,k) {
  const results=[],stations=new Array(n),order=new Array(n).fill(0),h=new Array(n*stride);
  // Per-coordinate minima are optimistic even if no single coupled option
  // attains them together. Never use approximate summed group scores to prune.
  const rows=groups.map(g=>{
    const pos=g.ix.flatMap(i=>Array.from({length:stride},(_,a)=>i*stride+a));
    const low=pos.map(()=>Infinity);
    const opts=g.options.map(opt=>{
      let cost=0;
      for(let j=0;j<pos.length;j++) {
        const d=(opt.h[j]-target[pos[j]])**2;
        if(d<low[j]) {low[j]=d;h[pos[j]]=opt.h[j]}
        cost+=d;
      }
      return {opt,cost};
    }).sort((a,b)=>a.cost-b.cost);
    return {...g,pos,opts};
  }).sort((a,b)=>b.pos.length-a.pos.length);
  // For contiguous blocks, the minimum possible running sum at the next
  // block is a monotone function of the incoming sum. Tighten the lower bound
  // by keeping each angle of a strip together, in exact accumulation order.
  const contiguous=rows.every((r,j)=>r.ix.length===1&&r.ix[0]===j);
  function blockMinimum(depth) {
    let sum=0;
    for(let i=0;i<depth*stride;i++) sum+=(h[i]-target[i])**2;
    for(let j=depth;j<rows.length;j++) {
      let best=Infinity;
      for(const {opt} of rows[j].opts) {
        let s=sum;
        for(let a=0;a<stride;a++) s+=(opt.h[a]-target[j*stride+a])**2;
        if(s<best) best=s;
      }
      sum=best;
    }
    return Math.sqrt(sum/h.length);
  }
  let visits=0;
  function visit(depth) {
    if(++visits>1000000) throw Error('Exact ranking budget exhausted. Narrow the coupled grid.');
    const rmseMm=contiguous?blockMinimum(depth):rms(h,target);
    if(results.length===k && cmp({order,rmseMm},results[k-1])>=0) return;
    if(depth===rows.length) {
      results.push({order:order.slice(),stations:stations.slice(),heights:h.slice(),rmseMm});
      results.sort(cmp);
      if(results.length>k) results.pop();
      return;
    }
    const {ix,pos,opts}=rows[depth],low=pos.map(i=>h[i]);
    for(const {opt} of opts) {
      for(let i=0;i<ix.length;i++) {order[ix[i]]=opt.order[i];stations[ix[i]]=opt.q[i]}
      for(let i=0;i<pos.length;i++) h[pos[i]]=opt.h[i];
      visit(depth+1);
    }
    for(const i of ix) order[i]=0;
    pos.forEach((j,i)=>{h[j]=low[i]});
  }
  visit(0);
  return results.map(({order,...row})=>row);
}
module.exports={compile,layout,corners,heights};
