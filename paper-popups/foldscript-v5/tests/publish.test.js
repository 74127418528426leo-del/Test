'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {execFileSync}=require('node:child_process'),{verify}=require('../tools/verify');
test('trusted git verifier rejects edits, alternate launchers, oversize input, symlinks, duplicates and a multi-commit tip',()=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'foldscript-'));
  const git=(...args)=>execFileSync('git',args,{cwd:dir,encoding:'utf8'}).trim();
  const save=(relative,data,link=false)=>{
    const p=path.join(dir,relative);fs.mkdirSync(path.dirname(p),{recursive:true});
    if(link)fs.symlinkSync(data,p);else fs.writeFileSync(p,data);
    git('add','--',relative);git('commit','-qm','test only');return git('rev-parse','HEAD');
  };
  const prefix='paper-popups/foldscript-v5/';
  try{
    git('init','-q');git('config','user.name','Test');git('config','user.email','test@example.invalid');git('config','commit.gpgsign','false');
    const anchor=save(prefix+'lab.js','frozen'),wf='.github/workflows/foldscript-v5.yml',base=save(wf,'bootstrap');
    assert.equal(verify(dir,anchor,anchor,base).certified,false);
    for(const [f,data,link] of [[prefix+'lab.js','altered'],[wf,'altered'],[prefix+'studies/hack.js','throw Error()'],[prefix+'studies/bad.json','*'.repeat(100001)],[prefix+'studies/twin.json','../lab.js',true],['paper-popups/foldscript-v4/experiments/example.json','{}'],[prefix+'studies/orchard-of-light.json',JSON.stringify(require('../orchard.json'),null,1)+'\n'],[prefix+'studies/bad.json','{"id":"bad","id":"bad"}']]){
      const tip=save(f,data,link);assert.throws(()=>verify(dir,anchor,base,tip));
      git('reset','--hard','-q',base);
    }
    save(prefix+'studies/n1.json','{}');const tip=save(prefix+'studies/n2.json','{}');
    assert.throws(()=>verify(dir,anchor,base,tip),/single commit/);
  }finally{fs.rmSync(dir,{recursive:true,force:true})}
});
