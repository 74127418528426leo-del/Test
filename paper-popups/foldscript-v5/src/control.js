'use strict';
// Synthetic adversarial control. Treat it as prior work in every real comparison.
// It exercises the research path. It has no certificate, print kit or physical claim.
function control(){
 const q=structuredClone(require('../orchard.json'));q.id='synthetic-control';q.title='Synthetic control';
 q.parts=q.parts.slice(0,5);q.parts[4].parent='AL3';
 for(let j=0;j<5;j++){
   const p=q.parts[j];p.x=10;p.foot=p.w=16;p.L=[42,51,51,51,64][j];p.q=[39,21,16,13,9][j];
   p.out=[[0,0],[0,p.L],[16,p.L],[16,0]];
 }
 return q;
}
module.exports={control};
