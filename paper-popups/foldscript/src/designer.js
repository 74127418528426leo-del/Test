'use strict';
const {compile,parse,constraints}=require('./compiler');
const {rad}=require('./geometry');
// Local multinomial Naive Bayes. These authored training phrases are kept in
// the source so makers can teach a new vocabulary without a service account.
const phrases={
  harbor:['harbor port sea boat shore lighthouse home sailor beach coast ocean lights',
    'sailboat ship bay sailing waves water moonlit harbor ships boats seaside lighthouse',
    'mar faro puerto playa barco marino velas veleros costa oceano olas'],
  alpine:['mountain cabin alpine country peaks tree valley pines wood mountains forest hill',
    'summit winter mountain peaks lake trail snow pine alps trees alpine wilderness',
    'montana bosque nieve montanas pinos arboles lago valle nieve cumbres'],
  city:['skyline city urban towers architecture bridge town clock metropolis house',
    'city buildings sky towers downtown village tower homes old town arch stone',
    'ciudad edificios pueblo torre torres puente casas nocturna'],
  chapel:['cross chapel church peace hope bible scripture gospel jesus faith blessings',
    'church sunrise cathedral cross holy god christian easter prayer psalm blessed',
    'capilla iglesia cruz biblia dios esperanza jesus salmo oracion fe']
};
const titles={harbor:['Moonlit Harbor','A light to guide you home'],alpine:['Alpine Echoes','Where the mountains meet the sky'],city:['The Golden City','Every window holds a story'],chapel:['Morning Light','The LORD is my light and my salvation  ·  Psalm 27:1']};
const surfaces={harbor:['sky','coast','fleet'],alpine:['sky','ridge','grove'],city:['sky','town','arch'],chapel:['sky','chapel','grove']};
const words=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').match(/[a-z]+/g)||[];
function learn(samples){
  const classes=Object.entries(samples).map(([label,lines])=>{
    const tokens=words(lines.join(' ')),counts=new Map();
    for(const t of tokens)counts.set(t,(counts.get(t)||0)+1);
    return {label,counts,n:tokens.length};
  });
  const vocab=new Set(classes.flatMap(c=>[...c.counts.keys()]));
  return (prompt,fallback)=>{
    const evidence=words(prompt).filter(t=>vocab.has(t));
    if(!evidence.length)return fallback;
    return classes.map(c=>[c.label,evidence.reduce((s,t)=>s+Math.log(((c.counts.get(t)||0)+1)/(c.n+vocab.size)),0)])
      .sort((a,b)=>b[1]-a[1])[0][0];
  };
}
const classify=learn(phrases);
function plan(theme,color,count,wings,h,gap,drive,seconds=10,title=titles[theme][0],caption=titles[theme][1]){
  const steps=['foldscript 1','card "'+title+'" 248 89','ink '+theme+' '+color,'caption "'+caption+'"'];
  const row=(i,d,a)=>steps.push('wall '+'ABC'[i]+' '+(wings?'34 180':'10 228')+' '+d+' '+a+' '+surfaces[theme][i]);
  row(0,9,h);
  const mid=Math.min(85-9-gap,Math.max(40,Math.round(h*.74)));
  if(count>1)row(1,9+gap,mid);
  if(count>2)row(2,9+2*gap-1,Math.min(86-8-2*gap,Math.max(32,Math.round(h*.46))));
  for(const [id,x] of [['K',78],['J',154]])steps.push('drive '+id+' A '+drive+' 6 '+x+' 16');
  if(count>1)for(const [id,x] of [['L',54],['M',180]])steps.push('link '+id+' A B '+(mid<51?14:17)+' '+gap+' 5 '+x+' 14');
  if(count>2)for(const [id,x] of [['N',76],['P',158]])steps.push('link '+id+' B C 11 '+(gap-1)+' 4 '+x+' 14');
  if(wings)steps.push('vfold V 4 right 30 44 23 62 5','vfold W 244 left 30 44 23 62 5');
  steps.push('motion '+seconds);
  return steps.join('\n')+'\n';
}
// Inverse design in millimetres. Score the actual heights on the chosen
// fold branch, then sweep the best constrained candidate before returning it.
function design(prompt,base={}){
  const brief=prompt.replace(/"[^"\n]*"/g,' ');
  const q=words(brief).join(' '),theme=classify(q,base.theme||'harbor');
  const color=/violet|purple|morado|violeta|lavender/.test(q)?'violet':
    /sunset|dawn|sunrise|gold|warm|red|orange|pink|amanecer|atardecer/.test(q)?'dawn':
    /green|jade|emerald|teal|verde/.test(q)?'jade':
    /night|blue|moon|noche|azul|midnight/.test(q)?'midnight':base.color||'midnight';
  const requested=brief.toLowerCase().match(/\b(1|2|3|one|two|three|una|uno|dos|tres)\s*[- ]?\s*(?:row|layer|capa|fila)s?\b/);
  const count=requested?({one:1,una:1,uno:1,two:2,dos:2,three:3,tres:3}[requested[1]]||Number(requested[1])):
    /\b(one|single|simple|easy|facil)\b/.test(q)?1:/\b(two|double|dos)\b/.test(q)?2:3;
  const wings=!/no v|without v|sin v|no wings|sin alas|without wings|simple|easy|facil/.test(q);
  const lift=+(brief.match(/(\d+(?:\.\d+)?)\s*mm/i)?.[1]||(/tall|high|alto|grande/.test(q)?75:/low|small|bajo|pequeno/.test(q)?51:71));
  const target=/deep|wide|profundo/.test(q)?22:/compact|shallow|estrecho/.test(q)?14:20;
  const title=prompt.match(/"([^"\n]{1,32})"/)?.[1]||titles[theme][0];
  const options=[];
  for(let h=52;h<=78;h++)for(const gap of [14,16,18,20,22])for(const rise of [24,28,32,36,40]){
    const peak=h*Math.sqrt(1-(9/rise)**2);
    const score=Math.abs(peak-lift)+Math.abs(gap-target)*.65+Math.abs(rise-32)*.025;
    options.push({h,gap,rise,score});
  }
  options.sort((a,b)=>a.score-b.score);
  for(const [i,{h,gap,rise}] of options.entries()){
    const src=plan(theme,color,count,wings,h,gap,rise,10,title);
    try{constraints(parse(src));}catch{continue;}
    const model=compile(src);
    return {model,lift,rank:i+1,candidates:options.length};
  }
  throw Error('No layout fits. Shorten the title or change the scene.');
}
module.exports={plan,design,learn,phrases,classify,surfaces,titles};
