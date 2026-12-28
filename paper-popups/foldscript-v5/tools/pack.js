'use strict';
const fs=require('node:fs'),sharp=require('sharp'),path=require('node:path');
const tmp=path.resolve(process.argv[2]||'tmp'),site=path.resolve(__dirname,'../site');
const atlas=JSON.parse(fs.readFileSync(tmp+'/atlas.json'));
(async()=>{
 for(const [file,height] of [['walls',atlas.second],['pages',atlas.height]]){
   const data=fs.readFileSync(tmp+'/'+file+'.raw');
   await sharp(data,{raw:{width:atlas.width,height,channels:4}}).webp({lossless:true,effort:5}).toFile(site+'/'+file+'.webp');
 }
 fs.writeFileSync(site+'/atlas.json',JSON.stringify(atlas));
})().catch(e=>{console.error(e);process.exitCode=1});
