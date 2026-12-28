'use strict';
const fs=require('node:fs'),path=require('node:path');
const s=require('../orchard.json'),{render}=require('../src/render');
const ease=t=>t<=0?0:t>=1?180:90*(1-Math.cos(Math.PI*t));
function track(t){
  const angle=t<10?ease((t-1)/6):180-ease((t-18)/6);
  const yaw=-13+ease((t-7)/11)*2;
  const pitch=27+8*Math.sin(t*.65)+24*(1-angle/180);
  return {angle,yaw,pitch};
}
async function film(){
  const sharp=require('sharp');
  const tmp=path.resolve(process.argv[2]||'tmp'),site=path.resolve(__dirname,'../site');
  const a=JSON.parse(fs.readFileSync(tmp+'/atlas.json'));
  for(const key of ['pages','walls'])a[key]=fs.readFileSync(tmp+'/'+key+'.raw');
  
  const w=1440,h=900;
  if(process.argv[3]==='motion'){
    for(let i=0;i<25*24;i++){
      const f=render(s,a,{w,h,...track(i/24)});
      if(!process.stdout.write(f))await new Promise(r=>process.stdout.once('drain',r));
    }
  }else{
    for(const [name,angle,yaw,pitch] of [['orchard',180,-13,23],['closed',0,8,45],['half',90,37,25],['under',180,215,-45],['profile',0,90,1],['fold',2,47,16]]){
      const data=render(s,a,{w:2160,h:1350,angle,yaw,pitch});
      await sharp(data,{raw:{width:2160,height:1350,channels:4}}).resize(1440).jpeg({quality:94}).toFile((name==='orchard'?site:tmp)+'/'+name+'.jpg');
    }
  }
}
if(require.main===module)film().catch(e=>{console.error(e);process.exitCode=1});
module.exports={track};
