'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {orchard,partition,model,gate}=require('../bridge.cjs');
const relay=require('../relay.cjs'),compare=require('../controls.cjs'),hinge=require('../hinge.cjs');
const card={...orchard,parts:partition(orchard)[0]};
const p=card.parts[0],change={id:p.id,parts:{[p.id]:{L:[p.L,p.L],q:[p.q,p.q],sign:-1}}};
const grid={driver:p.id,ids:card.parts.map(p=>p.id),stations:[p.q-2,p.q,p.q+1],lengths:[p.L-2,p.L,p.L+1]};

test('fixed equal arms recover V5 tips at every quarter degree',()=>{
  const dims=relay.prepare(card,change);
  for(let i=0;i<=720;i++){
    const a=model.pose(card,i/4),b=relay.section(card,i/4,dims);
    assert.equal(a.plates.length,b.plates.length);
    for(const item of card.parts)assert.ok(model.len(model.sub(a.joints[item.id].tip,b.joints[item.id].tip))<1e-8);
  }
  const r=relay.fullStudy(card,change);
  assert.equal(r.nominal.first,null);assert.equal(r.nominal.samples,1486);
  assert.equal(r.corners.filter(x=>!x.report.first).length,8);
});
test('reject silently changing lengths, arbitrary success flags and bad landings',()=>{
  for(const bad of [{...change,calibrate:true},{...change,certified:true},{id:'Z',parts:{}},
    {id:p.id,parts:{[p.id]:{q:[1,2],L:[25,25],sign:-1}}},
    {id:p.id,parts:{[p.id]:{q:[30,30],L:[25,25],sign:0}}}])
    assert.throws(()=>relay.prepare(card,bad));
  const bad=structuredClone(change);bad.parts[p.id].L[0]+=6;
  const r=relay.inspect(card,bad);
  assert.ok(r.first);assert.equal(r.first.angle,0);assert.ok(r.samples<2);
});
test('independent errors are applied to every part and preserve the input',()=>{
  const initial=structuredClone(change),r=relay.challenge(card,change);
  assert.equal(r.rows.length,card.parts.length*8*3);
  assert.deepEqual(initial,change);assert.equal(r.inventionCredit,0);
  assert.throws(()=>relay.challenge(card,change,[.05,.05]));
  assert.throws(()=>relay.challenge(card,change,[0]));
});
test('paired errors take separate full sweeps at every material corner',()=>{
  const root={...card,parts:[p]};
  const r=require('../pairing.cjs').paired(root,change);
  assert.equal(r.counts[0].cases,4);assert.equal(r.counts[0].passAll,4);
  assert.equal(r.samples[0].nominal.samples,1486);
  assert.equal(r.samples[0].corners[0].report.samples,1486);
  assert.equal(r.counts.at(-1).cornerChecks,64);
});
test('closest ordinary trajectory matches an independent exhaustive scan',()=>{
  const family=compare.prepare(card,grid);
  const d=structuredClone(change);d.parts[p.id].q[0]+=.002;
  for(const target of [change,d]){
    const test=relay.prepare(card,target);
    let best=null;
    for(const q of grid.stations)for(const L of grid.lengths){
      const candidate=compare.design(card,p.id,q,L);gate.validate(candidate);
      let s=0,k=0;
      for(const t of compare.angles){
        const a=model.pose(candidate,t),b=relay.section(card,t,test);
        for(const id of grid.ids){
          const v=model.sub(a.joints[id].tip,b.joints[id].tip);
          s+=model.dot(v,v);k++;
        }
      }
      const rmseMm=Math.sqrt(s/k);
      if(!best||rmseMm<best.rmseMm)best={q,L,rmseMm};
    }
    const {index,...got}=family.nearest(target);
    assert.deepEqual(got,best);
    assert.notEqual(family.nearest(target,new Set([index])).index,index);
  }
  const r=family.review(change);
  assert.ok(r.closest.rmseMm<1e-8);assert.equal(r.closest.materials.length,8);
  assert.throws(()=>compare.prepare(card,{...grid,ids:['FAKE']}));
  assert.throws(()=>compare.prepare(card,{...grid,stations:[24,24]}));
});
test('the concealed edge controls still collide after ideal pivot adjustment',()=>{
  const result=hinge.diagnose();
  assert.deepEqual(result.summary,require('../results/hinge.json'));
  assert.equal(result.summary.railContacts,64);assert.equal(result.summary.spineContacts,64);
  assert.equal(result.summary.contactsBefore,40);assert.equal(result.summary.contactsAfter,0);
  const r=result.rows[0].spineNear;
  assert.ok(r.detected<12.25&&r.detected>12.125&&r.clear<r.detected);
  assert.equal(result.certified,false);
});
