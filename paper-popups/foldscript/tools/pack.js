'use strict';
// Tiny deterministic bundler for an offline, dependency-free HTML studio.
const fs=require('node:fs');
const {compile}=require('../src/compiler'),{image,load}=require('./node-render');
const fonts='../fonts/dm-sans/';
const file=p=>fs.readFileSync(p,'utf8');
function embed(name){return fs.readFileSync(fonts+name).toString('base64');}
async function pack(){
  const examples={},thumbs={};
  for(const key of ['harbor','alpine','city','chapel','pilot']){
    examples[key]=file('examples/'+key+'.fold');
    const m=compile(examples[key]);
    if(key!=='pilot'){
      const t=await load(m);
      const pic=await image(m,t,290,230,{pitch:25,yaw:-12,zoom:1.46});
      thumbs[key]='data:image/webp;base64,'+(await pic.webp({quality:91}).toBuffer()).toString('base64');
    }
  }
  const db=require('../mechanisms/luna').audit(),motions={},pending=[];
  if(db.count>require('../mechanisms/luna').baseline.count){
    // Never publish a candidate that exists only on disk, or whose Git
    // review does not reproduce from the trusted validator and exact blobs.
    require('../mechanisms/verify-commit').verifyRelease(db);
  }
  for(const {model:m,key,src} of db.entries){
    if(key.endsWith('.fold')){pending.push(src);continue;}
    const t=await load(m),side=['iris','chime'].includes(key);
    const pic=await image(m,t,394,220,{pitch:side?19:24,yaw:side?36:-14,zoom:1.14});
    motions[key]={title:m.title,src,thumb:'data:image/webp;base64,'+(await pic.webp({quality:90}).toBuffer()).toString('base64')};
  }
  let js='(function(){\n"use strict";\nconst lib=Object.create(null), require=name=>lib[name];\n';
  for(const name of ['geometry','coupled','compiler','art','designer','print','kinematics','visibility','editorial','originality','motions','invent','render']){
    js+='lib["./'+name+'"]=(module=>{\n'+file('src/'+name+'.js')+'\nreturn module.exports;})({});\n';
  }
  const retrospective=JSON.parse(file('mechanisms/OriginalityAudit.json'));
  if(retrospective.through.head!==require('../mechanisms/luna').baseline.head)throw Error('Wrong historical snapshot.');
  js+='const stats='+JSON.stringify(retrospective.totals)+',legacyCount='+retrospective.through.count+';\n';
  js+='const motions='+JSON.stringify(motions)+',pending='+JSON.stringify(pending)+',examples='+JSON.stringify(examples)+',thumbs='+JSON.stringify(thumbs)+';\n'+file('src/app.js')+'\n})();';
  const css='/*'+file(fonts+'OFL.txt')+'*/\n'+[400,700].map((weight,i)=>'@font-face{font-family:DM;font-weight:'+weight+';font-display:swap;src:url(data:font/ttf;base64,'+embed('DMSans_'+(i?'700Bold':'400Regular')+'.ttf')+') format("truetype")}').join('\n')+file('src/style.css');
  fs.writeFileSync('site/index.html',file('src/index.html').replace('/* STYLE */',()=>css).replace('/* APP */',()=>js.replace(/<\/script/gi,'<\\/script')));
}
pack().catch(e=>{console.error(e);process.exitCode=1;});
