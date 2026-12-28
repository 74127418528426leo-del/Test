#!/usr/bin/env node
'use strict';
const fs=require('node:fs'),path=require('node:path'),{audit,read,record,describe,fmt}=require('./src/ledger');
const {analyze,csv}=require('./src/analysis'),{pattern}=require('./src/kit'),{check}=require('./src/engine');
function run(args){
  const [op,file,output]=args,root=__dirname;
  if(op==='audit'&&args.length===1){
    const db=audit(root);
    return {head:db.head,independentCertification:'none',records:db.entries.map(({data:c,receipt:r})=>({
      id:c.id,sourceSHA256:r.sourceSHA256,status:r.result.status,related:r.result.sameGraph,stockWarnings:r.result.nominal?.flaggedSamples}))};
  }
  check(['record','check','run','sheet'].includes(op)&&args.length===(op==='run'?3:2),'Use audit, check <file>, sheet <file>, run <file> <new external directory>, or record <file>.');
  const c=JSON.parse(read(file));
  if(op==='record')return record(root,c);
  const db=audit(root),entry=db.entries.find(e=>e.data.id===c.id&&JSON.stringify(e.data)===JSON.stringify(c));
  const verdict=entry?entry.receipt.result:describe(c,db.entries);
  if(op==='check')return verdict;
  if(op==='sheet'){
    check(entry&&c.format==='foldlab/1','Select an experiment in the audited ledger.');
    return require('./src/trial').worksheet(c,entry.receipt.sourceSHA256);
  }
  check(c.format==='foldlab/1','Only implemented experiments can run.');
  const a=analyze(c),out=path.resolve(output);
  const dest=path.join(fs.realpathSync(path.dirname(out)),path.basename(out));
  check(!dest.startsWith(root+'/')&&dest!==root,'Use an output directory outside the lab.');
  fs.mkdirSync(dest);
  const write=(name,data)=>fs.writeFileSync(path.join(dest,name),data,{flag:'wx'});
  write('report.json',fmt(verdict));write('trajectory.csv',csv(a));
  for(const size of ['Letter','A4'])pattern(c,size).forEach((svg,i)=>write(size+'-'+(i+1)+'.svg',svg));
  return {directory:dest,status:verdict.status,flags:a.report.flags,prediction:a.report.nominal.event};
}
if(require.main===module){
  try{console.log(fmt(run(process.argv.slice(2))));}catch(e){console.error('STOP · '+e.message);process.exitCode=1;}
}
module.exports={run};
