'use strict';
// Search ordinary V5 controls for the closest trajectory. Precompute only the
// comparison family. The candidate's geometry and target are evaluated anew.
const {gate,legacy,model,check,exact,problem,status}=require('./bridge.cjs');
const relay=require('./relay.cjs');
const angles=Array.from({length:37},(_,i)=>5*i);
function validate(card,grid){
  gate.validate(card);
  exact(grid,'driver ids stations lengths');
  const ids=new Set(card.parts.map(x=>x.id));
  check(ids.has(grid.driver)&&Array.isArray(grid.ids)&&grid.ids.length>=1&&grid.ids.length<=32&&
    new Set(grid.ids).size===grid.ids.length&&grid.ids.includes(grid.driver)&&grid.ids.every(id=>ids.has(id)),
    'Use distinct observed strips including the driver');
  for(const [a,lo,hi] of [[grid.stations,5,150],[grid.lengths,16,115]])
    check(Array.isArray(a)&&a.length>0&&new Set(a).size===a.length&&a.every(x=>Number.isFinite(x)&&x>=lo&&x<=hi),'Invalid grid');
  const size=grid.stations.length*grid.lengths.length;
  check(size<=10000&&size*grid.ids.length<=80000,'Limit control grid to 10000 pairs and 80000 observed strips');
}
function design(card,id,q,L){
  return {...card,parts:card.parts.map(p=>p.id===id?relay.sized(p,L,q):p)};
}
function trajectory(card,ids,change){
  const out=new Float64Array(ids.length*angles.length*2);
  const d=change?relay.prepare(card,change):null;
  let j=0;
  for(const t of angles){
    const f=d?relay.section(card,t,d):model.pose(card,t);
    for(const id of ids){
      const tip=f.joints[id].tip;
      out[j++]=tip[0];out[j++]=tip[1];
    }
  }
  check(out.every(Number.isFinite),'Nonfinite trajectory');
  return out;
}
function prepare(input,recipe){
  const card=structuredClone(input),grid=structuredClone(recipe);
  validate(card,grid);
  const rows=[],failures=[];
  for(const q of grid.stations)for(const L of grid.lengths){
    const d=design(card,grid.driver,q,L);
    try {
      gate.validate(d);
      rows.push({q,L,z:trajectory(d,grid.ids)});
    }catch(e){failures.push({q,L,issue:problem(e)})}
  }
  const count=grid.ids.length*angles.length;
  // Nonnegative squared distances make prefix RMS (with the final
  // denominator) a lower bound. Preserve the first row on an exact tie.
  function nearest(change,skip=new Set()){
    const target=trajectory(card,grid.ids,change);
    let rmseMm=Infinity,index=-1;
    outer:for(let i=0;i<rows.length;i++){
      if(skip.has(i)) continue;
      const {z}=rows[i];
      let sum=0;
      for(let j=0;j<z.length;j+=2){
        const dy=z[j]-target[j],dz=z[j+1]-target[j+1];
        sum+=dy*dy+dz*dz;
        if((j&31)===30&&Math.sqrt(sum/count)>=rmseMm) continue outer;
      }
      const r=Math.sqrt(sum/count);
      if(r<rmseMm){index=i;rmseMm=r}
    }
    if(index<0) return null;
    const {q,L}=rows[index];
    return {index,q,L,rmseMm};
  }
  // Only the caller's selected proposal needs a new full review. Rejections
  // remain visible even if a later control passes all stock cases.
  function review(change){
    const skip=new Set(),rejected=[];
    let closest=null;
    for(let i=0;i<20;i++){
      const r=nearest(change,skip);
      if(!r) break;
      skip.add(r.index);
      const d=design(card,grid.driver,r.q,r.L);
      let nominal;
      try {nominal=gate.inspect(d)}
      catch(e){rejected.push({...r,reason:problem(e)});continue}
      const materials=legacy.corners(d);
      if(materials.some(m=>m.error)) {rejected.push({...r,failures:materials.filter(m=>m.error)});continue}
      closest={...r,nominal,materials};break;
    }
    return {...status,closest,rejected,scope:'At most the nearest 20 grid points. No conclusion about global novelty.'};
  }
  return {nearest,review,summary:{tested:rows.length+failures.length,valid:rows.length,
    observationsPerRow:count,bytes:rows.length*count*16,failures}};
}
module.exports={angles,validate,design,trajectory,prepare};
