#!/usr/bin/env node
'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {performance}=require('node:perf_hooks');
const {check,source,read,hash,pins,exact,status}=require('./sources.cjs');
const {compile}=require('./index.cjs');
const {probe}=require('./probe.cjs');
const bearing=require('./bearing.cjs');

function batch(card,plan,mode='batch') {
  exact(plan,'angles controls targets');
  const {targets,angles,controls}=plan;
  check(Array.isArray(targets)&&targets.length>=1&&targets.length<=4096,'Provide 1..4096 target sets');
  const index=compile(card,{angles,controls},{fresh:mode==='fresh',materials:true});
  const ranks=targets.map(t=>index.rank(t)[0]??null);
  const first=ranks[0];
  const final=mode==='rank'?null:index.confirm(targets[0]);
  const action=!first?'BLOCKED':!final?'RANK ONLY':final.design?'RESEARCH ONLY':'BLOCKED';
  const s=index.summary, winner=final?.attempts.at(-1);
  const summary={...status,action,briefs:targets.length,nominalConfigurations:s.configurations,
    nominalRejected:s.nominalRejected,rejectedAtMaterialCorners:s.materialRejected,materialSurvivors:s.materialSurvivors,
    computed:{local:s.sweeps,corners:s.cornerSweeps},reused:{local:s.reused,corners:s.cornerReused},
    firstLocalFailure:s.localFailures[0]??s.materialFailures[0]??null,
    attachmentMm:first?Object.fromEntries(controls.map((c,i)=>[c.id,first.stations[i]])):null,
    firstErrorMm:first?.rmseMm??null,wholeCardsChecked:final?.attempts.length??0,
    cornersPassed:winner?.materials.filter(c=>c.screen).length??null,
    warning:'Only the first brief is eligible for a full recheck. Parameter variants need their own print marks and physical trials.'};
  const {design,...confirmation}=final??{};
  return {summary,details:{grid:s,plan,ranks,confirmation:final?confirmation:null},design};
}
function store(record,inputs) {
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'foldscript-batch-'));
  const files={};
  function write(name,data) {
    const bytes=JSON.stringify(data,null,1)+'\n';
    fs.writeFileSync(path.join(dir,name),bytes,{flag:'wx',mode:0o600});
    files[name]=hash(bytes);
  }
  write('details.json',record.details);
  if(record.design) write('candidate.json',record.design);
  const engine={};
  for(const key of ['sources.cjs','run.cjs','index.cjs','probe.cjs','bearing.cjs','orchard-map.cjs','materials.cjs']) {
    engine[key]=hash(read(path.join(__dirname,key)));
  }
  const summary={...record.summary,inputSHA256:inputs};
  write('summary.json',summary);
  write('manifest.json',{node:process.version,inputs,pins,engine,files:{...files},
    tables:{geometry:require('./orchard-map.cjs').digest,materials:require('./materials.cjs').digest}});
  return {...summary,directory:dir};
}
function main([cmd='batch',...args]) {
  const started=performance.now(),inputs={};
  function load(file,label,max) {
    const r=source(file,max);inputs[label]=r.sha256;return r.data;
  }
  let result;
  if(['rank','batch','fresh'].includes(cmd)&&args.length<=2) {
    const plan=load(args[0]??path.join(__dirname,'plan.json'),'plan',2000000);
    const card=load(args[1]??path.join(__dirname,'../foldscript-v5/orchard.json'),'card');
    result=batch(card,plan,cmd);
  } else if(cmd==='probe'&&args.length>=1&&args.length<=17) {
    const card=load(args[0],'card');
    const prior=args.slice(1).map((file,i)=>load(file,'prior'+i));
    const r=probe(card,prior);
    const summary={...status,id:r.id,screen:r.screen.error??r.screen.status,closure:r.screen.closure,
      cornersPassed:r.materials?.filter(x=>x.screen).length??null,firstMaterialFailure:r.materials?.find(x=>x.error),
      repeatedFamilies:r.repeatedFamilies,comparison:r.comparison?.error??r.comparison?.witness,
      sampledOpposedHeight:r.motion?.strongestOpposedHeight,limits:r.limits};
    result={summary,details:r};
  } else if(cmd==='binding'&&args.length===1) {
    const settings=load(args[0],'settings',16384),r=bearing.decide(settings);
    result={summary:{...status,action:r.action,proof:r.proof,errors:r.errors,first:r.result?.first??null},details:{settings,...r}};
  } else if(['audit','screen'].includes(cmd)&&!args.length) {
    const r=bearing.sweep(cmd);
    result={summary:{...r.summary,counts:r.summary.counts.map(({firstContact,...counts})=>counts)},details:r};
  } else throw Error('node run.cjs [batch|rank|fresh [plan.json [card.json]] | probe card.json [prior.json ...] | binding settings.json | screen | audit]');
  result.summary.mode=cmd;
  result.summary.workMs=performance.now()-started;
  return store(result,inputs);
}
if(require.main===module) try {
  const r=main(process.argv.slice(2));
  console.log(JSON.stringify(r,null,2));
  if(r.action==='BLOCKED') process.exitCode=2;
} catch(e) {console.error('Stopped: '+e.message);process.exitCode=1}
module.exports={batch,main};
