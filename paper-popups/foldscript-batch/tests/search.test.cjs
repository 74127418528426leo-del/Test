'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {gate,orchard,partition,variant}=require('../sources.cjs');
const {compile,layout,heights,corners}=require('../index.cjs');
const {rank,factor}=require('../../foldscript-fast/grid.cjs');
const table=require('../orchard-map.cjs'),material=require('../materials.cjs');
const {requests}=require('../benchmark.cjs');
const {batch}=require('../run.cjs');
const {probe}=require('../probe.cjs');
const small={...orchard,parts:partition(orchard)[0]};
const spec=(...rows)=>({angles:[180],controls:rows.map(([id,...stations])=>({id,stations}))});
const score=(h,t)=>Math.sqrt(h.reduce((s,x,i)=>s+(x-t[i])**2,0)/h.length);
function exhaustive(card,recipe,materials=false) {
  const valid=[],rejected=[];
  const {controls,angles}=recipe;
  function walk(stations) {
    const c=controls[stations.length];
    if(c) return c.stations.forEach(x=>walk(stations.concat(x)));
    const draft=variant(card,controls,stations);
    try {gate.inspect(draft)}
    catch(e) {rejected.push(stations);return}
    if(materials&&corners(draft).some(x=>x.error)) {rejected.push(stations);return}
    valid.push({stations,heights:heights(draft,angles,controls)});
  }
  walk([]);
  return {valid,rejected};
}
function compare(card,recipe,targets,materials=false) {
  const idx=compile(card,recipe,{materials}),{valid,rejected}=exhaustive(card,recipe,materials);
  assert.equal(BigInt(idx.summary.configurations),BigInt(valid.length+rejected.length));
  assert.equal(Number(materials?idx.summary.materialSurvivors:idx.summary.nominalSurvivors),valid.length);
  for(const t of targets) {
    const ranked=valid.map(r=>({...r,rmseMm:score(r.heights,t)})).sort((a,b)=>a.rmseMm-b.rmseMm);
    assert.deepEqual(idx.rank(t),ranked.slice(0,1));
    assert.deepEqual(idx.rank(t,3),ranked.slice(0,3));
  }
  return idx;
}
test('rebuild every indexed success and failure with the pinned V5 code',()=>{
  assert.deepEqual(table.rebuild(),table.loadMap());
  assert.deepEqual(material.rebuild(),material.load());
  assert.equal(material.load().checks,496);
});
test('old 625-cell problem, exact top three and first material-confirmed winner',()=>{
  const job=require('../../foldscript-fast/grid.json');
  const recipe={angles:[job.angle],controls:job.controls.map(({id,stations})=>({id,stations}))};
  const t=job.controls.map(x=>x.targetHeight),original=rank(orchard,job);
  const idx=compile(orchard,recipe),r=idx.confirm(t),b=r.attempts.at(-1);
  assert.equal(idx.summary.nominalRejected,'125');
  assert.equal(idx.summary.nominalSurvivors,'500');
  const full=factor(orchard,job).rows.filter(r=>!r.rejected);
  const expect=full.map(({stations,heights})=>({stations,heights,rmseMm:score(heights,t)})).sort((a,b)=>a.rmseMm-b.rmseMm);
  assert.deepEqual(idx.rank(t,3),expect.slice(0,3));
  assert.deepEqual(b.stations,Object.values(original.selection.attachmentMm));
  assert.deepEqual(b.heights,original.selection.heightsMm);
  assert.equal(b.rmseMm,original.selection.rmseMm);
  assert.equal(b.nominal.reversePoses,721);
  assert.equal(b.nominal.angles,765);
  assert.equal(b.materials.filter(x=>x.screen).length,8);
});
test('unchanged moving parent permits separate branches, including failed stations',()=>{
  const s=spec(['AR3',13,14,37],['AL3',16,12,17]);
  const idx=compare(small,s,[[80,100],[90,88],[500,0]],true);
  assert.equal(idx.summary.groups,2);
  assert.equal(idx.summary.sweeps,6);
  assert.ok(idx.summary.localFailures.length);
});
test('moving parents remain coupled, even with interleaved controls and a bad land',()=>{
  const s=spec(['AL2',19,20],['AR3',13,15],['AL3',20,16,15]);
  const idx=compare(small,s,[[65,83,90],[69,85,89],[0,250,500]]);
  assert.deepEqual(idx.summary.components[0].controls,['AL2','AL3']);
  assert.equal(idx.summary.sweeps,8);
  assert.equal(layout(small,spec(['A',26,27],['AL3',15,16],['AR3',13,14])).sweeps,8);
});
test('several poses, unsorted stations, ties and near ties retain product order',()=>{
  const s=spec(['AR3',15,13,14],['AL3',17,15,16]);
  s.angles=[0,75,120,180];
  compare(small,s,[[2,51,75,83,2,60,79,90],[1,20,30,40,0,500,0,500]]);
  s.angles=[0];
  compare(small,s,[[2,2],[500,500]]);
  s.angles=[180];
  const a=[15,13].map(q=>heights(variant(small,s.controls,[q,16]),s.angles,s.controls)[0]);
  compare(small,s,[[.5*(a[0]+a[1]),500],[.5*(a[0]+a[1])+1e-13,500]]);
});
test('material filtering repairs the blocked first benchmark target without hiding faults',()=>{
  const {controls,angles,targets}=requests(),spec={controls,angles},t=targets[0];
  const n=compile(orchard,spec);
  const original=n.confirm(t);
  assert.equal(original.design,null);
  assert.equal(original.attempts.length,3);
  for(const r of original.attempts) assert.ok(r.materials.some(x=>x.error?.includes('Y-0 / W-0')));
  const m=compile(orchard,spec,{materials:true});
  assert.equal(m.summary.materialSurvivors,'20736');
  assert.equal(m.summary.materialRejected,'18144');
  const better=m.confirm(t);
  assert.deepEqual(better.attempts[0].stations,[15,17,12,17,16,19]);
  assert.equal(better.attempts[0].materials.filter(x=>x.screen).length,8);
  assert.ok(better.design);
  assert.equal(better.certified,false);
});
test('cache never crosses dimensions, angle, stock, source or data changes',()=>{
  const s=spec(['Y',18,19,20]);
  const idx=compile(orchard,s);
  assert.equal(idx.summary.reused,13);
  for(const other of [{...orchard,paper:.21},{...orchard,title:'Other source'}])
    assert.equal(compile(other,s).summary.reused,0);
  assert.equal(compile(orchard,{...s,angles:[9.2]}).summary.reused,0);
  assert.equal(compile(orchard,spec(['Y',26])).summary.reused,0);
  const before=idx.rank([140]);
  s.controls[0].stations[0]=142;
  idx.summary.components.length=0;
  idx.rank([140])[0].stations[0]=0;
  assert.deepEqual(idx.rank([140]),before);
});
test('all failed means no winner and no invented pass',()=>{
  const idx=compile(small,spec(['AL3',56,70]));
  assert.deepEqual(idx.rank([90]),[]);
  assert.equal(idx.confirm([90]).design,null);
  assert.equal(idx.summary.nominalSurvivors,'0');
});
test('a whole book with 11 controls uses only 66 nominal and 496 stock entries',()=>{
  const p=require('../plan.json'),r=batch(orchard,p,'rank');
  assert.equal(r.summary.nominalConfigurations,'362797056');
  assert.equal(r.summary.materialSurvivors,'37324800');
  assert.deepEqual(r.summary.reused,{local:66,corners:496});
  assert.equal(r.summary.action,'RANK ONLY');
  assert.equal(r.design,undefined);
  assert.equal(r.summary.cornersPassed,null);
  assert.equal(r.summary.inventionCredit,0);
});
test('reject unknown settings, unsafe input sizes, repeated controls and non-finite targets',()=>{
  const s=spec(['AL3',15,16]);
  for(const bad of [{...s,pass:true},{...s,angles:[90,90]},spec(['Q7',20]),spec(['AL3',1]),
    spec(['AL3',15,15]),spec(['AL3',14],['AL3',15])]) assert.throws(()=>compile(small,bad));
  const many=Array.from({length:46},(_,i)=>i+6);
  assert.throws(()=>compile(small,spec(['AL1',...many],['AL3',...many])),/coupled/);
  const idx=compile(small,s);
  for(const x of [[NaN],[Infinity],[501],[],[40,30]]) assert.throws(()=>idx.rank(x));
  assert.throws(()=>idx.rank([70],4));
});
test('same parentage under a new title and ID earns no originality',()=>{
  const card={...small,title:'Renamed design',id:'renamed'};
  const r=probe(card,[small]);
  assert.ok(r.repeatedFamilies.includes(small.id));
  assert.match(r.comparison.error,/Repeated mechanical family/);
  assert.equal(r.motion.curves[0].z.length,721);
  assert.equal(r.inventionCredit,0);
});
