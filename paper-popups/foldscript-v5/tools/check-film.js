'use strict';
// Compare decoded pixels with an independent, low-resolution render of each
// corresponding book pose. Detect wrong endpoints, stale media and jump cuts.
const fs=require('node:fs'),path=require('node:path'),{execFileSync}=require('node:child_process');
const {track}=require('./film'),{render}=require('../src/render'),s=require('../orchard.json');
const site=path.join(__dirname,'../site'),a=require('../site/atlas.json');
const decode=(file,pixelFormat,options=[])=>execFileSync('ffmpeg',['-v','error','-i',file,...options,'-f','rawvideo','-pix_fmt',pixelFormat,'-'],{maxBuffer:65000000});
for(const key of ['pages','walls'])a[key]=decode(site+'/'+key+'.webp','rgba');
const w=160,h=100,frames=decode(process.argv[2]||site+'/Orchard.mp4','rgb24',['-vf','scale=160:100:flags=area']);
if(frames.length!==w*h*3*600)throw Error('Frame count');
let worst=0,at=-1;
for(let i=0;i<600;i++){
  const ref=render(s,a,{w,h,...track(i/24)});
  let err=0;
  for(let j=0;j<w*h;j++)for(let c=0;c<3;c++)err+=Math.abs(frames[3*(j+i*w*h)+c]-ref[4*j+c]);
  const mean=err/(3*w*h);
  if(mean>worst){worst=mean;at=i}
}
console.log('600 frames checked. Worst mean absolute channel error at 160 × 100:',worst.toFixed(3),'out of 255, frame',at);
if(worst>18)throw Error('Film exceeds pose image tolerance');
