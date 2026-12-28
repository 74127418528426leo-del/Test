'use strict';
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),vm=require('node:vm');
const {test}=require('node:test'),assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const {verify}=require('../tools/verify-change'),{record,hash}=require('../src/ledger'),{build}=require('../tools/build');
const root=path.resolve(__dirname,'..');
const site=fs.readFileSync(path.join(root,'site/index.html'),'utf8');
const source=site.split('<script>')[1].split('</script>')[0];
test('the distributable is offline and syntax-valid',()=>{
  assert.ok(site.includes('data:font/ttf;base64,'));
  assert.doesNotMatch(site,/<script[^>]*src=|<iframe|\bfetch\(|\beval\(/i);new vm.Script(source);
  // A snapshot can lag an append-only ledger. Test exact reproduction on release.
  const db=require('../src/ledger').audit(root);
  if(site.includes(db.head)&&fs.existsSync(path.join(root,'..','fonts/dm-sans/OFL.txt')))assert.equal(build(),site);
});
function harness(query=''){
  const nodes={},views=[],clicks=[],frames=new Map();
  let frame=0,paint;
  class Element {
    constructor(){this.children=[];this.dataset={};this.attrs={};this.clientWidth=340;this.clientHeight=220;}
    getContext(){return {putImageData(v){paint=hash(v.data);},clearRect(){paint=null;}};}
    setAttribute(k,v){this.attrs[k]=v;}
    appendChild(c){this.children.push(c);}
    replaceChildren(){this.children=[];}
    click(){clicks.push(this.download);}
    focus(){} remove(){} scrollIntoView(){}
    getBoundingClientRect(){return {width:400,left:0};}
  }
  for(const [,id] of site.matchAll(/\bid="([a-zA-Z0-9]+)"/g))nodes[id]=new Element();
  for(const k of ['orbit','side','top']){
    const el=new Element();el.dataset.view=k;views.push(el);
  }
  const document={body:new Element(),getElementById(key){
    if(key==='cursor'||/^v[0-9]+$/.test(key))return nodes[key]??=new Element();
    assert.ok(nodes[key],'Missing element '+key);return nodes[key];
  },createElement:()=>new Element(),querySelectorAll:()=>views,addEventListener(){}};
  const window={location:{search:query},addEventListener(){},devicePixelRatio:1};
  const context={document,window,URLSearchParams,URL,Blob,TextEncoder,setTimeout:fn=>fn(),
    requestAnimationFrame:fn=>{frames.set(++frame,fn);return frame;},cancelAnimationFrame:id=>frames.delete(id),
    ImageData:class{constructor(data,w,h){assert.equal(data.length,w*h*4);this.data=data;}}};
  vm.runInNewContext(source,context,{timeout:30000});
  return {nodes,views,clicks,getFrame:()=>paint,tick(n){frames.get(frame)(n);}};
}
test('offline studio initializes, changes controls, seeks and renders a different camera',()=>{
  const {nodes:x,getFrame,views,tick}=harness();assert.equal(x.title.textContent,'Channel Bridge');
  assert.match(x.metrics.innerHTML,/0 \/ 757/);
  const first=getFrame();x.control.onclick();assert.notEqual(first,getFrame());x.nominal.onclick();
  x.turn.onclick();assert.equal(x.readout.textContent,'87.5°');
  x.plot.onclick({clientX:219});assert.equal(x.readout.textContent,'90.0°');
  const pose=getFrame();views[1].onclick();assert.notEqual(pose,getFrame());
  x.play.onclick();tick(30);tick(90);assert.notEqual(x.readout.textContent,'90.0°');x.play.onclick();
  x.evolution.children[0].onclick();assert.match(x.title.textContent,/Shared-Slider/);assert.match(x.metrics.innerHTML,/757 \/ 757/);
});
test('the studio rejects broken drafts and saves the last successfully run design',()=>{
  const {nodes:x,clicks}=harness('?study=return-shuttle');assert.equal(x.title.textContent,'Return Shuttle');
  x.source.value='{"script":1}';x.run.onclick();assert.match(x.status.textContent,/Stopped/);
  x.reset.onclick();const q=JSON.parse(x.source.value);q.title='Alternate test';q.id='local-test';x.source.value=JSON.stringify(q);
  x.run.onclick();assert.equal(x.title.textContent,'Alternate test');assert.equal(x.selector.value,'@local');
  x.ideaDraft.onclick();x.run.onclick();assert.match(x.status.textContent,/Hypothesis only/);
  x.saveSource.onclick();x.saveReport.onclick();x.saveCSV.onclick();x.paper.value='A4';x.paper.onchange();x.sheets.children[0].onclick();
  assert.deepEqual(clicks,['local-test.json','local-test-report.json','local-test-motion.csv','local-test-A4-1.svg']);
});
test('trusted verifier accepts a clean two-file append and rejects changed history, added code and forged results',t=>{
  const repo=fs.mkdtempSync(path.join(os.tmpdir(),'v4-git-'));
  t.after(()=>fs.rmSync(repo,{recursive:true,force:true}));
  const git=(...args)=>execFileSync('git',args,{cwd:repo,encoding:'utf8'}).trim();
  const dir=path.join(repo,'paper-popups/foldscript-v4');fs.mkdirSync(dir,{recursive:true});
  git('init','-q');git('config','user.name','Local Test');git('config','user.email','test@example.invalid');git('config','commit.gpgSign','false');
  const commit=()=>{git('add','.');git('commit','-qm','Unit test only');return git('rev-parse','HEAD');};
  fs.writeFileSync(path.join(dir,'verifier.js'),'trusted');const anchor=commit();
  fs.writeFileSync(path.join(repo,'other.md'),'Unrelated release');const base=commit();
  const first=record(dir,require('../hypotheses/dwell-cam.json')),tip=commit();
  assert.equal(verify(repo,anchor,base,tip).head,first.head);
  assert.throws(()=>verify(repo,anchor,anchor,tip),/direct/);
  const next=record(dir,require('../experiments/shared-slider.json')),good=commit();
  assert.equal(verify(repo,anchor,tip,good).records,2);
  const r=path.join(dir,next.files[1]);const raw=fs.readFileSync(r,'utf8');
  git('reset','--soft',tip);fs.writeFileSync(r,raw.replace('experimental model','certified model'));const fake=commit();
  assert.throws(()=>verify(repo,anchor,tip,fake),/differs/);
  git('reset','--soft',tip);fs.writeFileSync(r,raw);fs.writeFileSync(path.join(dir,'verifier.js'),'spoof');const spoof=commit();
  assert.throws(()=>verify(repo,anchor,tip,spoof),/Only new/);
  fs.writeFileSync(path.join(dir,'verifier.js'),'trusted');const rollback=commit();
  assert.throws(()=>verify(repo,anchor,spoof,rollback),/Only new/);
});
