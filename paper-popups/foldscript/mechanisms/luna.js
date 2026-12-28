#!/usr/bin/env node
'use strict';
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const {admit,qualify}=require('../src/motions'),{invent}=require('../src/invent');
const catalogue=['bloom','firebird','tide','iris','chime','waltz','seed'];
const digest=(a,b)=>createHash('sha256').update(a+'\n'+b).digest('hex');
const slugOK=s=>/^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/.test(s||'')&&s.length<=32;
const ensure=(v,s)=>{if(!v)throw Error(s);};
function folder(root,dir){
  const name=path.join(root,dir);
  ensure(fs.lstatSync(name).isDirectory()&&fs.realpathSync(name)===name,'Use the original '+dir+' directory, without symlinks.');
  return name;
}
function source(file){
  const info=fs.lstatSync(file);
  ensure(info.isFile()&&info.size<=8192,'Expected a small regular .fold file.');
  const s=fs.readFileSync(file,'utf8');
  ensure(!s.includes('\ufffd')&&!s.includes('\r'),'Use UTF-8 text with LF line endings.');
  return s;
}
function receipt(entry){
  const {model:m,sheets,best}=entry;
  return {title:m.title,poses:m.report.poses,parts:m.report.parts,peakMm:+m.report.peak.toFixed(2),
    marginMm:+m.report.margin.toFixed(2),worstJointMm:m.report.residual,sheets,
    driver:best.part,nearest:best.match,distance:+best.distance.toFixed(5),travelMm:+best.swing.toFixed(1),physicalTrial:'pending'};
}
// The verified first record also pins all seven issued designs. Later
// records include the entire previous chain in their file-name receipts.
function audit(root=__dirname){
  const lib=folder(root,'library'),drafts=folder(root,'proposals'),archive=[],entries=[],used=new Set(catalogue);
  let head='FoldScript 1 / Motion Lab',count=0;
  ensure(fs.readdirSync(lib).sort().join()===catalogue.map(k=>k+'.fold').sort().join(),'Restore the seven reference motions.');
  for(const key of catalogue){
    const src=source(path.join(lib,key+'.fold')),entry=admit(src);
    entries.push({...entry,key,src});archive.push(entry.signature);
    head=digest(head,key+'\n'+src);
  }
  for(const entry of entries)entry.best=qualify(entry.model,archive.filter(t=>t!==entry.signature)).best;
  for(const name of fs.readdirSync(drafts).sort()){
    if(name==='README.md')continue;
    const match=/^(\d{4})-([a-z0-9-]+)-([a-f0-9]{16})\.fold$/.exec(name);
    ensure(match&&+match[1]===++count&&slugOK(match[2])&&!used.has(match[2]),'Unexpected file or gap in proposal sequence at '+name);
    const src=source(path.join(drafts,name)),entry=admit(src,archive);
    head=digest(head,match[2]+'\n'+src);
    ensure(head.startsWith(match[3]),'Receipt mismatch for '+name+'. Restore the original source.');
    if(count===1)ensure(head==='f4b1b7950cb9a11edc705ac55931dc45530e89f1286d5d6ebc4ff058cb5436bf','Original archive changed.');
    entries.push({...entry,key:name,src});archive.push(entry.signature);used.add(match[2]);
  }
  ensure(count>=1,'Restore the initial proposal.');
  return {head,count,archive,entries,drafts,used};
}
function deposit(db,slug,entry){
  ensure(slugOK(slug)&&!db.used.has(slug)&&db.count<9999,'Choose a new lowercase slug of up to 32 letters, digits and hyphens.');
  const src=entry.model.src,suffix=digest(db.head,slug+'\n'+src).slice(0,16);
  const name=String(db.count+1).padStart(4,'0')+'-'+slug+'-'+suffix+'.fold';
  fs.writeFileSync(path.join(db.drafts,name),src,{flag:'wx',mode:0o644});
  return name;
}
function run(args,root=__dirname){
  const [op,slug,arg]=args;
  ensure(['verify','list','create','check','save'].includes(op),'Use verify, list, create <slug> [family], check <file> or save <slug> <file>.');
  const write=op==='save'||op==='create',lock=path.join(root,'.writer-lock');
  if(write)fs.mkdirSync(lock);
  try{
    const db=audit(root);
    if(['list','verify'].includes(op)){
      ensure(args.length===1,'No other options allowed.');
      return {referenceCount:catalogue.length,proposals:db.count,head:db.head,
        records:db.entries.map(e=>({key:e.key,...(op==='list'?{title:e.model.title}:receipt(e))}))};
    }
    ensure(write?slugOK(slug)&&!db.used.has(slug)&&args.length<=3:args.length===2,'Check the command or choose a new project name.');
    let entry;
    if(op==='create'){
      const title=slug.replace(/-/g,' ').replace(/\b[a-z]/g,c=>c.toUpperCase());
      entry=invent(arg||'any',title,db.archive,db.head);
    }else{
      const file=write?arg:slug;
      ensure(file&&file.endsWith('.fold'),'Supply a .fold source file.');
      entry=admit(source(file),db.archive);
    }
    const name=write?deposit(db,slug,entry):null;
    return {...receipt(entry),style:entry.style,searchAttempts:entry.tested,
      ...(name?{saved:'mechanisms/proposals/'+name,status:'proposal only'}:{status:'checked without writing'})};
  }finally{if(write)fs.rmdirSync(lock);}
}
if(require.main===module){
  try{console.log(JSON.stringify(run(process.argv.slice(2)),null,2));}
  catch(e){console.error('STOP · '+e.message);process.exitCode=1;}
}
module.exports={audit,catalogue,receipt,run};
