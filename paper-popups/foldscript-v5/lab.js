'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {check}=require('./src/model'),{inspect}=require('./src/gate'),{qualify}=require('./src/study');
const {engine,evaluate,csv}=require('./src/legacy.cjs');
const card=require('./orchard.json'),root=path.resolve(process.env.V4||path.join(__dirname,'../foldscript-v4'));
function read(file){
  const st=fs.lstatSync(file);check(st.isFile()&&st.size<=100000,'Expected small regular file');
  return JSON.parse(fs.readFileSync(file,'utf8'));
}
function corners(s){
  const result=[];
  for(const paper of [-.02,.02])for(const gap of [-.1,.1])for(const mount of [-.03,.03]){
    const q={...s,paper:s.paper+paper,gap:s.gap+gap,mount:s.mount+mount};
    const r=inspect(q);
    result.push({paper:q.paper,gap:q.gap,mount:q.mount,maxTilt:r.closure.maxTilt,edge:r.closure.minEdgeMargin,spine:r.spineMargin,angles:r.angles,overlaps:r.overlaps});
  }
  return result;
}
function replay(){
  const dir=path.join(root,'experiments'),lib=engine(root);
  const legacy=fs.readdirSync(dir).filter(f=>f.endsWith('.json')).sort().map(name=>{
    const file=path.join(dir,name);
    return {...evaluate(read(file),lib),sourceSHA256:crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')};
  });
  check(legacy.length===11&&legacy.every(v=>v.status==='REJECT'&&v.solidCoverOnlyOverlapSamples>0),'Archive baseline changed');
  const sample={...card,width:56,depth:119,parts:card.parts.filter(q=>['A','AL1','AR1'].includes(q.id)).map(q=>({...q,x:q.x+3}))};
  return {design:card.id,nominal:inspect(card),practice:inspect(sample),corners:corners(card),legacy,
    status:'Model screen only. No physical prototypes or new primitives certified.'};
}
function report(record=false){
  const r=replay();
  const text=JSON.stringify(r,(k,v)=>typeof v==='number'?Number(v.toFixed(8)):v,2)+'\n';
  for(const [name,data] of [['replay.json',text],['legacy.csv',csv(r.legacy)+'\n']]){
    const f=path.join(__dirname,'results',name);
    if(record)fs.writeFileSync(f,data);else assert.equal(fs.readFileSync(f,'utf8'),data,'Recomputed '+name+' differs from release');
  }
  console.log(JSON.stringify({nominal:r.nominal,practice:r.practice.angles,materialCorners:r.corners.length,legacyRejected:r.legacy.length},null,2));
}
function screen(candidate,history){
  const r=qualify(candidate,[...history,require('./src/control').control()]);r.corners=corners(candidate);return r;
}
if(require.main===module)try{
  const [, ,cmd,file]=process.argv;
  if(cmd==='audit'||cmd==='record')report(cmd==='record');
  else if(cmd==='check')console.log(JSON.stringify(inspect(read(file)),null,2));
  else if(cmd==='study'){
    const folder=path.join(__dirname,'studies');
    const history=fs.readdirSync(folder).filter(n=>n.endsWith('.json')&&path.resolve(folder,n)!==path.resolve(file)).map(n=>read(path.join(folder,n)));
    console.log(JSON.stringify(screen(read(file),[card,...history]),null,2));
  }else throw Error('Use audit | check FILE | study FILE | record (maintainer rebuild)');
}catch(err){console.error('Rejected: '+err.message.slice(0,340));process.exitCode=1}
module.exports={replay,screen,corners};
