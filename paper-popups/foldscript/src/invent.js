'use strict';
const {compile}=require('./compiler');
const {admit,qualify}=require('./motions');
const families=['fan','cascade','lantern','weave','duet'];
function random(seed){
  let s=2166136261;
  for(const c of seed)s=Math.imul(s^c.charCodeAt(0),16777619)>>>0;
  return n=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return Math.floor(s/4294967296*n);};
}
const pick=(a,r)=>a[r(a.length)];
function candidate(family,title,r){
  const ink=pick(['midnight','violet','jade','dawn'],r);
  const themes={fan:'harbor',lantern:'harbor',weave:'city',cascade:'alpine',duet:'chapel'};
  const captions={fan:'A flight of light on moving wings',lantern:'A hidden garden turns inside the lanterns',
    weave:'A ribbon turns and finds its way home',cascade:'One wave carries the next',duet:'Two wings turn in opposite directions'};
  const lines=['foldscript 1','card "'+title+'" 248 89','ink '+themes[family]+' '+ink,'caption "'+captions[family]+'"','motion 8'];
  let j=0;
  const place=(type,port,x,...args)=>{
    const id='ABCDEFGHIJKL'[j++];lines.push([type,id,port,x,...args].join(' '));return id;
  };
  const reach=pick([59,64,69,74,78,82],r),a=9+r(20),b=9+r(20);
  if(family==='duet'){
    // Opposed two-stage arms. Change the offsets independently so they
    // can move through different angles at the same book opening.
    const h=35+r(14),al=23+r(11),be=17+r(14),la=Math.max(al+be+8,62+r(27));
    for(const i of [0,1]){
      const x=9+i*120;
      const root=place('ridge','book',x,110,i?b:a,i?a:b,reach);
      const arm=place('ridge',root+(i?'.aft':'.fore'),x+6,98,10+r(10),10+r(10),h);
      for(const d of [-1,1])place('plume',arm+(i?'.fore':'.aft'),x+55+d*2,d>0?'right':'left',i?be:al,i?al:be,la,34,37+r(6));
    }
  }else if(family==='lantern'){
    const wing=r(2),alpha=15+r(19),beta=alpha+pick([0,3,-3,6],r);
    const u=7+r(8),v=7+r(8),h=Math.min(reach-Math.max(a,b)-3,28+r(25));
    const lambda=Math.max(alpha+beta+7,55+r(34));
    for(let k=0;k<4;k++){
      const x=9+59*k,root=place('ridge','book',x,53,a,b,reach);
      if(wing)place('plume',root+'.inside',x+(k<2?48:5),k<2?'left':'right',alpha,beta,lambda,32,h);
      else place('ridge',root+'.inside',x+6,41,u,v,h);
    }
  }else{
    let root=place('ridge','book',10,228,a,b,reach);
    const depth=family==='fan'?r(3):family==='weave'?2+r(2):2;
    let port=pick(['fore','aft'],r),remaining=reach;
    for(let i=0;i<depth;i++){
      const u=7+r(10),v=7+r(10),x=20+i*11;
      remaining=Math.min(remaining-(port==='fore'?u:v),63-13*i)-r(4);
      root=place('ridge',root+'.'+port,x,248-2*x,u,v,remaining);
      if(family==='weave'||family==='fan'&&r(2))port=port==='fore'?'aft':'fore';
    }
    if(family==='fan'){
      const alpha=20+r(17),beta=alpha+pick([-6,0,4],r),lambda=Math.max(alpha+beta+7,61+r(28));
      const ray=30+r(9),tip=Math.min(63,remaining-1+r(9));
      for(const [x,sign,adj] of [[77,'left',-6],[121,'left',0],[127,'right',0],[171,'right',-6]])
        place('plume',root+'.'+port,x,sign,alpha,beta,lambda,ray,tip+adj);
    }else if(family==='cascade')place('ridge',root+'.'+port,51,146,8+r(6),8+r(6),Math.min(remaining-8,34));
    else if(depth===2){
      place('plume',root+'.'+port,120,'left',28,21,72,33,35);
      place('plume',root+'.'+port,128,'right',28,21,72,33,35);
    }
  }
  return lines.join('\n')+'\n';
}
// Coarse search only ranks alternatives. No file can be saved at this stage.
function invent(family,title,archive,seed='0'){
  if(family!=='any'&&!families.includes(family))throw Error('Choose any or '+families.join(', ')+'.');
  if(!/^[A-Za-z0-9][A-Za-z0-9 &'.-]{0,31}$/.test(title)||archive.some(t=>t.title.toLowerCase()===title.toLowerCase()))throw Error('Use an unused title of 1–32 letters, numbers or simple punctuation.');
  const r=random(family+'|'+title+'|'+seed),choices=[];
  let tested=0;
  for(;tested<96&&choices.length<7;tested++){
    const style=family==='any'?pick(families,r):family,src=candidate(style,title,r);
    try{
      const model=compile(src,12),{best}=qualify(model,archive);
      choices.push({src,style,rank:best.distance+Math.min(60,best.swing)/420+model.report.peak/1200});
    }catch{/* Ignore infeasible candidates. */}
  }
  for(const c of choices.sort((a,b)=>b.rank-a.rank)){
    try{return {...admit(c.src,archive),tested,style:c.style};}catch{/* A finer sweep can expose a collision. */}
  }
  throw Error('No distinct solution in this search. Change family or seed. Nothing was saved.');
}
module.exports={invent,families};
