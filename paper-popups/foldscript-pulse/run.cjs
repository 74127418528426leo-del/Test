#!/usr/bin/env node
'use strict';
// Print a small decision record. Results, failures and exact inputs go to
// fresh, private, per-run directories. No automatic edits or publication.
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {performance}=require('node:perf_hooks');
const {check,read,hash,digest,status,pins,batchPins,exact}=require('./bridge.cjs');
const reports=require('./reports.cjs'),controls=require('./controls.cjs');
const relay=require('./relay.cjs'),pairing=require('./pairing.cjs'),hinge=require('./hinge.cjs');

function review(mode,card,plan){
  exact(plan,'angles controls targets');
  const {angles,controls,targets}=plan;
  const index=reports.prepare(card,{angles,controls},{fresh:mode==='fresh'});
  const ranked=index.select(targets),first=ranked[0];
  const direct=first&&mode!=='screen'?index.verify(first.stations):null;
  const action=!first?'BLOCKED':direct?.accepted?'NUMERICAL REVIEW ONLY':'COMPOSED ONLY';
  const s=index.summary;
  const summary={action,briefs:targets.length,uniqueChoices:new Set(ranked.filter(Boolean).map(r=>JSON.stringify(r.stations))).size,
    composedReports:ranked.filter(Boolean).length*9,wholeCardsReplayed:direct?1:0,
    localChecks:s.localChecks,cornerChecks:s.cornerChecks,usedPublishedTable:s.reused,
    eligible:s.material,firstBlockedGroup:s.failures[0]??null,
    chosen:first?Object.fromEntries(index.order.map((id,i)=>[id,first.stations[i]])):null,
    firstRmsMm:first?.rmseMm??null,fullCornersPassed:direct?.materials?.filter(r=>r.screen).length??null,
    limits:'Each brief is a target. Only the first can get a direct whole-card replay. A changed card needs new print marks and a bench test.'};
  const {design,...verified}=direct??{};
  return {summary,details:{grid:s,ranked,verified:direct?verified:null},design};
}
function research(card,request,mode){
  exact(request,'changes grid');
  const {changes,grid}=request;
  check(Array.isArray(changes)&&changes.length>0&&changes.length<=256,'Expected 1..256 frozen proposals');
  if(mode==='triage'||mode==='stack'){
    const result=require('./stress.cjs').study(card,changes[0],mode);
    const {commonMm,closedOnly,exhaustive,groups,limits}=result;
    return {summary:{action:closedOnly?'CLOSURE ONLY':'SIMULTANEOUS ERROR STUDY',
      commonMm,closedOnly,exhaustive,selected:0,fields:result.fields.length,
      counts:groups.map(({samples,first,...r})=>r),firstFailure:groups.find(r=>r.first)?.first??null,limits},details:result};
  }
  if(mode==='pair'){
    const result=pairing.paired(card,changes[0]);
    return {summary:{action:'PAIRED ERROR STUDY',offsetMm:result.mm,independentClosure:result.independent.counts,
      paired:result.counts.map(({first,...r})=>r),firstFailure:result.counts.find(r=>r.first)?.first,
      limits:result.limitations},details:result};
  }
  const family=controls.prepare(card,grid);
  const rows=changes.map(change=>{
    const stress=relay.challenge(card,change);
    return {digest:digest(change),nearest:family.nearest(change),stress};
  });
  const selected=relay.fullStudy(card,changes[0]);
  const control=family.review(changes[0]);
  const summary={action:'EXPERIMENT ONLY',proposals:rows.length,gridPoints:family.summary.tested,validControls:family.summary.valid,
    nearestControl:rows[0].nearest,closestReviewed:control.closest?{q:control.closest.q,L:control.closest.L,rmseMm:control.closest.rmseMm}:null,
    firstNominalFailure:selected.nominal.first,passingStockCorners:selected.corners.filter(r=>!r.report.first).length,
    stressOnFirst:rows[0].stress.counts.map(({first,...r})=>r),
    firstClosedFlag:rows[0].stress.rows.find(r=>r.first)??null,
    limits:'Only the first proposal has full sweeps here. Screens use conservative strip envelopes. Equal-arm comparisons cover one parameter grid. No novelty decision.'};
  return {summary,details:{family:family.summary,rows,selected,control}};
}
function main(argv){
  const [mode='review',...args]=argv,start=performance.now(),inputs={};
  function load(file,key,max=100000){
    const raw=read(file,max);
    const data=JSON.parse(raw.toString('utf8'));
    inputs[key]={raw,sha256:hash(raw)};
    return data;
  }
  let output;
  if(['screen','review','fresh'].includes(mode)&&args.length<=2){
    const plan=load(args[0]??path.join(__dirname,'../foldscript-batch/plan.json'),'plan',2000000);
    const card=load(args[1]??path.join(__dirname,'../foldscript-v5/orchard.json'),'card');
    output=review(mode,card,plan);
  }else if(['relay','pair','triage','stack'].includes(mode)&&args.length===2){
    const card=load(args[0],'card'),request=load(args[1],'experiment',2000000);
    output=research(card,request,mode);
  }else if(mode==='hinge'&&!args.length){
    const result=hinge.diagnose();
    output={summary:{action:'BINDING BLOCKED',...result.summary,limits:result.limits},details:result};
  }else throw Error('node run.cjs [screen|review|fresh [plan.json [card.json]] | relay|pair|triage|stack card.json experiment.json | hinge]');
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'foldscript-pulse-')),files={};
  function save(name,data){
    const bytes=Buffer.isBuffer(data)?data:Buffer.from(JSON.stringify(data)+'\n');
    fs.writeFileSync(path.join(dir,name),bytes,{mode:0o600,flag:'wx'});
    files[name]=hash(bytes);
  }
  for(const [key,item] of Object.entries(inputs))save(key+'.json',item.raw);
  if(output.design) save('candidate.json',Buffer.from(JSON.stringify(output.design,null,1)+'\n'));
  save('details.json',output.details);
  const summary={...status,mode,...output.summary,workMs:performance.now()-start,
    inputSHA256:Object.fromEntries(Object.entries(inputs).map(([key,r])=>[key,r.sha256])),
    candidateSHA256:files['candidate.json']??null};
  save('summary.json',summary);
  const engine={};
  for(const name of ['bridge','run','reports','controls','relay','hinge','pairing','stress'])
    engine[name]=hash(read(path.join(__dirname,name+'.cjs')));
  save('manifest.json',{node:process.version,engine,batchPins,pins,table:reports.tableHash,files:{...files}});
  return {...summary,directory:dir};
}
if(require.main===module)try{
  const result=main(process.argv.slice(2));
  console.log(JSON.stringify(result));
  if(result.action==='BLOCKED') process.exitCode=2;
}catch(e){console.error('Stopped: '+e.message);process.exitCode=1}
module.exports={review,research,main};
