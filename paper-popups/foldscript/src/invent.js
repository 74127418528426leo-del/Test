'use strict';
const {compile}=require('./compiler');
const {admit,trace}=require('./motions');
const {normalize,report}=require('./originality');
const families=['fan','cascade','lantern','weave','duet'];
function random(seed){
  let s=2166136261;
  for(const c of seed)s=Math.imul(s^c.charCodeAt(0),16777619)>>>0;
  return n=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return Math.floor(s/4294967296*n);};
}
const pick=(a,r)=>a[r(a.length)];
// Search ranges for folded clearance and offsets, never receipts or scores.
// These are composition preferences. Several can use the same hinge tree,
// so saving one can legitimately exhaust another.
function candidate(family,title,r,round){
  const ink=pick(['midnight','violet','jade','dawn'],r);
  const themes={fan:'harbor',lantern:'harbor',weave:'city',cascade:'alpine',duet:'chapel'};
  const words={fan:['A pair of sails','Two wings','Twin petals'],lantern:['A light beneath the roof','A suspended bell','An inner arch'],
    weave:['A returning wave','A silver current','A winding stair'],cascade:['A crest','The falling tide','A flight of steps'],
    duet:['Two distant shores','The outer banks','Two rising voices']};
  const end={fan:['open above the last turn','follow a folded current'],lantern:['swings below the crossing','waits inside the fold'],
    weave:['climbs a second ridge','turns back on itself'],cascade:['turns at the summit','returns toward the spine'],
    duet:['rise on opposite sides','meet at the turning point']};
  const caption=pick(words[family],r)+' '+pick(end[family],r);
  const lines=['foldscript 1','card "'+title+'" 248 89','ink '+themes[family]+' '+ink,'caption "'+caption+'"','motion '+(7+r(4))];
  let inset=(family==='fan'?68:8)+r(7);
  function ridge(id,mount,a,b,h){
    lines.push(['ridge',id,mount,inset,248-2*inset,a,b,h].join(' '));
    inset+=family==='cascade'?8+r(8):3+r(5);
  }
  const wide=round%5===4;
  if(family==='cascade'&&round%4===0){
    const b=wide?35+r(13):42+r(3),a=wide?28+r(10):33+r(3);
    ridge('A','book',a,b,a+b+3+r(2));
    const u=wide?18+r(11):26+r(3);
    ridge('B','A.aft',u,7,u+10+r(2));
    ridge('C','B.aft',7+r(2),10+r(4),23+r(3));
    ridge('D','C.fore',10+r(4),7+r(3),23+r(3));
  }else{
    // Narrow intervening folds reverse the tip trajectory. A long third
    // fold or a second reversal makes the end motion observable.
    const high=round%7===6;
    const inner=family==='lantern'&&!wide&&!high;
    const a=inner?35+r(2):wide?32+r(18):high?41+r(3):33+r(4),b=inner?45:wide?23+r(20):high?38+r(3):44+r(3);
    ridge('A','book',a,b,a+b+3+(high&&!wide?1:0));
    ridge('B','A.aft',wide?7+r(5):8,wide?7+r(4):7,inner?25:(high?27:26)+r(2)-1);
    if(high)ridge('C','B.fore',14+r(3),11+r(3),32+r(3));
    else ridge('C','B.fore',7+r(3),7+r(2),30+r(4));
    if(family==='fan'){
      const a=25+r(16),b=12+r(12),g=Math.max(a+b+6,62+r(28)),d=24+r(7),h=high?21+r(4):24+r(6);
      const k=3+r(10);
      for(const [id,x,side] of [['D',124-k,'left'],['E',124+k,'right']])
        lines.push(['plume',id,'C.fore',x,side,a,b,g,d,h].join(' '));
    }else{
      const u=high?11+r(4):7+r(4),v=high?7+r(3):9+r(5);
      ridge('D','C.fore',u,v,Math.max(23,u+v+3)+r(2));
      if(family==='duet')ridge('E','A.fore',8+r(7),8+r(7),30+r(7));
      if(family==='lantern'){
        const x=7+r(8),y=7+r(5);
        ridge('E','A.inside',x,y,Math.max(x+y+3,23+r(3)));
      }
    }
  }
  return lines.join('\n')+'\n';
}
function invent(family,title,archive,seed='0'){
  if(family!=='any'&&!families.includes(family))throw Error('Choose any or '+families.join(', ')+'.');
  if(!/^[A-Za-z0-9][A-Za-z0-9 &'.-]{0,31}$/.test(title)||archive.some(t=>normalize(t.title)===normalize(title)))throw Error('Use an unused title of 1–32 letters, numbers or simple punctuation.');
  const r=random(family+'|'+title+'|'+seed),choices=[];
  let tested=0;
  for(;tested<360&&choices.length<4;tested++){
    const style=family==='any'?pick(families,r):family,src=candidate(style,title,r,tested);
    try{
      const model=compile(src,2),sig=trace(model);
      if(archive.some(t=>t.shape===sig.shape)||model.report.margin<2.9999999||model.report.peak<17)continue;
      // This pass cannot admit a source. Screen the most promising survivors
      // at full resolution, including material visibility and both print nets.
      const q=report(model,sig,archive,{screen:false});
      if(q.editorial.length||q.failures.some(k=>k!=='visibilityChecked'))continue;
      const weakest=Math.max(...q.witnesses.map(w=>Math.min(...w.pair.map(id=>q.parts.find(p=>p.part===id).distance))));
      choices.push({src,style,rank:q.mean+q.carriedShare*.06+q.movingShare*.1+weakest});
    }catch{/* Impossible folded geometry. */}
  }
  for(const c of choices.sort((a,b)=>b.rank-a.rank)){
    try{
      const entry=admit(c.src,archive);
      if(c.style==='lantern'&&entry.evidence.parts.at(-1).visible.angles<2)continue;
      return {...entry,tested,style:c.style};
    }catch{/* Leave the archive untouched on a failed fine sweep. */}
  }
  throw Error('No qualifying motion in '+tested+' trials. Try a different hinge arrangement or design in Source. Nothing saved.');
}
module.exports={invent,families};
