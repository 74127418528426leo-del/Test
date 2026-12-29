#!/usr/bin/env node
'use strict';
// One local research pass. All detailed evidence goes to a fresh scratch
// directory, never a study, release or certificate. No network requests.
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),crypto=require('node:crypto');
const fast=require('./fast.cjs'),{rank}=require('./grid.cjs'),{orchard}=require('./orchard.cjs');
const assert=require('node:assert/strict');
function session(input={}){
  assert.ok(input&&Object.getPrototypeOf(input)===Object.prototype);
  assert.ok(Object.keys(input).every(k=>['binding','draws','keep','grid'].includes(k)),'Use binding, draws, keep or grid');
  const config=fast.settings(input.binding);
  const spec=input.grid??require('./grid.json');
  const evidence={binding:config,grid:spec};
  const baseline=fast.evaluate(config);
  const measure=fast.measure(config,Array.from({length:1441},(_,i)=>i/8));
  const stress=fast.stress(config);
  const ranking=fast.search(config,input.draws??10000,input.keep??3);
  const candidates=ranking.shortlist.map(r=>{
    const model=fast.settings({...config,...r.patch});
    const check=fast.evaluate(model);
    const tolerance=fast.stress(model);
    return {model,check,tolerance};
  });
  const city=rank(orchard,spec);
  const gates=stress.profilesWithCollision;
  const improvements=ranking.shortlist.filter(r=>measure.balancedMm!=null&&r.event.balancedMm>measure.balancedMm).length;
  const summary={
    status:'RESEARCH ONLY',certified:false,physicalTrials:0,inventionCredit:0,
    binding:{poses:2162,nominalProblems:baseline.errors,clearanceCasesFailed:stress.stopInterferences,
      collisionCasesFailed:gates,unsolvedCases:stress.profilesUnsolved,stressCases:stress.profiles},
    search:{draws:ranking.draws,coarseSurvivors:ranking.coarseSurvivors,fullReplays:ranking.denseReplays,
      selected:candidates.length,betterBalancedMotion:improvements,collisionCasesPerSelection:candidates.map(r=>r.tolerance.profilesWithCollision)},
    orchard:{combinations:city.combinations,nominalSurvivors:city.nominalSurvivors,finalist:city.selection?.attachmentMm||null,
      materialCorners:city.selection?.corners||0},
    next:gates||stress.profilesUnsolved?'Resolve the first contact in stress.json. Recheck changed dimensions before adding artwork.':'Inspect edge gaps and real hinge retention. Keep the study unapproved.'
  };
  return {summary,evidence,baseline,measure,stress,ranking,candidates,city};
}
function save(record){
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'foldscript-research-'));
  const hashes={};
  for(const [name,data] of Object.entries(record)){
    const bytes=JSON.stringify(data,null,2)+'\n';
    fs.writeFileSync(path.join(dir,name+'.json'),bytes,{flag:'wx',mode:0o600});
    hashes[name+'.json']=crypto.createHash('sha256').update(bytes).digest('hex');
  }
  for(const file of ['fast.cjs','orchard.cjs','grid.cjs','sprint.cjs'])hashes[file]=crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,file))).digest('hex');
  fs.writeFileSync(path.join(dir,'manifest.json'),JSON.stringify({node:process.version,hashes},null,2)+'\n',{flag:'wx'});
  return dir;
}
module.exports={session};
if(require.main===module)try{
  const [file,...extra]=process.argv.slice(2);
  assert.equal(extra.length,0,'node sprint.cjs [config.json]');
  let input={};
  if(file){
    const st=fs.lstatSync(file);assert.ok(st.isFile()&&st.size<100000);
    input=JSON.parse(fs.readFileSync(file,'utf8'));
  }
  const run=session(input),dir=save(run);
  console.log(JSON.stringify({details:dir,...run.summary},null,2));
}catch(e){console.error('Stopped: '+e.message);process.exitCode=1}
