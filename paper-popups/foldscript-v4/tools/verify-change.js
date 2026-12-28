'use strict';
// This file must be loaded from a separately pinned, trusted release.
// Never import modules or execute scripts from the submission.
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {execFileSync}=require('node:child_process');
const {check}=require('../src/engine'),{audit}=require('../src/ledger');
const prefix='paper-popups/foldscript-v4/';
const allowed=/^(experiments|hypotheses|trials|evidence)\/[a-z0-9-]+\.json$/;
function verify(repo,anchor,base,tip){
  for(const s of [anchor,base,tip])check(/^[0-9a-f]{40}$/.test(s)&&!/^0+$/.test(s),'Full commit identifiers required.');
  const git=(...args)=>execFileSync('git',['--no-replace-objects',...args],{cwd:repo,encoding:'utf8',maxBuffer:10*1024*1024});
  git('merge-base','--is-ancestor',anchor,base);
  const changes=(parent,sha,paths=[])=>{
    const diff=git('diff-tree','--no-commit-id','--no-renames','--name-status','-r','-z',parent,sha,'--',...paths).split('\0');
    check(diff.pop()===''&&diff.length%2===0,'Malformed diff.');
    const added=[];
    for(let i=0;i<diff.length;i+=2){
      const file=diff[i+1],rel=file.slice(prefix.length);
      check(diff[i]==='A'&&file.startsWith(prefix)&&allowed.test(rel),'Only new research JSON is allowed. Rejected '+file);
      added.push(rel);
    }
    return added;
  };
  function pair(sha,expected){
    const parent=git('show','-s','--format=%P',sha).trim();
    check(/^[0-9a-f]{40}$/.test(parent)&&(!expected||parent===expected),'One direct commit on the observed parent is required.');
    const files=changes(parent,sha);
    check(files.length===2&&files.filter(f=>f.startsWith('evidence/')).length===1,'Add exactly one source and one receipt.');
    return files;
  }
  pair(tip,base);
  const additions=changes(anchor,tip,[prefix]);
  const hashes=git('log','--reverse','--full-history','--format=%H',anchor+'..'+tip,'--',prefix).trim().split('\n');
  check(hashes.at(-1)===tip&&hashes.length*2===additions.length,'History must be append-only.');
  const pairs=hashes.map(h=>pair(h));
  const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'foldlab-'));
  try{
    const folders=['experiments','hypotheses','trials','evidence'];
    const lines=git('ls-tree','-rlz',tip,'--',...folders.map(k=>prefix+k)).split('\0').filter(Boolean);
    for(const line of lines){
      const entry=/^100644 blob ([0-9a-f]{40}) +([0-9]+)\t([^\0]+)$/.exec(line);
      check(entry&&Number(entry[2])<=100000&&entry[3].startsWith(prefix),'Only small regular files are allowed.');
      const key=entry[3].slice(prefix.length);
      check(allowed.test(key),'Unexpected evidence path.');
      const bytes=git('cat-file','blob',entry[1]);
      check(Buffer.byteLength(bytes)===Number(entry[2]),'Unexpected blob size.');
      const name=path.join(tmp,key);fs.mkdirSync(path.dirname(name),{recursive:true});fs.writeFileSync(name,bytes,{flag:'wx'});
    }
    const db=audit(tmp);
    check(db.entries.length>=pairs.length,'Missing ledger entries.');
    const tail=db.entries.slice(-pairs.length);
    pairs.forEach((files,i)=>check(files.includes(tail[i].key)&&files.includes(tail[i].receipt.source),'The receipt must be appended in order.'));
    const e=tail.at(-1);
    return {status:'replayed',commit:tip,head:db.head,records:db.entries.length,id:e.data.id,
      classification:e.receipt.result.status,flags:e.receipt.result.flags,certified:false};
  }finally{fs.rmSync(tmp,{recursive:true,force:true});}
}
if(require.main===module){
  try{console.log(JSON.stringify(verify(process.cwd(),...process.argv.slice(2)),null,2));}
  catch(e){console.error('REJECTED · '+e.message);process.exitCode=1;}
}
module.exports={verify};
