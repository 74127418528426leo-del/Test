'use strict';
// Papercut contours. The horizontal coordinate is measured from each strip's
// left hand edge. The vertical coordinate is distance from a moving foot.
const fs=require('node:fs'),path=require('node:path');
function city(){
  const s={format:'foldscript/5',id:'orchard-of-light',title:'The Orchard of Light',
    width:480,depth:166,start:2.5,gap:4,cover:.45,paper:.20,mount:.45,pad:4,parts:[]};
  function make(id,parent,x,w,L,q,kind,palette,foot=w){
    const p={id,parent,x,w,L,q,kind,palette,foot};
    const c=w/2;
    let side=[[0,0],[0,L-8],[2,L-8],[2,L-4],[4,L-4],[4,L]];
    if(kind==='tower')side=[[0,0],[0,L-9],[2,L-9],[2,L-5],[3.5,L-5],[4,L]];
    if(kind==='spire')side=[[0,0],[0,L-13],[1,L-10],[1,L-7],[w*.31,L]];
    if(kind==='gate')side=[[0,0],[0,L-7],[2,L-7],[2,L-4],[w*.19,L]];
    if(kind==='grove')side=[[c-10,0],[c-10,12],[c-18,16],[c-29,17],[c-38,23],[c-44,23],[0,34],[3,44],[0,50],[6,60],[13,62],[17,71],[29,73],[c-10,L]];
    if(kind==='crown')side=[[c-33,0],[c-33,10],[c-42,14],[0,25],[0,42],[5,52],[4,60],[14,71],[26,73],[c-9,L]];
    if(kind==='bloom')side=[[c-5,0],[c-5,10],[2,17],[0,31],[2,L-18],[0,L-13],[3,L-5],[c-3,L]];
    if(kind==='fruit')side=[[c-5,0],[c-5,8],[1,17],[0,28],[2,L-10],[c-3,L]];
    p.out=side.concat(side.slice().reverse().map(([a,b])=>[w-a,b]));
    s.parts.push(p);return p;
  }
  // Two city banks. Each district splits into towers on its own moving gate.
  for(let j=0;j<10;j++){
    const i=j<5?j:9-j,x=j<5?9+35*i:480-9-35*i-32;
    const g='ABCDEFGHIJ'[j],L=[46,61,41,68,53][i],a=[27,36,18,42,24][i];
    make(g,null,x,32,L,a,'gate',j);
    for(let k=0;k<2;k++){
      let p=g,depth=L;
      for(let r=0;r<3;r++){
        const q=Math.round(depth*[.43,.46,.41][r]),inc=(k===(j%2)?[18,15,17]:[11,14,12])[r];
        const name=g+(k?'R':'L')+(r+1);
        depth=depth-q+inc;
        make(name,p,x+1+16*k+r*.5,14-r,depth,q,['wall','tower','spire'][r],j);
        p=name;
      }
    }
  }
  make('T',null,188,104,80,20,'grove',10,20);
  make('U','T',191,98,78,26,'crown',11,66);
  make('V','U',199,24,62,33,'bloom',12,10);
  make('W','U',226,28,63,33,'bloom',13,10);
  make('X','U',257,24,62,33,'bloom',12,10);
  make('Y','W',229,22,60,20,'fruit',14,10);
  return s;
}
if(require.main===module)fs.writeFileSync(path.resolve(__dirname,'../orchard.json'),JSON.stringify(city(),null,1)+'\n');
module.exports={city};
