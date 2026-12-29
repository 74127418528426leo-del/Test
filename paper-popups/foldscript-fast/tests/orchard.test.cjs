'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {batch,orchard,vary,partition,inspect}=require('../orchard.cjs');
const {factor,variant}=require('../grid.cjs');
const spec=require('../grid.json');
test('changing one attachment reuses only truly unchanged groups',()=>{
  const m=batch(),a=partition(orchard);
  assert.equal(a.length,11);
  assert.deepEqual(m.evaluate(orchard),inspect(orchard));
  const card=vary(orchard,'Y',21.5);
  assert.deepEqual(m.evaluate(card),inspect(card));
  assert.equal(m.stats.reusedGroups,10);
  const q={...card,paper:.22};
  assert.deepEqual(m.evaluate(q),inspect(q));assert.equal(m.stats.reusedGroups,10);
  assert.throws(()=>m.evaluate(vary(orchard,'Y',16)),/Overlap/);
  assert.throws(()=>m.evaluate({...q,certified:true}));
});
test('the 625-way product includes every failed case. No controls vanish',()=>{
  const r=factor(orchard,spec);
  assert.deepEqual([r.groups,r.sweeps,r.rows.length],[11,27,625]);
  assert.equal(r.rows.filter(x=>x.rejected).length,125);
  assert.equal(new Set(r.rows.map(x=>x.stations.join(','))).size,625);
  for(const i of [0,48,624]){
    const e=r.rows[i],s=variant(orchard,spec.controls,e.stations);
    if(e.rejected)assert.throws(()=>inspect(s));else assert.deepEqual(e.report,inspect(s));
  }
});
test('controllers sharing a parent lane are solved as one local product',()=>{
  const t={angle:90,controls:[{id:'AL3',stations:[15,16],targetHeight:89},{id:'AR3',stations:[14,15],targetHeight:84}]};
  const r=factor(orchard,t);
  assert.equal(r.sweeps,14);
  for(const e of r.rows){
    const s=variant(orchard,t.controls,e.stations);
    if(e.rejected)assert.throws(()=>inspect(s));else assert.deepEqual(e.report,inspect(s));
  }
});
test('untrusted batch controls cannot bypass model checks',()=>{
  for(const bad of [{...spec,hidden:true},{...spec,angle:185},{...spec,controls:[spec.controls[0],spec.controls[0]]},
    {...spec,controls:[{...spec.controls[0],id:'ghost'}]},{...spec,controls:[{...spec.controls[0],stations:[14,14]}]}])
    assert.throws(()=>factor(orchard,bad));
});
