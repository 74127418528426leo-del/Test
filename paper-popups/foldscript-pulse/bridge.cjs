'use strict';
// Pin the Batch API before loading it. Batch in turn checks the V5 and Fast files.
const path=require('node:path'),fs=require('node:fs'),crypto=require('node:crypto');
const pins={
  'sources.cjs':'5090ca890ca92b18dd362ebbbc6fd9f9cc3d5088519723ac4023868d5fa6f01c',
  'materials.cjs':'33b3432dd99d0223e3d7fa6ec205d79bc96d6ebc0efe6cc362f55f281f900d99',
  'index.cjs':'a5f046cc4102dbea77603e5d589234994264efcccf4a1a4f5a576483d1a0d8b6',
  'bearing.cjs':'407af8b32fe0cdc0075c95bbdc40603de1d8abccd9080f33208b769c18f55491',
  'orchard-map.cjs':'8b29beba1b63a7176dd01e5ef30cb0739138bd84d0a9e1997be2843b958d93cb',
  'probe.cjs':'9c9438b9a22c6db2c7965db777010d9f4e4a88ab87decb90294a244b0ca42d80',
  'plan.json':'376b14f8b26efc53069b58c7def1526d54dfb26175d176eaea9acde67df116ce'
};
const base=path.join(__dirname,'../foldscript-batch');
for(const [name,digest] of Object.entries(pins)){
  const file=path.join(base,name);
  if(!fs.lstatSync(file).isFile()||crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')!==digest)
    throw Error('Unrecognized Batch source '+name);
}
const src=require('../foldscript-batch/sources.cjs');
const legacy=require('../foldscript-batch/index.cjs');
const plan=require('../foldscript-batch/plan.json');
const defaults={angles:plan.angles,controls:plan.controls};
const bearing=require('../foldscript-batch/bearing.cjs');
const probe=require('../foldscript-batch/probe.cjs').probe;
const digest=x=>src.hash(JSON.stringify(x));
function problem(e){
  if(!(e instanceof Error)||e.constructor!==Error||e.code) throw e;
  return e.message;
}
module.exports={...src,batchPins:pins,legacy,plan,defaults,bearing,probe,digest,problem};
