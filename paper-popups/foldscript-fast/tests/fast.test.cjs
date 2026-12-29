'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const f=require('../fast.cjs'),fs=require('node:fs'),crypto=require('node:crypto');
const close=(x,y,eps=1e-8)=>assert.ok(Math.abs(x-y)<eps,x+' vs '+y);
test('timing record is tied to this exact single-file solver',()=>{
  const r=require('../results/parity.json');
  assert.equal(crypto.createHash('sha256').update(fs.readFileSync(require.resolve('../fast.cjs'))).digest('hex'),r.fast_sha256);
  assert.equal(r.nominal_poses,2162);assert.equal(r.deliberately_colliding_poses,721);
  assert.equal(r.included_eligible_pairs,176);assert.ok(r.numeric_comparisons.max_abs_error<1e-9);
});
test('all three grids are computed and every physical element stays present',()=>{
  const e=f.compile();assert.equal(e.solids.length,53);assert.equal(new Set(e.solids.map(s=>s.id)).size,53);
  assert.equal(e.pairs.length,176);
  const rows=[],r=f.replay({},p=>rows.push(p));
  assert.deepEqual(rows.map(p=>p.angle),Object.values(f.cycles).flat());
  assert.equal(rows.length,2162);assert.ok(rows.every(p=>!p.error&&!p.hits.length));
  for(let i=0;i<=720;i++)assert.deepEqual(rows[i],rows[1441-i]);
  for(const c of Object.values(r)){assert.equal(c.failed,0);assert.ok(c.min_B_margin>.34);assert.ok(c.min_C_margin>.34)}
  close(r.forward.min_B_margin,.3442805618581481);close(r.forward.min_C_margin,.34772727052830205);
  close(r.forward.min_abs_binding_det,.2666841776850924);
});
test('nominal study is contained but edge openings keep the decision blocked',()=>{
  const x=f.evaluate();
  close(x.closure.stackMm,4.9);close(x.closure.sideOpeningMm,.5);close(x.closure.spineBreakMm,4.3);
  assert.equal(x.closure.exposed.length,0);assert.ok(x.errors.includes('edge openings remain'));
  assert.equal(x.decision,'RESEARCH BLOCKED');assert.equal(x.certified,false);
});
test('the binding changes the origin and the second wing returns while the first still rises',()=>{
  const e=f.compile(),a=e.pose(0),b=e.pose(180),c=e.pose(45),d=e.pose(70);
  close(a.origin[0],0);close(a.origin[1],4);close(b.origin[0],-.2);close(b.origin[1],0);
  close(c.B_deg,64.816,.001);close(c.C_deg,91.218,.001);
  assert.ok(c.B_top<d.B_top&&c.C_top>d.C_top);
});
test('restoring the missing wall and increasing rail depth must both reveal interference',()=>{
  const a=f.sweep(f.compile({fullSpine:true}),f.fine),b=f.sweep(f.compile({railHeight:3.8}),f.fine);
  assert.deepEqual([a.failed,a.first_failure[0].angle,b.failed,b.first_failure[0].angle],[677,11,105,13.75]);
  assert.equal(a.first_failure[0].hits[0][0],'bind-L0b');
});
test('deliberate slot interference affects both faces of both rails on every pose',()=>{
  for(const opt of [{pinRadius:.50},{slotHalf:.50}])assert.equal(f.sweep(f.compile(opt),f.grid).failed,0);
  const hit=f.sweep(f.compile({pinRadius:.51,slotHalf:.49}),f.grid,p=>{
    assert.equal(p.hits.length,4);
    for(const h of p.hits)close(h[2],.02);
  });assert.equal(hit.failed,721);
});
test('measured pivot error does not silently change the manufactured length',()=>{
  const t=f.stress();
  assert.equal(t.stopInterferences,10);assert.equal(t.profilesWithCollision,18);assert.equal(t.profilesUnsolved,0);
  assert.equal(t.profilesWithClosedExposure,20);assert.equal(t.rows.length,20);
  close(Math.min(...t.rows.map(p=>p.stackMm)),4.86689,.00001);
  close(Math.max(...t.rows.map(p=>p.stackMm)),4.92617,.00001);
  const e=f.compile(f.shift({},0,'baseY',-.05));
  assert.deepEqual(e.pose(0).hits[0].slice(0,2),['cover1','B-end']);
  close(e.pose(0).hits[0][2],.106130354);
});
test('invalid inputs, invented certificates and hidden geometry instructions are refused',()=>{
  for(const q of [{approved:true},{contacts:[]},{slotHalf:0},{railHeight:0},{fullSpine:'no'},{lever:NaN},{drive:Infinity},{links:[[1,2,3,4]]},{pivotC:44,pivotB:45},{links:[[1,1,1,1],[1,1,1,1]]}])assert.throws(()=>f.compile(q));
  for(const angle of [NaN,Infinity,181,-1])assert.throws(()=>f.compile().pose(angle));
  assert.throws(()=>f.search({},1000000));assert.throws(()=>f.search({},11,0));
});
test('shortlist is reproducible, filtered for motion and never credited as invention',()=>{
  const s=f.search({},500,3);assert.deepEqual(f.search({},500,3),s);
  assert.equal(s.inventionCredit,0);assert.equal(s.certified,false);
  assert.ok(s.shortlist.length>0);
  for(const p of s.shortlist){
    assert.deepEqual(f.evaluate(p.patch).errors,['edge openings remain']);assert.ok(p.event.riseMm>1&&p.event.dropMm>1);
  }
});
test('direct interval geometry agrees with vertex projections on oblique and near-closed frames',()=>{
  const e=f.compile({pinRadius:.51,slotHalf:.49});
  const vertices=b=>[1,-1].flatMap(m=>[1,-1].map(n=>[
    b.y+m*b.hw*b.u-n*b.hh*b.v,b.z+m*b.hw*b.v+n*b.hh*b.u]));
  function independent(a,b,x){
    const project=(obj,u,v)=>vertices(obj).map(([y,z])=>y*u+z*v);
    const axis=(u,v)=>{
      const p=project(a,u,v),q=project(b,u,v);
      return Math.min(Math.max(...p),Math.max(...q))-Math.max(Math.min(...p),Math.min(...q));
    };
    return Math.min(x,axis(a.u,a.v),axis(-a.v,a.u),axis(b.u,b.v),axis(-b.v,b.u));
  }
  for(const t of [0,.001,.25,12,45,79.3,90,132.55,179.999,180]){
    e.pose(t);
    for(const {a,b,x} of e.pairs)if(!a.r&&!b.r)close(f.overlap(a,b,x),independent(a,b,x));
  }
});
