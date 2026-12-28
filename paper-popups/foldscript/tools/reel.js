'use strict';
// One opening and closing cycle per program with the same angle law as the editor.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {Worker,isMainThread,workerData}=require('node:worker_threads');
const {execFileSync}=require('node:child_process');
const {compile}=require('../src/compiler'),{motion}=require('../src/render');
const {image,load}=require('./node-render'),{esc}=require('../src/art');
const list=[['bloom','Two rows of petals',-18],['tide','Four-stage cascade',-55],
  ['firebird','Reversing wing carriers',26],['chime','Suspended ridges',-48],
  ['iris','Inverted petals',47],['waltz','Alternating hinge train',-58],['seed','One travelling wing',27]];
async function scene(j,dir){
  const [key,label,yaw]=list[j];
  const m=compile(fs.readFileSync('mechanisms/library/'+key+'.fold','utf8'),720),tex=await load(m);
  const n=m.seconds*24;
  for(let k=0;k<n;k++){
    const x=k/(n-1),angle=motion(x);
    const arc=Math.sin(Math.PI*(x-.5)),pitch=21+9*Math.cos(x*Math.PI*2)**2;
    const opts={angle,yaw:yaw+arc*18,pitch,zoom:.92};
    const overlay=Buffer.from('<svg width="1280" height="720" xmlns="http://www.w3.org/2000/svg"><g font-family="DejaVu Sans" fill="#273155"><text x="42" y="48" font-size="25" font-weight="bold">'+esc(m.title)+'</text><text x="42" y="78" font-size="18">'+label+'</text><text x="1238" y="50" text-anchor="end" font-size="19">FOLDSCRIPT   /   0'+(j+1)+'</text><text x="1238" y="678" text-anchor="end" font-size="23">'+Math.round(angle)+'°</text><rect x="42" y="668" width="1050" height="5" rx="2" fill="#d4d5e3"/><rect x="42" y="668" width="'+1050*angle/180+'" height="5" rx="2" fill="#6047d8"/></g></svg>');
    await image(m,tex,1280,720,opts).composite([{input:overlay}]).png({compressionLevel:1}).toFile(path.join(dir,j+'-'+String(k).padStart(4,'0')+'.png'));
  }
  console.log(key,n);
}
async function main(){
  if(!isMainThread)return scene(workerData.j,workerData.dir);
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'motions-')),output=process.argv[2]||'site/Motions.mp4';
  try{
    const queue=list.map((v,i)=>i);
    await Promise.all(Array.from({length:Math.min(5,os.availableParallelism())},async()=>{
      while(queue.length)await new Promise((ok,fail)=>{
        const w=new Worker(__filename,{workerData:{j:queue.shift(),dir}});
        w.on('error',fail);w.on('exit',c=>c?fail(Error('Frame worker '+c)):ok());
      });
    }));
    execFileSync('ffmpeg',['-v','error','-y','-framerate','24','-pattern_type','glob','-i',dir+'/*.png','-an','-c:v','libx264','-preset','slow','-crf','29','-pix_fmt','yuv420p','-movflags','+faststart',output]);
    execFileSync('ffmpeg',['-loglevel','error','-xerror','-i',output,'-f','null','-']);
    console.log(output,fs.statSync(output).size);
  }finally{fs.rmSync(dir,{recursive:true,force:true});}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
