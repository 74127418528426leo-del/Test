'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {orchard,partition,plan,defaults,legacy,variant,gate,digest}=require('../bridge.cjs');
const {prepare,build,loadTable}=require('../reports.cjs');
const {review}=require('../run.cjs');
const {briefs}=require('../benchmark.cjs');
const small={...orchard,parts:partition(orchard)[0]};
const spec=(...rows)=>({angles:[90,135,180],controls:rows.map(([id,...stations])=>({id,stations}))});

test('regenerate the pinned nominal and material reports, including failed choices',()=>{
  const table=loadTable(),source=build();
  assert.equal(source.sweeps,66);assert.equal(source.corners,496);
  assert.deepEqual(table,source);
  const s=prepare().summary;
  assert.equal(s.configurations,'362797056');
  assert.equal(s.nominal,'167961600');
  assert.equal(s.material,'37324800');
  assert.ok(s.failures.some(g=>g.issues.some(e=>e.error.includes('Y-0 / W-0'))));
});
test('all 216 numeric reports agree with the retained reference digest',()=>{
  const ref=require('../results/benchmark.json'),t=briefs(),f=prepare(),answers=f.select(t);
  assert.equal(digest(t),ref.targetsSHA256);
  assert.equal(digest(answers),ref.numericReportsSHA256);
  assert.equal(answers.length*9,ref.matchingCompleteReports);
  const full=f.verify(answers[0].stations);
  assert.equal(full.accepted,true);
  assert.equal(full.certified,false);
  assert.equal(full.nominal.reversePoses,721);
  assert.equal(full.materials.length,8);
});
test('nominal collision and corner-only collision both trigger a direct rejection',()=>{
  const f=prepare(),q=plan.controls.map(c=>c.stations[3]);
  const bad=(id,value)=>q.map((x,i)=>plan.controls[i].id===id?value:x);
  for(const choices of [bad('BL3',13),bad('Y',18)]){
    assert.ok(f.review(choices).blocked.length);
    assert.equal(f.verify(choices).accepted,false);
  }
  assert.throws(()=>f.review(bad('Y',27)),/outside/);
  assert.throws(()=>f.review([NaN]));
});
test('changed data invalidates the table and insulated reports cannot be poisoned',()=>{
  const card=structuredClone(small),recipe=spec(['AL3',15,16],['AR3',14,15]);
  const f=prepare(card,recipe),q=[16,14],old=f.review(q);
  card.paper=9;recipe.controls[0].stations[0]=134;
  f.review(q).materials[0].screen.closure.maxTilt=0;
  f.summary.failures.length=0;
  assert.equal(f.summary.reused,false);
  assert.deepEqual(f.review(q),old);
  assert.equal(f.verify(q).accepted,true);
  assert.equal(f.summary.groups,2);
});
test('block minimization and interleaved groups agree with unpartitioned brute force',()=>{
  for(const s of [spec(['AR3',15,14],['AL2',20,19],['AL3',15,16]),
    spec(['AL2',19,20],['AR3',14,15],['AL3',15,16])]){
    const all=[];
    for(const i of s.controls[0].stations)for(const j of s.controls[1].stations)for(const k of s.controls[2].stations){
      const stations=[i,j,k],d=variant(small,s.controls,stations);
      try{gate.inspect(d)}catch{continue}
      if(legacy.corners(d).some(x=>x.error)) continue;
      all.push({stations,h:legacy.heights(d,s.angles,s.controls)});
    }
    assert.ok(all.length>1);
    const f=prepare(small,s);
    const targets=[all[0].h,all.at(-1).h,Array(9).fill(120),Array(9).fill(500)];
    for(const t of targets){
      const best=all.map(x=>({...x,score:Math.sqrt(x.h.reduce((n,v,p)=>n+(v-t[p])**2,0)/t.length)})).sort((a,b)=>a.score-b.score)[0];
      const got=f.select([t])[0];
      assert.deepEqual(got.stations,best.stations);assert.equal(got.rmseMm,best.score);
    }
  }
});
test('preserve input order at closure ties and fail closed on invalid plans',()=>{
  const recipe=spec(['AL3',17,16,15]);recipe.angles=[0];
  const f=prepare(small,recipe);
  assert.deepEqual(f.select([[500]])[0].stations,[17]);
  assert.throws(()=>f.select([[-1]]));
  assert.throws(()=>f.select([[NaN]]));
  assert.throws(()=>review('screen',orchard,{...plan,certified:true}));
  const none=spec(['AL3',120,130]);
  const r=review('review',small,{...none,targets:[[1,2,3]]});
  assert.equal(r.summary.action,'BLOCKED');assert.equal(r.design,undefined);
});
test('screen mode produces no candidate and records no whole-card credit',()=>{
  const r=review('screen',orchard,plan);
  assert.equal(r.design,undefined);
  assert.equal(r.summary.fullCornersPassed,null);
  assert.equal(r.summary.wholeCardsReplayed,0);
});
