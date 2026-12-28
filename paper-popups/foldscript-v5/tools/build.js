'use strict';
const fs=require('node:fs'),path=require('node:path'),root=path.join(__dirname,'..');
function html(){
 const read=f=>fs.readFileSync(path.join(root,f),'utf8');
 const r=require('../results/replay.json'),s=require('../orchard.json');
 const moduleFor=(key,dep)=>'const '+key+'=((module,require)=>{\n'+read('src/'+key+'.js')+'\nreturn module.exports;})({},()=>'+dep+');';
 const js=[moduleFor('model','null'),moduleFor('render','model'),
 'const design='+JSON.stringify(s)+',atlas='+read('site/atlas.json')+';',read('src/ui.js')].join('\n');
 const old=r.legacy.map(b=>'<tr><td>'+b.title+'</td><td>'+b.coverCutPercent.toFixed(1)+'%</td><td>'+b.movingPinAboveExteriorMm.toFixed(2)+' mm</td><td>'+b.solidCoverOnlyOverlapSamples+' / '+b.sampleCount+'</td></tr>').join('');
 const n=r.nominal;
 return read('src/page.html').replace('@@ARCHIVE@@',()=>old).replace('@@SCRIPT@@',()=>js)
 .replace('@@MARGIN@@',n.closure.minEdgeMargin.toFixed(2)).replace('@@TILT@@',n.closure.maxTilt.toFixed(2)).replace('@@HEIGHT@@',n.peakRidgeHeight.toFixed(1));
}
if(require.main===module)fs.writeFileSync(path.join(root,'site/index.html'),html());
module.exports={html};
