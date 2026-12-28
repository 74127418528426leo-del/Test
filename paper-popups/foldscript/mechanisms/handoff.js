#!/usr/bin/env node
'use strict';
// Reads two branch observations from a GitHub client. Require a conditional
// ref update as well to guard the interval between review and publication.
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const {audit,receipt}=require('./luna');
const {cameras}=require('../src/visibility');
const {normalize,related}=require('../src/editorial');
const repo='74127418528426leo-del/Test',branch='pop-up-cards';
function check(ok,why){if(!ok)throw Error(why);}
function snapshot(root){
  const files=Object.create(null);
  function walk(dir){
    for(const name of fs.readdirSync(dir)){
      if(['.git','node_modules','__pycache__'].includes(name))continue;
      const p=path.join(dir,name),st=fs.lstatSync(p);
      if(st.isDirectory())walk(p);
      else{
        check(st.isFile(),'Only regular files are allowed.');
        const key=path.relative(root,p).split(path.sep).join('/');
        files[key]=createHash('sha256').update(fs.readFileSync(p)).digest('hex');
      }
    }
  }
  walk(root);return files;
}
// These are accountable observations by a reviewer. Checking the named
// parts and views does not verify the honesty of the reviewer or a paper test.
function form(entry,sha,head){
  const e=entry.evidence,w=e.witnesses[0];
  const nearest=w.pair.map(id=>e.parts.find(p=>p.part===id).match);
  return {head,gitBlob:sha,pair:w.pair,nearest,reviewer:'',mechanicalDifference:'',reveal:'',
    closing:'',print:'',risks:'',cameraNotes:Object.fromEntries(Object.keys(cameras).map(k=>[k,''])),
    sharedAt:Array.from({length:3},()=>({angle:null,view:''}))};
}
function inspectReview(pathname,entry,binding){
  const stat=fs.lstatSync(pathname);
  check(stat.isFile()&&stat.size<32768,'Use the original small review file.');
  const review=JSON.parse(fs.readFileSync(pathname,'utf8'));
  return validateReview(review,entry,binding);
}
function validateReview(review,entry,binding){
  const fields=(a,b)=>a&&typeof a==='object'&&Object.keys(a).sort().join('|')===Object.keys(b).sort().join('|');
  check(fields(review,binding)&&fields(review.cameraNotes,cameras),'Unexpected review fields.');

  for(const k of ['head','gitBlob','pair','nearest'])
    check(JSON.stringify(review[k])===JSON.stringify(binding[k]),'Review must match this branch, file, pair and closest designs.');
  check(['AI','human'].includes(review.reviewer),'Identify the reviewer as AI or human.');
  const seen=[];
  for(const key of ['mechanicalDifference','reveal','closing','print','risks',...Object.keys(cameras)]){
    const value=Object.hasOwn(cameras,key)?review.cameraNotes?.[key]:review[key];
    check(typeof value==='string'&&value.length<=1200&&normalize(value).length>=20&&!/[\p{C}]/u.test(value)&&
      !seen.some(other=>related(value,other)),
      'Missing or repeated review observation for '+key+'.');
    if(Object.hasOwn(cameras,key)){
      const angles=[...value.matchAll(/\b(\d{1,3})\s*(?:°|deg(?:rees?)?\b)/gi)].map(m=>+m[1]);
      check(angles.length&&angles.every(a=>a<=180&&a%15===0),'Cite a sampled angle in the '+key+' observation.');
    }
    seen.push(value);
  }
  for(const [i,id] of binding.pair.entries()){
    check(review.mechanicalDifference.includes(binding.nearest[i])&&
      new RegExp('\\b'+id+'\\b').test(review.mechanicalDifference),'Compare both part IDs to their exact nearest matches.');
  }
  check(/\bA4\b/i.test(review.print)&&/\bLetter\b/i.test(review.print),'Discuss both A4 and Letter print previews.');
  const frames=review.sharedAt;
  check(Array.isArray(frames)&&frames.length===3&&new Set(frames.map(q=>q.angle)).size===3&&
    new Set(frames.map(q=>q.view)).size>=2,'Record three different opening angles across at least two cameras.');
  for(const q of frames)check(fields(q,{angle:0,view:''})&&entry.evidence.witnesses[0].moments.some(v=>v.angle===q.angle&&v.view===q.view),'The proposed pair is not sufficiently visible together at '+q.angle+'° in '+q.view+'.');
  check(frames.some(f=>f.angle>=45&&f.angle<=135),'Include a mid-opening observation.');
  const body=JSON.stringify(review);
  check(Buffer.byteLength(body)<=20000,'Keep public review evidence below 20 KB.');
  const commitMessage='FoldScript v3 motion candidate '+entry.key+'\n\n'+body;
  return {reviewer:review.reviewer,sharedAt:frames,commitMessage,reviewSHA256:createHash('sha256').update(body).digest('hex'),
    declaration:'Reviewer supplied observations. Physical testing and principle novelty remain unverified.'};
}
function handoff(args,root=path.resolve(__dirname,'..')){
  const [action,head,out]=args;
  check(args.length===3&&['start','review','ready'].includes(action)&&/^[0-9a-f]{40}$/.test(head),'Use start, review or ready, a freshly read 40-character GitHub branch SHA and the same external scratch file.');
  const dir=fs.realpathSync(path.dirname(path.resolve(out)));
  check(dir!==root&&!dir.startsWith(root+path.sep),'Keep the receipt outside FoldScript.');
  const now=snapshot(root);
  if(action==='start'){
    const db=audit(path.join(root,'mechanisms'));
    fs.writeFileSync(out,JSON.stringify({repo,branch,head,files:now,count:db.count,chain:db.head}),{flag:'wx',mode:0o600});
    return {head,count:db.count,status:'ready to design'};
  }
  check(fs.lstatSync(out).isFile(),'Use the original receipt.');
  const before=JSON.parse(fs.readFileSync(out,'utf8'));
  check(before.repo===repo&&before.branch===branch&&before.head===head,'Branch changed. Start again from a fresh checkout.');
  for(const [key,hash] of Object.entries(before.files))check(now[key]===hash,'Unexpected edit to '+key);
  const added=Object.keys(now).filter(key=>!Object.hasOwn(before.files,key));
  check(added.length===1&&/^mechanisms\/proposals\/\d{4}-[a-z0-9-]+-[0-9a-f]{16}\.fold$/.test(added[0]),'Expected exactly one new numbered proposal.');
  const db=audit(path.join(root,'mechanisms')),entry=db.entries.at(-1);
  check(db.count===before.count+1&&entry.key===path.basename(added[0]),'Proposal order changed.');
  check(entry.evidence?.status==='motion candidate'&&entry.evidence.witnesses.length,'A v3 motion candidate is required.');
  const bytes=Buffer.from(entry.src);
  const sha=createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
  const pathname=out+'.review.json',binding=form(entry,sha,head);
  if(action==='review'){
    fs.writeFileSync(pathname,JSON.stringify(binding,null,2)+'\n',{flag:'wx',mode:0o600});
    return {pathname,pair:binding.pair,nearest:binding.nearest,status:'Inspect 13 angles in seven views, reverse the sequence and review both paper sizes. Complete the external review using only public design observations. The review will be in the commit message.'};
  }
  check(fs.existsSync(pathname),'Missing review. Run the review step before ready.');
  const review=inspectReview(pathname,entry,binding);
  return {repo,branch,review,expected_sha:head,path:'paper-popups/foldscript/'+added[0],
    gitBlob:sha,mode:'100644',...receipt(entry),status:'checked locally, awaiting GitHub write and readback'};
}
if(require.main===module){
  try{console.log(JSON.stringify(handoff(process.argv.slice(2)),null,2));}
  catch(e){console.error('STOP · '+e.message);process.exitCode=1;}
}
module.exports={handoff,form,validateReview};
