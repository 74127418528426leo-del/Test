'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {orchard,partition}=require('../bridge.cjs');
const {plan,study}=require('../stress.cjs');
const {research}=require('../run.cjs');
const full={...orchard,parts:partition(orchard)[0]},p=full.parts[0];
const change={id:p.id,parts:{[p.id]:{L:[p.L,p.L],q:[p.q,p.q],sign:-1}}};

test('every sign column is balanced against every other, with no repeated rows',()=>{
  for(const count of [1,2,3,4,5,6,7,8]){
    const card={...orchard,parts:orchard.parts.slice(0,count)};
    const t=plan(card,change);
    for(const residual of [0,.001,.005,.01]){
      const rows=Array.from({length:t.rows(residual)},(_,i)=>{
        const c=t.instance(i,residual);
        return t.fields.flatMap(([id,key])=>{
          const part=card.parts.find(x=>x.id===id),[a,b]=c.parts[id][key];
          assert.ok(Math.abs(Math.abs(a-part[key])-.05)<1e-9);
          assert.ok(Math.abs(Math.abs(b-a)-residual)<1e-9);
          return [Math.sign(a-part[key]),...(residual?[Math.sign(b-a)]:[])];
        });
      });
      assert.equal(new Set(rows.map(x=>x.join(','))).size,rows.length);
      for(let a=0;a<rows[0].length;a++)for(let b=0;b<a;b++){
        for(const x of [-1,1])for(const y of [-1,1])
          assert.equal(rows.filter(r=>r[a]===x&&r[b]===y).length,rows.length/4);
      }
    }
    assert.throws(()=>t.instance(-1,0));
    assert.throws(()=>t.instance(0,.05));
    if(count===8)assert.throws(()=>t.instance(0,0,true));
  }
});
test('closure triage never claims a full sweep and cannot mutate the plan',()=>{
  const before=structuredClone(change);
  const r=research(full,{grid:{},changes:[change]},'triage');
  assert.equal(r.summary.action,'CLOSURE ONLY');
  assert.equal(r.summary.closedOnly,true);
  assert.equal(r.details.exhaustive,null);
  assert.equal(r.details.groups.length,4);
  for(const g of r.details.groups){
    assert.equal(g.cases,32);
    for(const x of g.samples){
      assert.ok(x.poses<=9);
      assert.ok(x.faults.every(f=>f.angle===0));
    }
  }
  assert.deepEqual(change,before);
  assert.equal(r.details.certified,false);
  assert.equal(r.design,undefined);
});
test('a combined motion check covers nine stock conditions and never promotes failures',()=>{
  const root={...full,parts:[p]};
  const result=study(root,change,'stack');
  assert.equal(result.closedOnly,false);
  assert.equal(result.exhaustive.cases,4);
  assert.ok(result.groups[0].passedAll>0);
  for(const r of result.groups){
    for(const x of r.samples)if(!x.faults.length)assert.equal(x.poses,1486*9);
    assert.equal(r.stockChecks,8*r.cases);
  }
  assert.throws(()=>study(root,change,'certify'));
  assert.equal(result.certified,false);
});
