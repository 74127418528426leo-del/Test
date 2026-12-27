'use strict';
// Silent, two-times supersampled orbit. A pause at full aperture is used
// for inspection of the backs. Both moving sections use motion() from the UI.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {execFileSync}=require('node:child_process');
const {Worker,isMainThread,workerData}=require('node:worker_threads');
const {compile}=require('../src/compiler');
const {image,load}=require('./node-render');
const {motion}=require('../src/render');
const fps=24,width=1280,height=720;
const input=process.argv[2]||'examples/harbor.fold',output=process.argv[3]||'site/Harbor.mp4';
function shot(i,n,sec){
  const x=i/(n-1),a=sec*.39/(sec+6),t=x<a?x/a*.39:x>1-a?1-(1-x)/a*.39:.5;
  const r=Math.min(1,Math.max(0,(x-a)/(1-2*a)));
  return {angle:motion(t),yaw:-17+360*(r*r*(3-2*r)),pitch:29+10*Math.sin(r*Math.PI)**2,zoom:.98};
}
async function main(){
  if(!isMainThread){
    const {dir,n,j,jobs,src}=workerData,m=compile(src),tex=await load(m);
    for(let i=j;i<n;i+=jobs){
      await image(m,tex,width,height,shot(i,n,m.seconds)).png({compressionLevel:1}).toFile(path.join(dir,String(i).padStart(4,'0')+'.png'));
    }
    return;
  }
  const src=fs.readFileSync(input,'utf8'),m=compile(src);
  const n=Math.round((m.seconds+6)*fps),jobs=Math.min(5,os.availableParallelism());
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'foldscript-'));
  try{
    console.log('Rendering',n,'frames from',m.title);
    await Promise.all(Array.from({length:jobs},(_,j)=>new Promise((ok,fail)=>{
      const worker=new Worker(__filename,{workerData:{dir,n,j,jobs,src}});
      worker.on('error',fail);
      worker.on('exit',code=>code?fail(Error('Worker '+code)):ok());
    })));
    execFileSync('ffmpeg',['-loglevel','error','-y','-framerate',String(fps),'-i',dir+'/%04d.png','-an','-codec:v','libx264','-preset','medium','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',output]);
    execFileSync('ffmpeg',['-loglevel','error','-xerror','-i',output,'-f','null','-']);
    console.log(output,fs.statSync(output).size,'bytes');
  }finally{fs.rmSync(dir,{recursive:true,force:true});}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
