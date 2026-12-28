'use strict';
// Ship one self-contained file. This bundle contains no Git credentials,
// network calls, write API, package manager or dynamic code evaluation.
const fs=require('node:fs'),path=require('node:path'),{audit}=require('../src/ledger');
const root=path.join(__dirname,'..'),read=f=>fs.readFileSync(path.join(root,f),'utf8');
const base='https://github.com/74127418528426leo-del/Test/',tail='/pop-up-cards/paper-popups/foldscript-v4';
function build(){
  const {entries,head}=audit(root);
  const font='../fonts/dm-sans/';
  let css='/* '+read(font+'OFL.txt').replaceAll('*/','')+' */\n';
  for(const [weight,file] of [[400,'400Regular'],[700,'700Bold']]){
    const b=fs.readFileSync(path.join(root,font+'DMSans_'+file+'.ttf'));
    css+='@font-face{font-family:DM;font-weight:'+weight+';font-display:swap;src:url(data:font/ttf;base64,'+b.toString('base64')+') format("truetype")}\n';
  }
  css+=read('src/style.css');
  const publicRecords=entries.filter(e=>e.data.format!=='trial/1').map(({data,receipt})=>({data,index:receipt.index,sha:receipt.sourceSHA256,kind:receipt.result.status}));
  let js="(()=>{'use strict';const lib=Object.create(null),require=k=>lib[k];\n";
  for(const key of ['engine','analysis','kit','comparison','trial','view']){
    js+='lib["./'+key+'"]=(module=>{\n'+read('src/'+key+'.js')+'\nreturn module.exports;})({});\n';
  }
  js+='const archive='+JSON.stringify({head,records:publicRecords}).replaceAll('<','\\u003c')+';\n'+read('src/app.js')+'\n})();';
  if(/<\/script/i.test(js))throw Error('Inline script terminated prematurely.');
  return read('src/index.html').replaceAll('__REPO__',base+'tree'+tail).replaceAll('__BLOB__',base+'blob'+tail)
    .replace('/*STYLE*/',()=>css).replace('/*LAB*/',()=>js);
}
if(require.main===module){
  fs.mkdirSync(path.join(root,'site'),{recursive:true});
  fs.writeFileSync(path.join(root,'site/index.html'),build());
  console.log('Generated site/index.html');
}
module.exports={build};
