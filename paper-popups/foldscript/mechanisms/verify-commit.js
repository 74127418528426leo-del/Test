#!/usr/bin/env node
'use strict';
// Run only the validator at the designated release commit. Read proposals
// as small, regular Git blobs without checking out or importing the tip.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {execFileSync}=require('node:child_process');
const {audit,baseline,catalogue,claims}=require('./luna');
const {form,validateReview}=require('./handoff');
const {related}=require('../src/editorial');
const prefix='paper-popups/foldscript/mechanisms/',proposals=prefix+'proposals/';
function check(ok,why){if(!ok)throw Error(why);}
function verifyCommit(repo,anchor,base,tip){
  for(const sha of [anchor,base,tip])check(/^[a-f0-9]{40}$/.test(sha)&&!/^0+$/.test(sha),'Three full commit IDs are required.');
  const git=(...args)=>execFileSync('git',['--no-replace-objects',...args],{cwd:repo,encoding:'utf8',maxBuffer:8*1024*1024});
  const list=str=>str.trim().split('\n').filter(Boolean);
  git('merge-base','--is-ancestor',anchor,base);
  function singleChange(hash,expected){
    const parent=git('show','-s','--format=%P',hash).trim();
    check(/^[0-9a-f]{40}$/.test(parent)&&(!expected||parent===expected),'Only one direct commit on the observed parent is permitted.');
    const diff=git('diff-tree','--no-commit-id','--no-renames','--name-status','-r','-z',parent,hash).split('\0');
    check(diff.length===3&&diff[0]==='A'&&diff[1].startsWith(proposals),'A proposal commit must add exactly one file and change nothing else.');
    const key=diff[1].slice(proposals.length);
    check(/^\d{4}-[a-z0-9-]+-[a-f0-9]{16}\.fold$/.test(key),'Only a numbered proposal can be added.');
    const message=git('show','-s','--format=%B',hash).trimEnd();
    check(message.startsWith('FoldScript v3 motion candidate '+key+'\n\n')&&Buffer.byteLength(message)<21000,'Missing or invalid public review receipt.');
    const review=JSON.parse(message.slice(message.indexOf('\n\n')+2));
    const blob=git('rev-parse',hash+':'+proposals+key).trim();
    check(review.head===parent&&review.gitBlob===blob,'Review does not identify the exact parent and uploaded blob.');
    return {key,parent,review,blob,message};
  }
  const last=singleChange(tip,base);
  const commits=list(git('log','--reverse','--format=%H',anchor+'..'+tip,'--',proposals));
  check(commits.at(-1)===tip,'Incomplete proposal history.');
  const history=commits.map(k=>k===tip?last:singleChange(k));
  // No altered solver, scoring function or review data can be smuggled in
  // by splitting the change into two commits on an earlier push.
  const changes=git('diff','--name-only','--no-renames','-z',anchor,tip,'--',prefix,'paper-popups/foldscript/src/').split('\0').filter(Boolean);
  check(changes.length===history.length&&history.every(r=>changes.includes(proposals+r.key)),
    'The trusted source or archive changed outside the proposal process.');
  const scratch=fs.mkdtempSync(path.join(os.tmpdir(),'foldscript-commit-'));
  try{
    for(const dir of ['library','proposals']){
      fs.mkdirSync(path.join(scratch,dir));
      const tree=git('ls-tree','-z','-l',tip,prefix+dir+'/').split('\0').filter(Boolean);
      check(tree.length===(dir==='library'?catalogue.length:baseline.count+history.length+1),'Unexpected archive size.');
      for(const item of tree){
        const [meta,name]=item.split('\t'),[mode,type,id,size]=meta.trim().split(/\s+/);
        const key=name.slice((prefix+dir+'/').length);
        check(mode==='100644'&&type==='blob'&&+size<=8192&&
          (key==='README.md'||/^[a-z0-9-]+\.fold$/.test(key)),'Only small regular source blobs are allowed.');
        const bytes=execFileSync('git',['--no-replace-objects','cat-file','blob',id],{cwd:repo,maxBuffer:8192});
        fs.writeFileSync(path.join(scratch,dir,key),bytes,{flag:'wx'});
      }
    }
    const db=audit(scratch),past=[];
    for(const [i,h] of history.entries()){
      const entry=db.entries[catalogue.length+baseline.count+i];
      check(entry.key===h.key,'Commit and archive ordering differ.');
      const receipt=validateReview(h.review,entry,form(entry,h.blob,h.parent));
      check(h.message===receipt.commitMessage,'Commit message contains unverified claims or extra material.');
      const notes=[h.review.mechanicalDifference,h.review.reveal,h.review.closing,h.review.risks,...Object.values(h.review.cameraNotes)];
      check(!notes.some(v=>past.some(p=>related(v,p))),'Review narratives were recycled across proposals.');
      past.push(...notes);
    }
    const result=db.entries.at(-1).evidence;
    return {verified:tip,parent:base,anchor,blob:last.blob,chain:db.head,proposal:last.key,checkedHistory:history.length,
      grade:result.status,credited:result.credited,carried:result.carried,witness:result.witnesses[0].pair,
      observations:'submitted, independently checked against computed geometry',claims:claims(db.entries)};
  }finally{fs.rmSync(scratch,{recursive:true,force:true});}
}
function verifyRelease(db,repo=process.cwd()){
  const run=(...args)=>execFileSync('git',['--no-replace-objects',...args],{cwd:repo,encoding:'utf8'}).trim();
  const root=run('rev-parse','--show-toplevel');
  const anchor=fs.readFileSync(path.join(root,'paper-popups/foldscript/TRUSTED_RELEASE'),'utf8').trim();
  const tip=execFileSync('git',['--no-replace-objects','log','-1','--format=%H','--',proposals],{cwd:root,encoding:'utf8'}).trim();
  const result=verifyCommit(root,anchor,run('rev-parse',tip+'^'),tip);
  check(result.chain===db.head,'The working proposal list differs from reviewed Git history.');
  return result;
}
if(require.main===module){
  try{
    check(process.argv.length===5,'Pass trusted release, observed parent and candidate commit IDs.');
    console.log(JSON.stringify(verifyCommit(process.cwd(),...process.argv.slice(2)),null,2));
  }catch(e){console.error('REJECTED · '+e.message.replace(/[\r\n]/g,' ').slice(0,400));process.exitCode=1;}
}
module.exports={verifyCommit,verifyRelease};
