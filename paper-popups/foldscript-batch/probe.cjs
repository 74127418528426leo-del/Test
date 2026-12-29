'use strict';
const {status,model,gate,study,orchard,control}=require('./sources.cjs');
const {corners}=require('./materials.cjs');
function attempt(fn) {
  try {return fn()} catch(e) {
    if(e.constructor!==Error||e.code) throw e;
    return {error:e.message};
  }
}
// Measure an event along a causal path, never across unrelated background
// strips. A peak is a sampled maximum. The metric does not grade originality.
function motion(card) {
  const frames=Array.from({length:721},(_,i)=>{
    const p=model.pose(card,i/4);
    return card.parts.map(x=>p.joints[x.id].tip[1]);
  });
  const curves=card.parts.map((p,k)=>{
    const z=frames.map(f=>f[k]);
    const peak=Math.max(...z);
    return {id:p.id,parent:p.parent,z,peakAt:z.indexOf(peak)/4,peak,at180:z.at(-1)};
  });
  const byId=new Map(curves.map(c=>[c.id,c]));
  let best=null;
  for(const child of curves) {
    for(let p=byId.get(child.parent);p;p=byId.get(p.parent)) {
      let a=0;
      for(let i=1;i<frames.length;i++) {
        if(p.z[i]>=p.z[i-1]||child.z[i]<=child.z[i-1]) {a=i;continue}
        const drop=p.z[a]-p.z[i],rise=child.z[i]-child.z[a],score=Math.min(drop,rise);
        if(score>1e-7&&(!best||score>best.balancedMm)) best={falling:p.id,rising:child.id,
          from:a/4,to:i/4,dropMm:drop,riseMm:rise,balancedMm:score};
      }
    }
  }
  return {sampleStepDegrees:.25,strongestOpposedHeight:best,curves};
}
function probe(card,extra=[]) {
  gate.validate(card);
  const earlier=[orchard,control(),...extra];
  for(const previous of earlier) gate.validate(previous);
  const screen=attempt(()=>gate.inspect(card));
  const result={...status,id:card.id,screen,comparedTo:earlier.map(c=>c.id),
    limits:'Preliminary comparison set only. Run the official study with all prior submissions. No physical inference.'};
  if(screen.error) return result;
  const reference=earlier.flatMap(d=>study.profiles(d).map(p=>({...p,design:d.id})));
  const nearest=study.profiles(card).map(c=>{
    let best=null;
    for(const p of reference) {
      const rmsDegrees=study.distance(c,p);
      if(!best||rmsDegrees<best.rmsDegrees) best={design:p.design,strip:p.id,rmsDegrees};
    }
    return {id:c.id,excursionMm:c.excursion,points:c.points,closest:best};
  });
  const family=study.skeleton(card).family;
  return {...result,materials:corners(card),family,
    repeatedFamilies:earlier.filter(d=>study.skeleton(d).family===family).map(d=>d.id),
    comparison:attempt(()=>study.qualify(card,earlier)),nearest,motion:motion(card)};
}
module.exports={probe,motion};
