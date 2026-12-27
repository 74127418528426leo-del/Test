'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {execFileSync}=require('node:child_process');
const {compile}=require('../src/compiler');
const {pages,paths}=require('../src/print');
const {layout}=require('../src/print');
const {image,load}=require('./node-render');
function writePDF(m,destination,format){
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'fold-pdf-'));
  try{
    const files=pages(m,format).map((p,i)=>{
      const f=path.join(dir,'page'+i);
      fs.writeFileSync(f+'.svg',p.svg);
      execFileSync('inkscape',[f+'.svg','--export-type=pdf','--export-filename='+f+'.pdf'],{stdio:'pipe'});
      return f+'.pdf';
    });
    execFileSync('python3',['-c',`
import sys,fitz
out=fitz.open()
for f in sys.argv[3:]:
    with fitz.open(f) as page:out.insert_pdf(page)
out.set_metadata(dict(title=sys.argv[2],author='FoldScript Studio',subject='Actual-size patterns and assembly guide'))
out.save(sys.argv[1],garbage=4,deflate=True)
    `,destination,m.title,...files]);
  }finally{fs.rmSync(dir,{recursive:true,force:true});}
}
async function release(){
  if(process.argv[2]){
    const m=compile(fs.readFileSync(process.argv[2],'utf8'),720);
    if(!process.argv[3])throw Error('Specify a new output directory.');
    fs.mkdirSync(process.argv[3],{recursive:false});
    const dest=process.argv[3]+'/';
    writePDF(m,dest+'Kit.pdf',process.argv[4]||'Letter');
    fs.writeFileSync(dest+'Checks.json',JSON.stringify(m.report,null,2));
    fs.writeFileSync(dest+'Source.fold',m.src);
    pages(m,process.argv[4]||'Letter').forEach((p,i)=>fs.writeFileSync(dest+'Page-'+(i+1)+'.svg',p.svg));
    layout(m).forEach((_,i)=>fs.writeFileSync(dest+'Paths-'+(i+1)+'.svg',paths(m,i,process.argv[4]||'Letter')));
    const tex=await load(m);
    await image(m,tex,1440,900,{pitch:29,yaw:-17}).jpeg({quality:94}).toFile(dest+'Preview.jpg');
    return;
  }
  const reports={};
  for(const key of ['harbor','pilot','city','alpine','chapel']){
    const src=fs.readFileSync('examples/'+key+'.fold','utf8'),m=compile(src,720);
    reports[key]={...m.report,patternSheets:layout(m).length};
    if(key==='harbor'||key==='pilot'){
      const tex=await load(m);
      if(key==='harbor')await image(m,tex,1560,920,{pitch:29,yaw:-17}).jpeg({quality:95}).toFile('site/Preview.jpg');
      const stem=key==='harbor'?'Harbor':'Pilot';
      for(const format of ['Letter','A4'])writePDF(m,'site/'+stem+(format==='A4'?'-A4':'')+'.pdf',format);
    }
  }
  fs.writeFileSync('Checks.json',JSON.stringify(reports,null,2)+'\n');
  console.log(reports);
  if(fs.existsSync('tools/pack.js'))require('./pack');
}
release().catch(e=>{console.error(e);process.exitCode=1;});
