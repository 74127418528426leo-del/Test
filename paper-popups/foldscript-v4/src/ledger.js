'use strict';
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const {validate,fields,line,idOK,check,range,solve}=require('./engine');
const {analyze,topology,motionKey}=require('./analysis');
const {compare,signature}=require('./comparison');
const hash=x=>createHash('sha256').update(x).digest('hex');
const fmt=x=>JSON.stringify(x,(k,v)=>typeof v==='number'?+v.toFixed(k==='angle'?4:7):v,2)+'\n';
const json=x=>JSON.stringify(x,null,2)+'\n';
const names={'foldlab/1':'experiments','hypothesis/1':'hypotheses','trial/1':'trials'};
const folders=Object.values(names);
function read(file){
  const info=fs.lstatSync(file);check(info.isFile()&&info.size<=100000,'Use a regular file under 100 KB.');
  const s=fs.readFileSync(file,'utf8');
  check(!s.includes('\ufffd')&&!s.includes('\r'),'Use UTF-8 with LF endings.');return s;
}
function hypothesis(c){
  const keys='question missingConstraint nearest prediction control disproof risks priorArt';
  fields(c,'format id title '+keys);line(c.title,4,70);
  const set=new Set();
  for(const k of keys.split(' ')){
    line(c[k],30,650);set.add(clean(c[k]));
  }
  check(set.size===8,'Use separate observations for each question.');
  return {status:'hypothesis only',supported:false,simulations:0};
}
const clean=s=>s.toLowerCase().normalize('NFKD').replace(/[^\p{L}]/gu,'');
function trial(c,history){
  fields(c,'format id title sourceSHA256 builder date stock thickness scaleBar adhesive pin guide evidence notes outcome rows');
  const original=history.find(x=>x.receipt.sourceSHA256===c.sourceSHA256&&x.data.format==='foldlab/1');
  check(original,'Identify the exact recorded experiment by sourceSHA256.');
  for(const k of ['builder','stock','adhesive','pin','guide'])line(c[k],2,120);
  line(c.notes,30,800);line(c.title,4,70);range(c.thickness,.01,6);range(c.scaleBar,20,30);
  check(typeof c.date==='string'&&/^\d{4}-\d\d-\d\d$/.test(c.date)&&new Date(c.date).toISOString().slice(0,10)===c.date,'Use a real build date.');
  check(Array.isArray(c.evidence)&&c.evidence.length>=2&&c.evidence.length<=8&&
    c.evidence.every(e=>typeof e==='string'&&/^https:\/\/[^\s<>]{5,400}$/.test(e)&&new URL(e).hostname.includes('.')&&!new URL(e).username&&!new URL(e).password)&&new Set(c.evidence).size===c.evidence.length,'Supply distinct public photo and video references. No reference will be opened automatically.');
  check(['stopped','completed'].includes(c.outcome),'Record a completed or stopped trial.');
  const model=original.data;
  check(Array.isArray(c.rows)&&c.rows.length>=1&&c.rows.length<=156,'Supply one or more measured samples.');
  const seen=new Set(),errors=model.outputs.map(()=>[]),cycles=new Map();
  for(const r of c.rows){
    fields(r,'cycle direction angle observed');range(r.cycle,1,6);
    check(Number.isInteger(r.cycle)&&['opening','closing'].includes(r.direction),'Invalid cycle.');
    range(r.angle,0,180);check(r.angle%15===0,'Measure every 15 degrees.');
    const key=[r.cycle,r.direction,r.angle].join('-');check(!seen.has(key),'Repeated sample.');seen.add(key);
    check(Array.isArray(r.observed)&&r.observed.length===errors.length,'Use output order from the experiment.');
    const values=solve(model,r.angle).values;
    r.observed.forEach((v,i)=>{if(v!==null){range(v,-500,500);errors[i].push(Math.abs(values[i]-v));}});
    const q=cycles.get(r.cycle)||[];q.push([r.direction,r.angle,...r.observed]);cycles.set(r.cycle,q);
  }
  check(errors.every(e=>e.length),'Missing all measurements for an output.');
  check(errors.some(e=>e.some(d=>d>1e-5)),'Exact copies of model output are not observations.');
  if(c.outcome==='completed'){
    check(errors.every(e=>e.length===c.rows.length),'Incomplete measurements must be recorded as stopped.');
    check(cycles.size>=3&&c.rows.length===26*cycles.size&&[...cycles.values()].every(x=>x.length===26),'A completed study needs three or more full bidirectional cycles.');
    check(new Set([...cycles.values()].map(x=>JSON.stringify(x.sort()))).size===cycles.size,'Identical cycle records need independent review.');
  }
  return {status:'submitted measurements, provenance unverified',experiment:original.data.id,outcome:c.outcome,
    scaleErrorMm:c.scaleBar-25.4,channels:errors.map((e,i)=>({label:model.outputs[i].label,samples:e.length,meanAbsoluteError:e.reduce((s,v)=>s+v,0)/e.length,maxAbsoluteError:Math.max(...e)}))};
}
function describe(c,prior){
  check(c&&Object.hasOwn(names,c.format),'Unknown document format.');idOK(c.id);
  check(!prior.some(e=>e.data.id===c.id||clean(e.data.title)===clean(c.title)),'Use a new id and title.');
  if(c.format==='hypothesis/1'){
    const result=hypothesis(c);
    check(!prior.some(e=>e.data.format===c.format&&clean(c.missingConstraint)===clean(e.data.missingConstraint)),'A hypothesis already covers that constraint.');
    return result;
  }
  if(c.format==='trial/1'){
    check(Array.isArray(c.evidence),'Evidence is required.');
    check(!prior.some(e=>e.data.format===c.format&&e.data.evidence.some(v=>c.evidence.includes(v))),'Do not count the same build twice.');
    return trial(c,prior);
  }
  validate(c);const a=analyze(c);
  const graph=hash(topology(c)),trace=hash(motionKey(a));
  const replay=hash(signature(c));
  const history=prior.filter(e=>e.data.format===c.format);
  check(!history.some(e=>e.receipt.result.replay===replay),'Identical motion, stock and geometry. Rewording does not create a new study.');
  check(!history.some(e=>clean(c.hypothesis)===clean(e.data.hypothesis)),'Do not reuse a hypothesis. Explain the independent question.');
  const nearest=compare(c,history.map(e=>e.data));
  const related=(k,v)=>history.filter(e=>e.receipt.result[k]===v).map(e=>e.data.id);
  const sameGraph=related('graph',graph),sameMotion=related('trace',trace);
  return {status:sameGraph.length||sameMotion.length?'related experiment':'experimental model',graph,trace,replay,sameGraph,sameMotion,nearest,...a.report};
}
function receipt(c,prior){
  const result=describe(c,prior);
  return {version:1,index:prior.length+1,id:c.id,source:names[c.format]+'/'+c.id+'.json',sourceSHA256:hash(json(c)),
    parent:prior.length?hash(fmt(prior.at(-1).receipt)):'FoldScript V4 research',result};
}
function audit(root,tip){
  const entries=[],files=new Set(),receipts=[];
  for(const folder of [...folders,'evidence']){
    const p=path.join(root,folder);
    if(!fs.existsSync(p))continue;
    check(fs.lstatSync(p).isDirectory(),'Use a regular folder.');
    for(const f of fs.readdirSync(p).sort()){
      if(folder==='evidence')receipts.push(f);
      else files.add(folder+'/'+f);
    }
  }
  for(const [i,k] of receipts.entries()){
    const prefix=String(i+1).padStart(4,'0')+'-';
    check(k.startsWith(prefix)&&/^\d{4}-[a-z0-9-]+\.json$/.test(k),'Receipt order or filename is invalid.');
    const bytes=read(path.join(root,'evidence',k)),r=JSON.parse(bytes);
    check(files.delete(r.source),'Missing source or duplicate receipt.');
    const raw=read(path.join(root,r.source)),c=JSON.parse(raw);
    check(json(c)===raw&&k===prefix+c.id+'.json','Use the writer for canonical data.');
    const item=receipt(c,entries);
    check(bytes===fmt(r),'Use canonical receipts.');
    check(item.source===r.source&&fmt(item)===bytes,'Recomputed evidence differs for '+c.id);
    entries.push({data:c,receipt:item,key:'evidence/'+k});
  }
  check(!files.size,'Source lacks an independent receipt.');
  const head=entries.length?hash(fmt(entries.at(-1).receipt)):'empty';
  if(tip)check(tip===head,'Unexpected ledger head.');
  return {entries,head};
}
function record(root,c){
  const lock=path.join(root,'.recording');fs.mkdirSync(lock);
  const made=[];
  try{
    const before=audit(root),item=receipt(c,before.entries);
    check(item.index<=9999,'Ledger full.');
    const key='evidence/'+String(item.index).padStart(4,'0')+'-'+item.id+'.json';
    for(const [file,content] of [[item.source,json(c)],[key,fmt(item)]]){
      const dst=path.join(root,file);fs.mkdirSync(path.dirname(dst),{recursive:true});
      check(fs.lstatSync(path.dirname(dst)).isDirectory(),'Use a regular directory.');
      check(Buffer.byteLength(content)<=100000,'Record too large to audit.');
      fs.writeFileSync(dst,content,{flag:'wx'});made.push(dst);
    }
    const after=audit(root);
    return {files:[item.source,key],head:after.head,classification:item.result.status,breakthroughCertification:false};
  }catch(e){for(const p of made)fs.unlinkSync(p);throw e;}
  finally{fs.rmdirSync(lock);}
}
module.exports={read,fmt,json,hash,record,describe,audit,folders};
