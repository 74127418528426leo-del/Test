'use strict';
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {execFileSync}=require('node:child_process');
const scratch=fs.mkdtempSync(path.join(os.tmpdir(),'motion-kits-'));
try{
  for(const source of fs.readdirSync('mechanisms/library'))for(const format of ['A4','Letter']){
    if(!/^[a-z]+\.fold$/.test(source))throw Error('Unknown source');
    const name=source.slice(0,-5),dest=path.join(scratch,name+format);
    execFileSync(process.execPath,['tools/release.js','mechanisms/library/'+source,dest,format],{stdio:'inherit'});
    fs.copyFileSync(path.join(dest,'Kit.pdf'),'site/'+name+(format==='Letter'?'':'-A4')+'.pdf');
  }
}finally{fs.rmSync(scratch,{recursive:true,force:true});}
