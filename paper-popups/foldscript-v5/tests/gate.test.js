'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const {pose,intersects,vertices,sub,len}=require('../src/model'),{inspect,validate,closed}=require('../src/gate');
const {skeleton,qualify}=require('../src/study'),{evaluate,engine}=require('../src/legacy.cjs');
const card=require('../orchard.json'),results=require('../results/replay.json'),map=require('../site/atlas.json');
const clone=()=>structuredClone(card),get=(s,id)=>s.parts.find(p=>p.id===id);
const v4=path.resolve(process.env.V4||path.join(__dirname,'../../foldscript-v4'));
test('issued geometry reproduces the source and reaches 0 and 180',()=>{
  assert.deepEqual(require('../tools/design').city(),card);
  const n=inspect(card);
  assert.deepEqual([n.panels,n.plates,n.screenedPairsPerPose,n.roots,n.stages,n.angles,n.reversePoses,n.overlaps],[152,180,1444,11,4,765,721,0]);
  assert.ok(n.minimumRidgeTravel>39&&n.peakRidgeHeight>139&&n.closure.maxTilt<2.17);
  assert.ok(n.closure.minEdgeMargin>8.5&&n.closure.outsideThickness===4.9);
  assert.ok(n.reverseMismatch<1e-8&&!n.certified&&!n.physicalTrial);
  assert.equal(results.corners.length,8);assert.ok(results.corners.every(c=>c.angles===765&&!c.overlaps));
});
test('closure checks real stock, all active faces and both ends of the sweep',()=>{
  for(const t of [0,.0001,5,31.918,89,141,179.87,180]){
    const f=pose(card,t);
    assert.equal(f.plates.filter(p=>p.role==='wall').length,152);
    for(const p of card.parts){
      const j=f.joints[p.id];
      for(let a=0;a<2;a++)assert.ok(len(sub(vertices(j.walls[a])[1],j.tip))<1e-8);
    }
  }
  for(const t of [NaN,-.1,180.1])assert.throws(()=>pose(card,t));
});
test('no hidden-window instructions, invalid stock or spoofed approval',()=>{
  for(const edit of [s=>s.window=[30,45],s=>s.approved=true,s=>s.paper=0,s=>s.cover=.54,s=>s.parts[2].visibility=0,
    s=>s.parts[2].L=Infinity,s=>s.parts[3].parent=s.parts[3].id,s=>s.parts[1].q=100,
    s=>s.parts[4].x+=25,s=>s.parts[0].out[1][0]=NaN,s=>s.parts[2].id='A',s=>s.parts[1].out.pop()]){
    const q=clone();edit(q);assert.throws(()=>validate(q));
  }
});
test('exact zero is mandatory and revealed stock fails',()=>{
  for(const delta of [[0,5],[0,-4],[99,0]]){
    const f=pose(card,0),b=f.joints.Y.walls[0]; b.p=[b.p[0]+delta[0],b.p[1]+delta[1]];
    assert.throws(()=>closed(card,f),/Exposed|margin/);
  }
  const s=clone();s.depth=155;assert.throws(()=>inspect(s),/margin/);
  const t=clone();t.gap=4.1;t.cover=.5;assert.throws(()=>inspect(t),/thickness/);
});
test('overlap at a real shared structure is fatal',()=>{
  const s=clone();get(s,'Y').q=14;
  assert.throws(()=>inspect(s),/Overlap/);
  const f=pose(card,0),b=f.joints.T.walls[0];
  assert.ok(intersects(b,b));assert.ok(!intersects(b,{...b,x:b.x+b.w}));
});
test('a flat-only paper gauge cannot skip the rest of the opening',()=>{
  const s=clone();get(s,'A').q=48;assert.throws(()=>inspect(s),/unreachable|Overlap/);
});
test('Luna cannot count recolor, resize, rename, reorder or repeat variations',()=>{
  const q=clone();q.title='Kingdom';q.id='kingdom';q.parts[2].palette=7;get(q,'A').q+=1;
  q.parts=q.parts.map(b=>({...b,id:'Z'+b.id,parent:b.parent?'Z'+b.parent:null}));
  assert.throws(()=>qualify(q,[card]),/Repeated mechanical family/);
  const s=clone();s.id='less';s.parts=s.parts.filter(p=>!p.id.startsWith('A'));
  assert.equal(skeleton(s).family,skeleton(card).family);
  const t=clone();t.id='ornament';t.parts=t.parts.filter(p=>p.id!=='AL3');
  assert.throws(()=>qualify(t,[card]),/consecutive/);
});
test('76 actual-size parts are packed once, with no crossed printed bounds',()=>{
  const a=require('../results/layout.json');
  assert.equal(a.length,card.parts.length);assert.equal(new Set(a.map(b=>b.id)).size,a.length);
  for(const item of a){
    const p=get(card,item.id);assert.equal(item.width,2*p.L);assert.equal(item.height,p.w);
    assert.ok(item.page>=9&&item.page<=13&&item.x>=10&&item.x+item.width<=269&&item.y>=18&&item.y+item.height<=185);
    assert.deepEqual(map.map[p.id].slice(2),[4*p.w,4*p.L]);
    for(const b of a)if(item!==b&&item.page===b.page){
      assert.ok(item.x+item.width<b.x||b.x+b.width<item.x||item.y+item.height<b.y||b.y+b.height<item.y);
    }
  }
});
test('executed site is the issued model, renderer, interface and atlas',()=>{
  const page=fs.readFileSync(path.resolve(__dirname,'../site/index.html'),'utf8');
  assert.equal(require('../tools/build').html(),page);new vm.Script(page.split('<script>')[1].split('</script>')[0]);
  for(const file of ['Orchard.mp4','Orchard-Guide.pdf','Orchard-Practice.pdf','Orchard-Patterns.pdf','walls.webp','pages.webp','orchard.jpg'])
    assert.ok(fs.statSync(path.resolve(__dirname,'../site',file)).size>10000);
});
test('V4 Arc Rocker collides with a filled lid even without original warnings',()=>{
  const lib=engine(v4),q=require(v4+'/experiments/coupler-arc-rocker.json'),a=evaluate(q,lib);
  assert.ok(Math.abs(a.movingPinAboveExteriorMm-14.86400678)<.00001);
  assert.deepEqual([a.status,a.originalAnyOverlapSamples,a.solidCoverClosedContacts.length,a.solidCoverOnlyOverlapSamples],['REJECT',0,5,148]);
  const filled=structuredClone(q);filled.book.window=[0,0,0];
  assert.equal(lib.analyze(filled,{sensitivity:false}).report.nominal.flaggedSamples,148);
  assert.throws(()=>evaluate({...q,approved:true},lib));
});
test('even an unobstructed V4 test control still requires review',()=>{
  const lib=engine(v4),q=structuredClone(require(v4+'/experiments/coupler-arc-rocker.json'));
  q.nodes=q.nodes.slice(0,2);q.outputs=[q.outputs[3]];q.parameters={r:5,drive:10};q.control={r:4.9};
  q.stock.paper=.5;q.stock.guide=.75;q.book.window=[0,0,0];q.book.spine=4.5;q.book.deck=0;
  let rate=.65,y=3,n=Math.hypot(1,rate);q.nodes[1].track=[y,4.5+(10-y)*rate,1/n,-rate/n,0,13*n];
  assert.equal(evaluate(q,lib).status,'MANUAL REVIEW REQUIRED');
});
test('successful control stays uncredited and cannot be submitted as a discovery',()=>{
  const q=require('../src/control').control(),{corners,screen}=require('../lab');
  const trial=qualify(q,[card]);
  assert.deepEqual(trial.witness,['A','AL1']);assert.equal(trial.inventedPrimitives,0);assert.equal(trial.certified,false);
  assert.equal(corners(q).length,8);
  assert.throws(()=>screen({...q,id:'imitation'},[card]),/Repeated mechanical family/);
  const reduced={...q,parts:q.parts.slice(0,4)};
  assert.throws(()=>qualify(reduced,[card]),/consecutive/);
});
test('all 600 film positions open smoothly, stay fully open through exactly one orbit, then close to zero',()=>{
  const {track}=require('../tools/film');
  let prior=track(0);
  for(let i=0;i<600;i++){
    const t=i/24,f=track(t);
    if(t<=1||t>=24)assert.equal(f.angle,0);
    if(t>=7&&t<=18)assert.equal(f.angle,180);
    if(t<7)assert.ok(f.angle>=prior.angle);
    if(t>18)assert.ok(f.angle<=prior.angle);
    assert.ok(Math.abs(f.angle-prior.angle)<2&&f.yaw-prior.yaw>=0&&f.yaw-prior.yaw<2.2);
    prior=f;
  }
  assert.equal(track(18).yaw-track(7).yaw,360);
});
