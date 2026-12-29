'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {bound,fit,cases,decide,sweep,endpoints}=require('../bearing.cjs');
const {fast}=require('../sources.cjs');

test('the necessary endpoint test never approves impossible hardware or missing walls',()=>{
  assert.equal(bound({}).impossible,false);
  assert.equal(decide({}).action,'RESEARCH BLOCKED');
  const original=decide({fullSpine:true});
  assert.ok(original.errors.includes('interference or unsolved pose'));
  assert.ok(original.result.first.hits.length);
  assert.equal(original.result.closure.spineBreakMm,0);
  const off=decide(fast.shift({},0,'baseY',-.05));
  assert.equal(off.action,'REJECT ENDPOINT');
  assert.equal(off.contacts,null);
  assert.equal(off.poses,0);
  assert.equal(off.certified,false);
});
test('bounds near the threshold and a nondefault link are conservative',()=>{
  assert.equal(bound(fast.shift({},1,'length',1e-7)).impossible,false);
  assert.throws(()=>fit({},1,.01),/cannot span/);
  assert.throws(()=>bound({railHeight:0}));
  assert.throws(()=>bound({pass:true}));
  let seed=140;
  for(let i=0;i<240;i++) {
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    const settings=fast.shift({},i%2,['baseY','rearDepth','rearY','baseZ','length'][i%5],(seed/4294967296-.5)*.14);
    const proof=bound(settings),error=endpoints(fast.compile(settings));
    if(error!==null) assert.ok(proof.lowerBoundMm<=error+1e-10);
  }
});
test('all perturbations keep the original length and use distinct directions',()=>{
  const {fitted,misplaced}=cases();
  assert.equal(fitted.length,32);
  assert.equal(misplaced.length,1024);
  assert.equal(new Set(misplaced.map(r=>[r.case,r.dy,r.dz].join('/'))).size,1024);
  for(const r of misplaced) {
    const i=r.linkIndex,[y,z,b,k]=r.settings.links[i];
    const physical=Math.hypot(b-y,4-k-z)+r.settings.lengthOffsets[i];
    assert.ok(Math.abs(physical-fitted[r.case].length)<1e-10);
  }
});
test('full 1,056-case replay retains collisions and agrees with all rapid decisions',()=>{
  const quick=sweep('screen'),full=sweep('audit');
  assert.equal(quick.summary.skipped,1024);
  assert.equal(full.summary.skipped,0);
  assert.deepEqual(full.summary.counts.map(x=>x.collisionCases),[0,128,128,153,224]);
  assert.equal(quick.summary.counts[1].collisionCases,null);
  assert.equal(full.summary.decisionsSHA256,quick.summary.decisionsSHA256);
  const contact=full.rows[32].result.first;
  assert.deepEqual(contact.issue.slice(0,2),['stop0','cover1']);
  assert.equal(contact.angle,0);
  for(const [i,r] of full.rows.entries()) {
    assert.equal(r.result.unsolved,0);
    assert.equal(quick.rows[i].proof.impossible,r.result.endpointError>1e-7);
    assert.equal(!!quick.rows[i].result,i<32);
    if(i<32) {
      assert.ok(Math.abs(r.result.sideOpeningMm-.5)<1e-9);
      assert.equal(r.result.spineBreakMm,4.3);
    }
  }
});
