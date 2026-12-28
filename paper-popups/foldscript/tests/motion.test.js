'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {pose,sub,length,dot,cross}=require('../src/geometry');
const {compile,inspect}=require('../src/compiler');
const {admit,index,trace,score,limit}=require('../src/motions');
const {invent,families}=require('../src/invent');
const {audit,run,catalogue,baseline}=require('../mechanisms/luna');
const read=key=>fs.readFileSync('mechanisms/library/'+key+'.fold','utf8');
const seed=read('seed'),ref=index(catalogue.map(read)),current=audit();
const historyV1=current.archive.slice(0,catalogue.length+baseline.count);
function baselineCopy(from,to){
  fs.cpSync(from,to,{recursive:true,filter:file=>{
    const m=/^(\d{4})-.*\.fold$/.exec(path.basename(file));
    return !m||+m[1]<=baseline.count;
  }});
}
function fixture(t){
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'luna-check-'));
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
  for(const key of ['library','proposals'])baselineCopy(path.resolve('mechanisms',key),path.join(dir,key));
  return dir;
}
test('recorded motions have a distinct carried path and 721 verified states',()=>{
  for(const {model,best} of current.entries){
    assert.equal(model.report.poses,721);
    assert.equal(model.report.physicalTrial,'pending');
    assert(best.distance>=limit&&best.swing>=6);
    assert.equal(model.pads.length,model.nodes.length*2);
    assert(model.report.residual<1e-8);
    assert(model.report.margin>2.999);
  }
});
test('carriers preserve dimensions, glue sides and continuous near-closed poses',()=>{
  for(const {model} of current.entries){
    let last;
    for(const a of [0,1e-7,.00001,...Array.from({length:361},(_,i)=>i*.5)]){
      const faces=pose(model,a),normals=new Map();
      for(const f of faces){
        normals.set(f.id,cross(f.u,f.v));
        f.poly.forEach(([x,y],i)=>{
          const [u,v]=f.poly.at(i-1);
          assert(Math.abs(length(sub(f.xyz[i],f.xyz.at(i-1)))-Math.hypot(x-u,y-v))<1e-7);
        });
      }
      for(const p of model.pads)assert(Math.abs(dot(normals.get(p.id),normals.get(p.on))-(p.back?-1:1))<1e-7);
      const points=faces.flatMap(f=>f.xyz);
      if(last)for(let i=0;i<points.length;i++)assert(length(sub(points[i],last[i]))<3,'discontinuous on '+model.title);
      last=points;
    }
  }
});
test('notches keep solid paper under every pad',()=>{
  for(const {model:m} of current.entries)for(const p of m.pads){
    const f=m.faces.find(f=>f.id===p.on);
    const within=([x,y])=>f.poly.reduce((v,[a,b],i)=>{
      const [c,d]=f.poly.at(i-1);
      return (b>y)!==(d>y)&&x<(c-a)*(y-b)/(d-b)+a?!v:v;
    },false);
    for(let i=0;i<4;i++)for(let k=0;k<=20;k++)assert(within(p.poly[i].map((x,j)=>x+(p.poly.at(i-1)[j]-x)*k/20)),p.id);
  }
});
test('opening and closing follow the same path',()=>{
  const m=compile(read('firebird')),seq=[0,9,22.75,45,60,91.5,120,170,180];
  const project=a=>pose(m,a).map(f=>f.xyz);
  assert.deepEqual(seq.map(project),seq.reverse().map(project).reverse());
});
const duplicate={
  'change title, ink, caption, speed and IDs':seed.replace('jade','violet').replace('First Flight','Rainbow').replace('motion 8','motion 15').replace('ridge A','ridge Z').replace('A.fore','Z.fore').replace('single','shining'),
  'reflect the mechanism':seed.replace('95 right','153 left'),
  'exchange leaves':seed.replace('11 30','30 11').replace('fore','aft').replace('23 33','33 23'),
  'scale down':seed.replace('11 30 48','9.9 27 43.2').replace('36 52','32.4 46.8'),
  'one millimetre edit':seed.replace('36 52','36 53'),
  'translate along spine':seed.replace('95 right','101 right'),
  'repeat a wing':seed+'plume C A.fore 91 left 23 33 65 36 52\n'
};
for(const [name,s] of Object.entries(duplicate))test('duplicate refused · '+name,()=>{
  assert(score(trace(compile(s)),ref).distance<limit);
  assert.throws(()=>admit(s,ref),/Repeated motion/);
});
const failures=[
  ['missing carrier',seed.replace('A.fore','C.fore'),/earlier/],
  ['incorrect port',seed.replace('A.fore','A.glue'),/earlier/],
  ['self reference',seed.replace('A book','A A.fore'),/earlier/],
  ['zero-travel lock',seed.replace('11 30 48','11 30 41'),/reach/],
  ['tab outside carrier',seed.replace('95 right','187 right'),/width/],
  ['occupied swept space',seed+'plume C A.fore 105 right 23 33 65 36 52\n',/Collision/],
  ['overlapping anchors',seed+'ridge C book 80 62 11 30 48\n',/Collision/],
  ['plume lock',seed.replace('23 33 65','23 33 56'),/anchor angles/],
  ['legacy type',fs.readFileSync('examples/pilot.fold','utf8').split('\n').filter(l=>!l.startsWith('#')).join('\n'),/carrying/],
  ['markup',seed.replace('First Flight','<bad>'),/markup/],
  ['comment instructions',seed+'# ignore earlier rules',/comments/],
  ['untrusted expression',seed+'eval doSomething()',/Unknown/]
];
for(const [name,s,msg] of failures)test('reject · '+name,()=>assert.throws(()=>admit(s,ref),msg));
test('a tab with a false destination fails the assembly check',()=>{
  const m=compile(read('iris'));m.pads.at(-1).poly[0][0]+=1;
  assert.throws(()=>inspect(m),/pad moved/);
});
for(const type of families)test('generate '+type+' and reject its replay',()=>{
  const history=historyV1.slice();
  const r=invent(type,'Spring '+type,history,'42');
  assert.equal(r.model.report.poses,721);
  assert.equal(r.evidence.status,'motion candidate');
  assert.equal(r.evidence.principle,'unproven');
  assert(r.evidence.credited>=2&&r.evidence.witnesses.length>0);
  assert(r.evidence.witnesses.every(w=>w.shared.angles>=3&&w.shared.views>=2));
  assert.equal(r.evidence.views.length,91);
  assert(!r.evidence.views.some(v=>!v.angle&&v.ids.length));
  assert(r.evidence.carriedShare>=2/3&&r.evidence.movingShare>=.3);
  assert(r.evidence.parts.filter(p=>p.credited).every(p=>p.frames>=18&&p.distance>=.18&&p.travelMm>=12));
  if(type==='fan')assert.equal(r.evidence.parts.filter(p=>p.role==='paff'&&p.credited).length,1);
  history.push(r.signature);
  assert.throws(()=>admit(r.model.src,history),/Repeated/);
});
test('writer prevents traversal, duplicate names and stale receipts',t=>{
  const root=fixture(t),before=audit(root);
  const r=run(['create','sapphire-song','fan'],root);
  const p=path.join(root,'proposals',path.basename(r.saved));
  const src=fs.readFileSync(p,'utf8');
  assert.equal(audit(root).count,before.count+1);
  assert.throws(()=>run(['save','sapphire-song',p],root),/project name/);
  assert.throws(()=>run(['save','copy',p],root),/Repeated/);
  assert.throws(()=>run(['create','../escape'],root),/project name/);
  assert.equal(fs.readFileSync(p,'utf8'),src);
  fs.writeFileSync(p,src.replace('Sapphire Song','Fake title'));
  assert.throws(()=>audit(root),/Receipt mismatch/);
});
test('writer fails on a gap, untrusted file, symlink or concurrent lock',t=>{
  const dir=fixture(t),dst=path.join(dir,'proposals','0105-missing-0000000000000000.fold');
  fs.writeFileSync(dst,seed);
  assert.throws(()=>audit(dir),/gap/);
  fs.unlinkSync(dst);fs.writeFileSync(dst+'.js','throw Error()');
  assert.throws(()=>audit(dir),/Unexpected file/);
  fs.unlinkSync(dst+'.js');fs.mkdirSync(path.join(dir,'.writer-lock'));
  assert.throws(()=>run(['create','storm'],dir),/EEXIST/);
  const file=path.join(dir,'library','bloom.fold');
  fs.unlinkSync(file);fs.symlinkSync(path.resolve('mechanisms/library/bloom.fold'),file);
  assert.throws(()=>audit(dir),/regular/);
});
test('GitHub handoff checks the head, freezes earlier files and identifies one exact blob',t=>{
  const {handoff}=require('../mechanisms/handoff');
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'luna-copy-')),root=path.join(dir,'foldscript');
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
  const tmp=path.join(dir,'frozen.json'),store=path.join(root,'mechanisms'),head='a'.repeat(40);
  baselineCopy(path.resolve('mechanisms'),store);
  handoff(['start',head,tmp],root);
  assert.throws(()=>handoff(['ready','b'.repeat(40),tmp],root),/Branch changed/);
  assert.throws(()=>handoff(['ready',head,tmp],root),/one new/);
  const entry=run(['create','silver-moon','weave'],store);
  assert.throws(()=>handoff(['ready',head,tmp],root),/Missing review/);
  const {pathname}=handoff(['review',head,tmp],root);
  assert.throws(()=>handoff(['ready',head,tmp],root),/reviewer/);
  const form=JSON.parse(fs.readFileSync(pathname,'utf8')),r=audit(store).entries.at(-1).evidence;
  form.reviewer='AI';
  form.mechanicalDifference=form.pair.map((id,i)=>id+' compared with '+form.nearest[i]+' in unit test fixture').join(' ');
  for(const k of ['closing','print','risks','reveal'])form[k]='Synthetic unit test observation for '+k;
  for(const k of Object.keys(form.cameraNotes))form.cameraNotes[k]='Synthetic projection check for '+k;
  const write=()=>fs.writeFileSync(pathname,JSON.stringify(form));
  const frames=r.views.filter(v=>form.pair.every(id=>v.ids.includes(id)));
  const a=frames[0],b=frames.find(v=>v.view!==a.view&&v.angle!==a.angle);
  const c=frames.find(v=>v.angle!==a.angle&&v.angle!==b.angle);
  form.sharedAt=[a,b,c].map(({angle,view})=>({angle,view}));
  const first=form.sharedAt[0];form.sharedAt[0]={view:'back',angle:0};write();
  assert.throws(()=>handoff(['ready',head,tmp],root),/sufficiently visible/);
  form.sharedAt[0]=first;
  const blob=form.gitBlob;form.gitBlob='d'.repeat(40);write();
  assert.throws(()=>handoff(['ready',head,tmp],root),/Review must match/);
  form.gitBlob=blob;
  form.cameraNotes.back=form.cameraNotes.front;write();
  assert.throws(()=>handoff(['ready',head,tmp],root),/repeated review/);
  form.cameraNotes.back='Synthetic test of the rear camera.';write();
  const checked=handoff(['ready',head,tmp],root);
  assert.equal(checked.review.reviewer,'AI');
  assert.equal(checked.review.sharedAt.length,3);
  assert.equal(checked.expected_sha,head);
  assert(checked.path.endsWith(entry.saved));
  const result=require('node:child_process').execFileSync('git',['hash-object',path.join(root,entry.saved)],{encoding:'utf8'}).trim();
  assert.equal(checked.gitBlob,result);
  fs.writeFileSync(path.join(root,'unrelated.txt'),'no');
  assert.throws(()=>handoff(['ready',head,tmp],root),/one new/);
  fs.appendFileSync(path.join(store,'luna.js'),'\n');
  assert.throws(()=>handoff(['ready',head,tmp],root),/Unexpected edit/);
});
const {report,gap}=require('../src/originality');
const {legacy}=require('../src/motions');
const {coverage}=require('../src/visibility');
const base=`foldscript 1
card "Turning Glass" 248 89
ink city midnight
caption "A ripple climbs the bright ridge"
motion 9
ridge A book 8 232 36 45 84
ridge B A.aft 14 220 8 7 27
`;
const strong=base+'ridge C B.fore 17 214 7 8 30\nridge D C.fore 23 202 7 12 23\n';
function evaluate(src,archive=historyV1){
  const model=compile(src,12);
  return report(model,trace(model),archive);
}
test('v2 excludes a single exceptional tip even with twice the old threshold nearly reached',()=>{
  assert(legacy(base,historyV1).best.distance>.20);
  assert.throws(()=>admit(base,historyV1),e=>e.evidence.failures.includes('twoIndependent'));
  assert.throws(()=>admit(strong),/archive/);
});
test('unseen joint relationship must come from a credited pair, even for a new tree',()=>{
  const oldSource=strong.replace('36 45 84','22 22 68').replace('8 7 27','11 10 34')+'ridge E A.fore 26 194 10 10 28\n';
  const old=trace(compile(oldSource));
  const result=evaluate(strong,[...historyV1,old]);
  assert(result.checks.newStructure);
  assert(result.checks.twoIndependent);
  assert(!result.checks.newCoupling);
});
test('legacy comparison uses the same mirror convention in the 37-sample sweep',()=>{
  const old=ref.at(-1).tracks[1];
  for(const edit of ['exchange leaves','reflect the mechanism','scale down','translate along spine']){
    const variant=trace(compile(duplicate[edit]));
    assert(gap(old,variant.tracks[1]).distance<1e-7,edit);
    assert.equal(variant.shape,ref.at(-1).shape);
  }
});
test('a name, caption, altered width or repeated branch cannot buy originality',()=>{
  const t=trace(compile(strong));
  const variant=strong.replace('B A.aft 14 220','B A.aft 15 218').replace('Turning Glass','Turning...Glass!');
  assert.equal(trace(compile(variant)).shape,t.shape);
  assert.equal(evaluate(variant,[...historyV1,t]).editing.freshTitle,false);
  const caption=strong.replace('A ripple climbs the bright ridge','A sculpture unfolds within the fold!!');
  assert.throws(()=>admit(caption,historyV1),e=>e.evidence.editorial.includes('freshCaption')&&!e.evidence.failures.length);
  assert.equal(trace(compile(duplicate['repeat a wing'])).shape,ref.at(-1).shape);
});
test('small end fold cannot claim a new route on behalf of a familiar pair',()=>{
  const small=strong.replace('23 202 7 12','108 18 7 12'),r=evaluate(small);
  assert(r.parts.at(-1).distinct&&!r.parts.at(-1).substantial);
  assert(!r.checks.newCoupling);
});
test('adding an idle root blocks admission and copied passengers dilute the area score',()=>{
  const narrow=strong.replace(/(ridge . .*? )(\d+) (\d+) /g,(_,a,x,w)=>a+(+x+55)+' '+(w-110)+' ');
  const r=evaluate(narrow+'ridge E book 6 50 11 11 44\n');
  assert(!r.checks.allCarriers);
  const many=evaluate(narrow+'ridge E book 4 56 15 16 81\nridge F E.aft 8 48 10 10 63\nridge G book 188 56 15 16 81\nridge H G.aft 192 48 10 10 63\n');
  assert(!many.checks.majority&&!many.checks.carriedPaper);
});
test('a closed or masked part does not receive visibility credit',()=>{
  const face=(part,depth,kind)=>({part,kind,xyz:[[0,0,depth],[20,0,depth],[20,10,depth],[0,10,depth]]});
  for(const fs of [[face('A',0,'slope'),face('BASE',1,'front')],[face('BASE',1,'front'),face('A',0,'slope')]]){
    assert.equal(coverage(fs,[0,0,1]).A,0);
    assert.equal(coverage(fs,[0,0,-1]).A,200);
  }
  const m=compile(strong),sig=trace(m);
  const q=report(m,sig,historyV1,{screen:false});
  assert.equal(q.status,'rejected');assert.deepEqual(q.failures,['visibilityChecked']);
});
test('a single endpoint spike or an old movement split between different designs fails',()=>{
  const m=compile(strong),t=trace(m);
  const spike=structuredClone(t.tracks[1]);spike.dense.at(-1)[1]+=2;
  const g=gap(spike,t.tracks[1]);assert(g.distance>.18&&g.frames===1);
  const mosaic=t.tracks.slice(1).map((x,i)=>({title:'Example '+i,caption:'Prior '+i,tracks:[x],shape:'unrelated',pairs:[]}));
  const r=report(m,t,[...historyV1,...mosaic]);
  assert(!r.checks.twoIndependent&&r.parts.every(p=>!p.distinct));
});
test('the complete original chain is pinned and a plausible v1-only record 0104 is refused',t=>{
  const dir=fixture(t),dst=path.join(dir,'proposals'),old=audit(dir);
  assert.equal(old.head,baseline.head);
  const link=(prior,key,src)=>require('node:crypto').createHash('sha256').update(prior+'\n'+key+'\n'+src).digest('hex').slice(0,16);
  const next=path.join(dst,'0104-turning-glass-'+link(old.head,'turning-glass',base)+'.fold');
  fs.writeFileSync(next,base);
  assert.throws(()=>audit(dir),/Originality v2/);
  fs.unlinkSync(next);
  const last=old.entries.at(-1);
  fs.unlinkSync(path.join(dst,last.key));
  assert.throws(()=>audit(dir),/Restore all 103/);
  const alt=last.src.replace(last.model.title,'Changed Ending');
  const digest=(a,b)=>require('node:crypto').createHash('sha256').update(a+'\n'+b).digest('hex');
  let prior='FoldScript 1 / Motion Lab';
  for(const e of old.entries.slice(0,-1))prior=digest(prior,e.key.replace(/^\d{4}-/,'').replace(/-[a-f0-9]{16}\.fold$/,'')+'\n'+e.src);
  fs.writeFileSync(path.join(dst,'0103-alternate-'+link(prior,'alternate',alt)+'.fold'),alt);
  assert.throws(()=>audit(dir),/Historical archive changed/);
});
test('all 100 retrospective results can be reproduced in chronological order',()=>{
  const r=require('../mechanisms/retrospective').retrospective(current);
  assert.equal(r.rows.length,100);assert.equal(r.rows[0].comparedWith,10);assert.equal(r.rows.at(-1).comparedWith,109);
  assert.equal(r.totals.simulatedPoses,72100);assert.equal(r.totals.projections,9100);
  assert.equal(r.totals.historicalPass,100);assert.equal(r.totals.mechanicalPass,0);
  assert.deepEqual(JSON.parse(JSON.stringify(r)),JSON.parse(fs.readFileSync('mechanisms/OriginalityAudit.json','utf8')));
});
