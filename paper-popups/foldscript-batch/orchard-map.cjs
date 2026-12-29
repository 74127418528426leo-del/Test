'use strict';
const {isDeepStrictEqual}=require('node:util');
const path=require('node:path');
const {partition,orchard,gate,variant,model,source,check,pins}=require('./sources.cjs');
const digest='4228321a51d25a9b7b074c2125f093584f7d5cecbf3a19915ba60e51cdf4e5f0';
function rebuild() {
  const angles=[0,5,15,30,45,60,75,90,100,105,120,135,140,150,165,180];
  const lanes=partition(orchard).map(parts=>{
    const strip=parts.find(p=>p.id==='Y'||p.id.endsWith('L3'));
    const options=[-3,-2,-1,0,1,2].map(d=>{
      const q=strip.q+d,card=variant({...orchard,parts},[strip],[q]);
      try { gate.inspect(card) }
      catch(e) {
        if(e.constructor!==Error||e.code) throw e;
        return {q,error:e.message};
      }
      return {q,h:angles.map(a=>model.pose(card,a).joints[strip.id].tip[1])};
    });
    return {ids:parts.map(p=>p.id),id:strip.id,original:strip.q,options};
  });
  return {format:1,pins,angles,lanes};
}
function loadMap() {
  const r=source(path.join(__dirname,'orchard-map.json'));
  check(r.sha256===digest&&isDeepStrictEqual(r.data.pins,pins),'Stale Orchard table');
  return r.data;
}
// Reuse only a complete match to pinned Orchard geometry, grouping, successful
// and rejected stations and the requested angles. No interpolated heights.
function lookup(card,spec,groups) {
  if(!isDeepStrictEqual(card,orchard)) return null;
  const {angles,lanes}=loadMap();
  const slots=spec.angles.map(a=>angles.indexOf(a));
  if(slots.includes(-1)||groups.length!==lanes.length) return null;
  for(const [j,g] of groups.entries()) {
    const lane=lanes[j];
    if(!isDeepStrictEqual(g.parts.map(p=>p.id),lane.ids)||g.local.length>1) return null;
    if(g.local.length) {
      const c=g.local[0];
      if(c.id!==lane.id||!c.stations.every(q=>lane.options.some(v=>v.q===q))) return null;
    }
  }
  return (j,q)=>{
    const lane=lanes[j],pick=lane.options.find(r=>r.q===(q[0]??lane.original));
    if(pick.error) return {issue:pick.error};
    return {h:q.length?slots.map(k=>pick.h[k]):[]};
  };
}
module.exports={rebuild,loadMap,lookup,digest};
if(require.main===module) process.stdout.write(JSON.stringify(rebuild())+'\n');
