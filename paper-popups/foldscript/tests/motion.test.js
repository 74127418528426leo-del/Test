'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {pose,sub,length,dot,cross}=require('../src/geometry');
const {compile,inspect}=require('../src/compiler');
const {admit,index,trace,score,limit}=require('../src/motions');
const {invent,families}=require('../src/invent');
const {audit,run,catalogue}=require('../mechanisms/luna');
const read=key=>fs.readFileSync('mechanisms/library/'+key+'.fold','utf8');
const seed=read('seed'),ref=index(catalogue.map(read)),current=audit();
function fixture(t){
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'luna-check-'));
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
  for(const key of ['library','proposals'])fs.cpSync(path.resolve('mechanisms',key),path.join(dir,key),{recursive:true});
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
  const history=current.archive.slice();
  const r=invent(type,'Spring '+type,history,'42');
  assert.equal(r.model.report.poses,721);history.push(r.signature);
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
  const dir=fixture(t),dst=path.join(dir,'proposals','0099-missing-0000000000000000.fold');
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
  fs.cpSync(path.resolve('mechanisms'),store,{recursive:true});
  handoff(['start',head,tmp],root);
  assert.throws(()=>handoff(['ready','b'.repeat(40),tmp],root),/Branch changed/);
  assert.throws(()=>handoff(['ready',head,tmp],root),/one new/);
  const entry=run(['create','silver-moon','weave'],store);
  const checked=handoff(['ready',head,tmp],root);
  assert.equal(checked.expected_sha,head);
  assert(checked.path.endsWith(entry.saved));
  const result=require('node:child_process').execFileSync('git',['hash-object',path.join(root,entry.saved)],{encoding:'utf8'}).trim();
  assert.equal(checked.gitBlob,result);
  fs.writeFileSync(path.join(root,'unrelated.txt'),'no');
  assert.throws(()=>handoff(['ready',head,tmp],root),/one new/);
  fs.appendFileSync(path.join(store,'luna.js'),'\n');
  assert.throws(()=>handoff(['ready',head,tmp],root),/Unexpected edit/);
});
