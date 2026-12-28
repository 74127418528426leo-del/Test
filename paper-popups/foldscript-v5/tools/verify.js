'use strict';
// Load only from the archived maintainer revision. Submissions are data.
const {execFileSync}=require('node:child_process');
const {check}=require('../src/model'),{screen}=require('../lab'),source=require('../orchard.json');
const folder='paper-popups/foldscript-v5/',filePattern=/^paper-popups\/foldscript-v5\/studies\/([a-z][a-z0-9-]{1,48})\.json$/;
const workflow='.github/workflows/foldscript-v5.yml';
function verify(repo,anchor,base,tip){
  for(const h of [anchor,base,tip])check(/^[0-9a-f]{40}$/.test(h)&&!/^0+$/.test(h),'Need full git object identifiers');
  const git=(...args)=>execFileSync('git',['--no-replace-objects',...args],{cwd:repo,encoding:'utf8',maxBuffer:2000000});
  git('merge-base','--is-ancestor',anchor,base);
  function changed(a,b,paths=[]){
    const diff=git('diff-tree','--no-commit-id','--no-renames','--name-status','-r','-z',a,b,'--',...paths).split('\0');
    check(diff.pop()===''&&diff.length%2===0,'Bad diff');
    const files=[];
    for(let i=0;i<diff.length;i+=2){
      check(diff[i]==='A','Modification, deletion or replacement');
      files.push(diff[i+1]);
    }return files;
  }
  check(git('show','-s','--format=%P',tip).trim()===base,'Submit a single commit on current base');
  const added=changed(base,tip);
  if(base===anchor&&added.length===1&&added[0]===workflow){
    return {status:'Installed V5 verifier only',certified:false};
  }
  check(added.length===1&&filePattern.test(added[0]),'One V5 study JSON only. Earlier releases are archived.');
  const prior=changed(anchor,base,[folder,'paper-popups/foldscript/','paper-popups/foldscript-v4/',workflow]);
  check(prior.includes(workflow)&&prior.every(f=>f===workflow||filePattern.test(f)),'Untrusted laboratory history');
  const log=git('log','--reverse','--format=%H',anchor+'..'+base,'--',folder,workflow).trim().split('\n');
  check(prior.length===log.length,'Laboratory changes must be append-only');
  check(git('rev-parse',log[0]+'^') .trim()===anchor&&git('rev-parse',log[0]+':'+workflow).trim()===git('rev-parse',tip+':'+workflow).trim(),'Verifier changed');
  const history=[source];
  function one(hash,file){
    const name=filePattern.exec(file)?.[1];check(name,'Invalid path');
    const row=git('ls-tree','-lz',hash,'--',file);
    const m=/^100644 blob ([0-9a-f]{40}) +([0-9]+)\t/.exec(row);
    check(m&&Number(m[2])<=100000,'Expected regular JSON <=100 kB');
    const raw=git('cat-file','blob',m[1]);
    check(Buffer.byteLength(raw)===Number(m[2]),'Invalid encoding');
    const data=JSON.parse(raw);
    check(raw===JSON.stringify(data,null,1)+'\n'&&name===data.id,'Canonical JSON and matching filename required');
    const result=screen(data,history);history.push(data);return result;
  }
  for(const h of log.slice(1)){
    const diff=changed(h+'^',h);check(diff.length===1&&prior.includes(diff[0]),'Prior addition differs');
    one(h,diff[0]);
  }
  return one(tip,added[0]);
}
module.exports={verify};
if(require.main===module)try{console.log(JSON.stringify(verify(process.cwd(),...process.argv.slice(2)),null,2))}
catch(e){console.error('Rejected: '+e.message.slice(0,250));process.exitCode=1}
