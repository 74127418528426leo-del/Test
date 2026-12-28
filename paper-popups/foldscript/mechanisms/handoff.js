#!/usr/bin/env node
'use strict';
// Reads two branch observations from a GitHub client. Require a conditional
// ref update as well to guard the interval between review and publication.
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const {audit,receipt}=require('./luna');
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
function handoff(args,root=path.resolve(__dirname,'..')){
  const [action,head,out]=args;
  check(args.length===3&&['start','ready'].includes(action)&&/^[0-9a-f]{40}$/.test(head),'Use start or ready, a freshly read 40-character GitHub branch SHA and the same external scratch file.');
  const dir=fs.realpathSync(path.dirname(path.resolve(out)));
  check(dir!==root&&!dir.startsWith(root+path.sep),'Keep the receipt outside FoldScript.');
  const now=snapshot(root);
  if(action==='start'){
    const db=audit(path.join(root,'mechanisms'));
    fs.writeFileSync(out,JSON.stringify({repo,branch,head,files:now,count:db.count,chain:db.head}),{flag:'wx',mode:0o600});
    return {head,count:db.count,status:'ready to design'};
  }
  const before=JSON.parse(fs.readFileSync(out,'utf8'));
  check(before.repo===repo&&before.branch===branch&&before.head===head,'Branch changed. Start again from a fresh checkout.');
  for(const [key,hash] of Object.entries(before.files))check(now[key]===hash,'Unexpected edit to '+key);
  const added=Object.keys(now).filter(key=>!Object.hasOwn(before.files,key));
  check(added.length===1&&/^mechanisms\/proposals\/\d{4}-[a-z0-9-]+-[0-9a-f]{16}\.fold$/.test(added[0]),'Expected exactly one new numbered proposal.');
  const db=audit(path.join(root,'mechanisms')),entry=db.entries.at(-1);
  check(db.count===before.count+1&&entry.key===path.basename(added[0]),'Proposal order changed.');
  const bytes=Buffer.from(entry.src);
  const sha=createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
  return {repo,branch,expected_sha:head,path:'paper-popups/foldscript/'+added[0],
    gitBlob:sha,mode:'100644',...receipt(entry),status:'checked locally, awaiting GitHub write and readback'};
}
if(require.main===module){
  try{console.log(JSON.stringify(handoff(process.argv.slice(2)),null,2));}
  catch(e){console.error('STOP · '+e.message);process.exitCode=1;}
}
module.exports={handoff};
