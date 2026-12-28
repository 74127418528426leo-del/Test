'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {validate,solve,distance,rad}=require('../src/engine');
const {analyze,screen,topology,csv,box,overlaps,motionKey}=require('../src/analysis');
const {signature,compare}=require('../src/comparison');
const {audit,record,hash,describe,json}=require('../src/ledger');
const {pattern}=require('../src/kit'),{view}=require('../src/view');
const root=path.resolve(__dirname,'..'),fixture=file=>fs.readFileSync(path.join(root,file),'utf8');
const clone=structuredClone,near=(a,b,tol=1e-7)=>assert.ok(Math.abs(a-b)<=tol,a+' differs from '+b);
const shared=require('../experiments/shared-slider.json'),raised=require('../experiments/raised-spine.json'),
  bridge=require('../experiments/channel-bridge.json'),shuttle=require('../experiments/return-shuttle.json'),idea=require('../hypotheses/dwell-cam.json');
const A=analyze(shared),B=analyze(raised),C=analyze(bridge),D=analyze(shuttle);
const initial=[shared,raised,bridge,shuttle,idea];
function scratch(t){
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'v4-test-'));
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));return dir;
}
test('721 independent Luna rows match the carriage, both petals and control',()=>{
  const fixtureText=fixture('fixtures/luna.csv');
  assert.equal(hash(fixtureText),'c5049e2ded4d588d9c5b7844c5e00af80dcaeb583c6404eb72817c79adb307ca');
  const lines=fixtureText.trim().split('\n').slice(1);assert.equal(lines.length,721);
  lines.forEach((line,i)=>{
    const actual=[A.rows[i][0],A.rows[i][3],A.rows[i][1],A.rows[i][2],A.control[i][1]];
    line.split(',').map(Number).forEach((x,k)=>near(actual[k],x,5.1e-11));
  });
});
test('analytic extremum agrees with the numerical search and the unequal-arm control experiment',()=>{
  const {h1:h,arm1:r,tie1:t,L,r:R}=shared.parameters;
  const u=h+Math.sqrt(r*r-t*t),angle=Math.acos((u*u+R*R-L*L)/(2*u*R))/rad;
  near(A.report.nominal.event.angle,angle,.00001);near(A.report.nominal.event.value,Math.asin(t/r)/rad);
  assert.ok(A.report.predictionSupportedInModel);assert.ok(!A.report.control.event.matched);
  near(A.rows.at(-1)[1],37.9182027);near(A.rows.at(-1)[2],91.7769,.0001);
  assert.ok(A.rows.slice(1).every((r,i)=>r[2]>A.rows[i][2]));
});
test('quarter-degree forward and reverse sweeps plus 36 distinct off-grid checks',()=>{
  const grid=new Set([...A.rows.map(r=>r[0]),...Array.from({length:36},(_,i)=>2.625+5*i)]);
  assert.equal(grid.size,757);
  for(const v of [A,B,C,D]){
    assert.deepEqual(v.report.countsPerModel,{opening:721,closing:721,offGrid:36});
    for(const m of [v.report.nominal,v.report.control]){assert.ok(m.residual<1e-10);assert.equal(m.reverseError,0);}
    assert.equal(v.report.physicalTrial,'unverified');assert.equal(v.report.grade,'experimental only');
  }
});
test('the original has an ambiguous flat branch and a shaft inside the base',()=>{
  const m=A.report.nominal;
  assert.deepEqual(m.dead,[{angle:0,points:['P','Q']}]);assert.equal(m.flaggedSamples,757);
  assert.equal(m.conflicts.find(h=>h.pair==='pin S / base').samples,757);
  assert.equal(A.report.variations.filter(v=>!v.reachable).length,8);
});
test('the raised hinge collides late and the relief window removes modeled crossings',()=>{
  assert.equal(B.report.nominal.flaggedSamples,199);assert.equal(B.report.nominal.dead.length,0);
  assert.equal(C.report.nominal.flaggedSamples,0);assert.ok(C.report.variations.every(v=>v.reachable));
  assert.ok(C.report.nominal.margin.value>.5);near(C.report.nominal.event.angle,87.5061,.0001);
  const closed=clone(bridge);closed.book.window=[0,0,0];
  assert.ok(screen(closed,solve(closed,159)).includes('B–S / cover'));
  assert.deepEqual(C.rows,B.rows);
});
test('a different graph creates a real second stroke on a moving guide',()=>{
  assert.notEqual(topology(shared),topology(shuttle));assert.equal(D.report.unit,'mm');
  near(D.report.nominal.event.angle,98.7261,.0001);
  near(D.report.nominal.event.amount,14.5552,.0001);assert.ok(D.report.predictionSupportedInModel);
  assert.equal(Object.keys(solve(shuttle,71).slides).length,2);
});
test('touching bands are distinct from overlapping finite-thickness stock',()=>{
  const b=(x,y)=>box('bar',[0,y],[10,y],x,3,.3);
  assert.ok(!overlaps(b(0,0),b(3,0)));assert.ok(!overlaps(b(0,0),b(0,.3)));assert.ok(overlaps(b(0,0),b(2.99,.299)));
});
test('interior coupler points rotate with the actual rod and can drive another slide',()=>{
  const q=clone(shuttle);q.nodes.splice(4,0,{op:'point',a:'H',b:'P',id:'F',fraction:.99,offset:.1});
  q.nodes[5].from='F';validate(q);
  for(const angle of [0,33,90,179,180]){
    const p=solve(q,angle).points;near(distance(p.H,p.F),Math.hypot(.99*q.parameters.rocker,.1));near(distance(p.F,p.T),23);
  }
  q.nodes[4].b='S';assert.throws(()=>validate(q),/rigid link/);
});
test('reject invalid directions, impossible travel, short links and arbitrary posing',()=>{
  const q=clone(bridge);q.nodes[1].track[2]=.95;assert.throws(()=>validate(q),/guide axis/);
  q.nodes[1].track[2]=1;q.nodes[1].track[5]=38;assert.throws(()=>analyze(q),/end stop/);
  q.nodes[1].track[5]=46;q.parameters.L=7;assert.throws(()=>analyze(q),/unreachable/);
  q.nodes[1].keyframes=[0,180];assert.throws(()=>validate(q),/must contain/);
});
test('reject script injection, unknown physics, duplicate points and forward references',()=>{
  for(const edit of [q=>q.title='<script>',q=>q.nodes[0].op='cam',q=>q.nodes[2].id='S',q=>q.nodes[1].from='Q',
    q=>q.nodes[1].branch=0,q=>q.parameters.r=Infinity,q=>q.parameters.bonus=2,q=>q.book.window=[0,13,55],
    q=>q.control={r:q.parameters.r},q=>q.prediction.window=[1,175],q=>q.outputs[0].mode='script']){
    const q=clone(shared);edit(q);assert.throws(()=>validate(q));
  }
});
test('uncoupled predictions cannot claim a control effect',()=>{
  const q=clone(bridge);q.control={arm2:21.6};const result=analyze(q,{sensitivity:false}).report;
  assert.equal(result.maxControlDifference,0);assert.ok(!result.predictionSupportedInModel);
});
test('thin guide and high friction flag binding risk without certifying force',()=>{
  const q=clone(bridge);q.stock.guide=.2;q.stock.friction=1;const r=analyze(q,{sensitivity:false}).report;
  assert.ok(r.flags.some(f=>f.includes('guide gap')));assert.ok(r.flags.some(f=>f.includes('binding')));
});
test('equivalent renamed geometry and swapped channels still match',()=>{
  const q=clone(bridge);q.nodes[0].id='W';q.nodes[1].from='W';q.outputs.reverse();q.prediction.channel=2;q.control={arm1:21.1,tie1:21.1};
  assert.equal(signature(q),signature(bridge));assert.equal(topology(q),topology(bridge));
  assert.equal(motionKey(analyze(q,{sensitivity:false})),motionKey(C));assert.ok(compare(q,[bridge]).every(x=>x.closest.rms===0));
});
test('a stamp alone cannot overwrite or truncate an expected ledger',t=>{
  const tmp=scratch(t),one=record(tmp,shared);
  assert.equal(audit(tmp).head,one.head);assert.throws(()=>audit(tmp,'f'.repeat(64)),/Unexpected/);
  assert.equal(one.breakthroughCertification,false);
  const file=path.join(tmp,one.files[1]),raw=fs.readFileSync(file,'utf8');
  fs.writeFileSync(file,raw.replace('757','000'));assert.throws(()=>audit(tmp));
  fs.writeFileSync(file,raw);fs.unlinkSync(file);assert.throws(()=>audit(tmp),/lacks/);
});
test('changing source dimensions or inventing receipt values breaks replay',t=>{
  const tmp=scratch(t),one=record(tmp,shared),src=path.join(tmp,one.files[0]),out=path.join(tmp,one.files[1]);
  const q=clone(shared);q.stock.paper=.299;fs.writeFileSync(src,json(q));assert.throws(()=>audit(tmp),/differs/);
  fs.writeFileSync(src,json(shared));const receipt=JSON.parse(fs.readFileSync(out));receipt.result.nominal.flaggedSamples=0;
  fs.writeFileSync(out,json(receipt));assert.throws(()=>audit(tmp),/differs/);
});
test('do not write unsupported claims, repeated hypotheses or text-only rebrands',t=>{
  const tmp=scratch(t);record(tmp,shared);const q=clone(shared);q.id='new-title';q.title='A supposedly different study';
  q.outputs.reverse();q.prediction.channel=2;assert.throws(()=>record(tmp,q),/Identical/);
  q.stock.paper=.4;assert.throws(()=>record(tmp,q),/reuse/);assert.equal(audit(tmp).entries.length,1);
});
test('unsupported ideas are kept with zero simulations and require distinct fields',()=>{
  const v=describe(idea,[]);assert.equal(v.simulations,0);assert.ok(!v.supported);
  const f=clone(idea);f.risks=f.control;assert.throws(()=>describe(f,[]),/separate/);assert.throws(()=>analyze(f));
});
test('the seed ledger replays in order and records the clearance fix as related',()=>{
  const db=audit(root);
  assert.deepEqual(db.entries.slice(0,5).map(e=>e.data),initial);
  const v=db.entries[2].receipt.result;
  assert.equal(v.status,'related experiment');assert.deepEqual(v.sameMotion,[raised.id]);assert.deepEqual(v.sameGraph,[shared.id,raised.id]);
});
test('a stopped trial is explicitly unverified and needs external evidence',()=>{
  const sourceSHA256=hash(json(shared)),prior=[{data:shared,receipt:{sourceSHA256}}];
  const sample={format:'trial/1',id:'test-only',title:'Synthetic test data',builder:'Test runner',stock:'test material',thickness:.3,
    scaleBar:25.4,date:'2026-01-01',pin:'test pin',guide:'test rail',adhesive:'none',notes:'Synthetic input to the unit test only. Never publish.',sourceSHA256,
    outcome:'stopped',evidence:['https://example.invalid/a','https://example.invalid/b'],rows:[{cycle:1,direction:'opening',angle:45,observed:[36,39,38]}]};
  assert.match(describe(sample,prior).status,/unverified/);
  const change=q=>assert.throws(()=>describe({...sample,...q},prior));
  change({sourceSHA256:'fake'});change({evidence:[]});change({outcome:'completed'});change({rows:[{...sample.rows[0],observed:solve(shared,45).values}]});
  change({rows:[sample.rows[0],sample.rows[0]]});
});
test('CSV and two true-size jig layouts are generated from the exact linkage',()=>{
  const rows=csv(C).trim().split('\n');assert.equal(rows.length,722);assert.equal(rows[0].split(',').length,7);
  near(+rows[361].split(',')[1],solve(bridge,90).values[0]);
  for(const [name,size] of [['Letter','279.4mm'],['A4','297mm']]){
    const [sheet]=pattern(bridge,name);assert.ok(sheet.includes(size));assert.ok(sheet.includes('H47 V22 H55 V0'));
    assert.ok(sheet.includes('H–P   22.5 mm'));assert.ok(sheet.includes('25.4 mm at 100%'));
  }
});
test('render both branches from mechanical coordinates in color with real depth',()=>{
  const one=(theta,o={})=>view(bridge,theta,280,160,o);
  const frame=one(110);assert.equal(frame.data.length,280*160*4);assert.ok(frame.data.includes(255));
  for(const other of [one(80),one(110,{control:true}),one(110,{ghost:true}),one(110,{yaw:90,pitch:0})])assert.notEqual(hash(frame.data),hash(other.data));
});
test('trial worksheet pins its source and never supplies observations',()=>{
  const {worksheet}=require('../src/trial'),sha=hash(json(bridge)),doc=worksheet(bridge,sha);
  assert.equal(doc.sourceSHA256,sha);assert.equal(doc.rows.length,78);assert.ok(doc.rows.every(r=>r.observed.every(x=>x===null)));
  assert.equal(doc.rows[12].angle,180);assert.equal(doc.rows[13].angle,180);assert.equal(doc.rows[25].angle,0);
  assert.throws(()=>describe(doc,[]));
});
