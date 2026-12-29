'use strict';
// Material screening remains separate from the nominal index. No cached
// result can be used to confirm a finalist.
const path=require('node:path');
const {gate,orchard,variant,check,source}=require('./sources.cjs');
const table=require('./orchard-map.cjs');
const digest='f1c06f18ef732304b2c7af0c9ed14b93afc34058b2db56a1519b34da7a52eb1e';
function corners(card) {
  const cases=[];
  for(const dp of [-.02,.02]) for(const dg of [-.1,.1]) for(const dm of [-.03,.03]) {
    const material={paper:card.paper+dp,gap:card.gap+dg,mount:card.mount+dm};
    try {cases.push({...material,screen:gate.inspect({...card,...material})})}
    catch(e) {
      if(e.constructor!==Error||e.code) throw e;
      cases.push({...material,error:e.message});
    }
  }
  return cases;
}
function issues(card) {
  return corners(card).filter(x=>x.error);
}
function rebuild() {
  const {lanes}=table.loadMap(),failures=[];
  let checks=0;
  for(const lane of lanes) {
    const parts=orchard.parts.filter(p=>lane.ids.includes(p.id));
    for(const o of lane.options) {
      if(o.error) continue;
      const design=variant({...orchard,parts},[lane],[o.q]);
      const faults=issues(design);
      checks+=8;
      if(faults.length) failures.push({id:lane.id,q:o.q,faults});
    }
  }
  return {nominalMap:table.digest,checks,failures};
}
function load() {
  const {sha256,data}=source(path.join(__dirname,'materials.json'));
  check(sha256===digest&&table.digest===data.nominalMap,'Stale material table');
  return data;
}
function lookup() {
  const {lanes}=table.loadMap(),{failures}=load();
  return (j,q)=>{
    const lane=lanes[j];
    return failures.find(r=>r.id===lane.id&&r.q===(q[0]??lane.original))?.faults??[];
  };
}
if(require.main===module) process.stdout.write(JSON.stringify(rebuild(),null,2)+'\n');
module.exports={load,rebuild,corners,issues,lookup,digest};
