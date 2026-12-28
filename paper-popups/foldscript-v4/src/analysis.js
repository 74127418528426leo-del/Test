'use strict';
const {solve,validate,check,dot,plus,minus,scale,turn,distance,norm,unit}=require('./engine');
// An extruded rectangular link has constant axial extent. For overlapping
// bands the 3D separating axis test reduces exactly to a 2D box test.
function box(id,p,q,x,w,t,trim=0,offset=0){
  const v=minus(q,p),len=norm(v),e=scale(v,1/len),n=turn(e);
  return {id,x,w,center:plus(scale(plus(p,q),.5),scale(n,offset)),axes:[e,n],h:[len/2-Math.min(trim,len*.2),t/2]};
}
function overlaps(a,b){
  if(Math.abs(a.x-b.x)>=(a.w+b.w)/2-1e-8)return false;
  const v=minus(a.center,b.center),extent=(r,d)=>r.h[0]*Math.abs(dot(d,r.axes[0]))+r.h[1]*Math.abs(dot(d,r.axes[1]));
  return a.axes.concat(b.axes).every(d=>Math.abs(dot(v,d))<extent(a,d)+extent(b,d)-1e-8);
}
function shafts(c,p){
  const result=[];
  for(const {id,op} of c.nodes){
    const bars=p.bars.filter(b=>b.a===id||b.b===id);if(!bars.length)continue;
    const bounds=bars.flatMap(b=>[b.lane-b.width/2,b.lane+b.width/2]);
    const [x,w,d]=c.book.window;
    if(op==='page'&&w&&norm(minus(p.points[id],[0,c.book.spine]))<=d&&bounds.some(y=>Math.abs(y-x)<w/2))bounds.push(x-w/2-2,x+w/2+2);
    result.push({id,op,x1:Math.min(...bounds)-.5,x2:Math.max(...bounds)+.5,point:p.points[id]});
  }
  return result;
}
function screen(c,p){
  const {paper:t,jointRelief:relief}=c.stock,{width:w,depth:d}=c.book;
  const bars=p.bars.map(b=>box(b.id,b.p,b.q,b.lane,b.width,t,relief));
  const pages=[box('base',[0,0],[d,0],w/2,w,t,0,-t/2)];
  const [cx,gap,reach]=c.book.window;
  for(const [x1,x2,start] of gap?[[0,cx-gap/2,0],[cx-gap/2,cx+gap/2,reach],[cx+gap/2,w,0]]:[[0,w,0]]){
    pages.push(box('cover',plus([0,c.book.spine],scale(p.u,start)),plus([0,c.book.spine],scale(p.u,d)),(x1+x2)/2,x2-x1,t,0,t/2));
  }
  const conflicts=[];
  for(const [i,b] of bars.entries())for(const other of [...bars.slice(0,i),...pages])
    if(overlaps(b,other))conflicts.push(b.id+' / '+other.id);
  // A conservative square section encloses each 1 mm pivot shaft.
  // Ignore its own incident links and the page to which a foot is fixed.
  const pins=[];
  for(const axle of shafts(c,p)){
    const {id,x1,x2,point:[y,z],op}=axle;
    const pin=box('pin '+id,[y-.5,z],[y+.5,z],(x1+x2)/2,x2-x1,1);
    for(const [i,b] of bars.entries())if(![p.bars[i].a,p.bars[i].b].includes(id)&&overlaps(pin,b))conflicts.push(pin.id+' / '+b.id);
    for(const leaf of pages){
      if((op==='anchor'&&leaf.id==='base')||(op==='page'&&leaf.id==='cover'))continue;
      if(overlaps(pin,leaf))conflicts.push(pin.id+' / '+leaf.id);
    }
    for(const q of pins)if(overlaps(pin,q))conflicts.push(pin.id+' / '+q.id);
    pins.push(pin);
  }
  return [...new Set(conflicts)];
}
const dense=Array.from({length:721},(_,i)=>i/4);
const extra=Array.from({length:36},(_,i)=>2.625+5*i);
const maxError=(p,q)=>Math.max(...Object.keys(p.points).map(id=>distance(p.points[id],q.points[id])));
function extreme(c,params,rows){
  const {channel:k,event,window,returnMin}=c.prediction,sign=event==='peak'?1:-1;
  const best=rows.reduce((a,b)=>sign*b.values[k]>sign*a.values[k]?b:a);
  let left=Math.max(0,best.angle-.25),right=Math.min(180,best.angle+.25);
  const f=a=>solve(c,a,params).values[k];
  for(let i=0;i<42;i++){
    const l=(left*2+right)/3,r=(right*2+left)/3;
    if(sign*f(l)<sign*f(r))left=l;else right=r;
  }
  const angle=[0,180].includes(best.angle)?best.angle:(left+right)/2,value=f(angle),end=rows.at(-1).values[k];
  const amount=sign*(value-end),lead=sign*(value-rows[0].values[k]);
  return {angle,value,end,amount,lead,matched:angle>=window[0]&&angle<=window[1]&&amount>=returnMin&&lead>=1};
}
function sweep(c,params){
  const rows=[],conflicts=new Map(),dead=[],ranges={};let residual=0,reverseError=0,reserve=null,margin=null,bad=0;
  let prior=null;
  for(const a of [...dense,...extra]){
    const p=solve(c,a,params);
    residual=Math.max(residual,p.residual);
    if(p.dead.length)dead.push({angle:a,points:p.dead});
    const hits=screen(c,p);
    if(hits.length)bad++;
    for(const pair of hits){
      if(!conflicts.has(pair))conflicts.set(pair,{pair,min:a,max:a,samples:0});
      const h=conflicts.get(pair);h.min=Math.min(a,h.min);h.max=Math.max(a,h.max);h.samples++;
    }
    for(const [id,s] of Object.entries(p.slides)){
      const r=ranges[id]??={min:s.s,max:s.s};
      r.min=Math.min(r.min,s.s);r.max=Math.max(r.max,s.s);
      if(!reserve||s.reserve<reserve.value)reserve={id,value:s.reserve,angle:a};
      if(!margin||s.margin<margin.value)margin={id,value:s.margin,angle:a};
    }
    if(rows.length<721){
      if(prior){
        check(maxError(prior,p)<c.book.depth/4,'Large unsolved jump near '+a+'°');
        check(p.values.every((v,i)=>c.outputs[i].mode!=='angle'||Math.abs(v-prior.values[i])<90),'Unresolved angle jump near '+a+'°');
      }
      rows.push(p);prior=p;
    }
  }
  for(let i=720;i>=0;i--)reverseError=Math.max(reverseError,maxError(solve(c,i/4,params),rows[i]));
  check(reverseError<1e-7,'Forward and reverse geometry disagree.');
  const event=extreme(c,params,rows);
  return {rows:rows.map(p=>[p.angle,...p.values]),measure:{event,residual,reverseError,dead,conflicts:[...conflicts.values()],
    flaggedSamples:bad,clearance:c.stock.guide-c.stock.paper,margin,reserve,ranges}};
}
function perturb(c){
  const cases=[];
  for(const [key,v] of Object.entries(c.parameters))for(const delta of [-.1,.1]){
    const p={...c.parameters,[key]:v+delta},row={key,delta};
    try{
      check(p[key]>0,'Nonpositive length');
      const series=Array.from({length:91},(_,i)=>solve(c,2*i,p));
      const k=c.prediction.channel;
      const maxDeviation=Math.max(...series.map((e,i)=>Math.abs(e.values[k]-solve(c,i*2).values[k])));
      Object.assign(row,{reachable:true,maxDeviation});
    }catch(err){Object.assign(row,{reachable:false,reason:err.message});}
    cases.push(row);
  }
  return cases;
}
function analyze(c,{sensitivity=true}={}){
  validate(c);
  const p={...c.parameters,...c.control},a=sweep(c,c.parameters),b=sweep(c,p);
  const k=c.prediction.channel;
  const delta=Math.max(...a.rows.map((v,i)=>Math.abs(v[k+1]-b.rows[i][k+1])));
  const effect=a.measure.event.matched&&!b.measure.event.matched&&delta>=1;
  const variations=sensitivity?perturb(c):[],broken=variations.filter(s=>!s.reachable);
  const m=a.measure,flags=[];
  if(m.dead.length)flags.push('Dead centre at '+m.dead[0].angle+'°. The opening branch is mechanically ambiguous.');
  if(m.flaggedSamples)flags.push('Stock overlap at '+m.flaggedSamples+' of 757 sampled positions.');
  if(m.margin&&m.clearance<=0)flags.push('The guide gap is no larger than a single paper layer.');
  if(m.reserve&&m.reserve.value<=0)flags.push('The guide friction estimate flags possible binding.');
  if(m.margin&&m.margin.value<.5)flags.push('A carriage is within 0.5 mm of an end stop.');
  if(broken.length)flags.push(broken.length+' of '+variations.length+' dimension changes make a pose unreachable.');
  if(c.book.spine>0)flags.push('A raised spine requires an open centre for the driver. Supports and pin clearances need a bench trial.');
  if(c.nodes.some(n=>n.op==='point'))flags.push('Coupler offset brackets have no modeled material.');
  if(!effect)flags.push('The prediction is not distinguished from the control.');
  return {input:c,rows:a.rows,control:b.rows,report:{
    solver:'FoldScript Research 4.0',experiment:c.id,grade:'experimental only',physicalTrial:'unverified',
    countsPerModel:{opening:721,closing:721,offGrid:36},unit:unit(c.outputs[k]),nominal:m,control:b.measure,
    maxControlDifference:delta,predictionSupportedInModel:effect,variations,flags,
    limits:['Prescribed assembly branch. No guarantee of passive motion or reverse travel.',
      'Contact screen covers finite rectangular strips, leaves and 1 mm shaft envelopes. Bearings, carriage, guides, adhesives, flex and relief regions remain unresolved.',
      'No physical or originality certification. No V3 publication.']}};
}
function csv(a){
  const labels=a.input.outputs.map(o=>o.label.replace(/[^a-zA-Z0-9]+/g,'_')+'_'+(unit(o)==='°'?'deg':'mm'));
  return [['book_deg',...labels.map((s,i)=>'out'+(i+1)+'_'+s),...labels.map((s,i)=>'control'+(i+1)+'_'+s)].join(','),
    ...a.rows.map((r,i)=>[...r,...a.control[i].slice(1)].map(x=>+x.toFixed(8)).join(','))].join('\n')+'\n';
}
// Retain directed relationships, rigid frame offsets and all terminal
// paths. Ignore names, dimensions, lane position and order of siblings.
function topology(c){
  const ids={},all=[];
  for(const n of c.nodes){
    const parents=n.op==='slide'?[ids[n.from]]:n.a?[ids[n.a],ids[n.b]]:[];
    if(n.op==='pin')parents.sort();
    const token=n.op+'('+parents.join(',')+')';
    check(token.length<8192,'Graph exceeds comparison limit.');ids[n.id]=token;all.push(token);
  }
  return [...new Set(all)].sort().join('|');
}
function motionKey(a){
  const channels=a.input.outputs.map((o,i)=>{
    const seq=a.rows.filter((_,j)=>j%20===0).map(r=>r[i+1]-a.rows[0][i+1]);
    const amplitude=Math.max(...seq.map(Math.abs));
    const v=seq.map(x=>amplitude<1e-7?0:Math.round(x/amplitude*10000));
    return [v.join(','),v.map(x=>-x).join(',')].sort()[0];
  });
  return [...new Set(channels)].sort().join('|');
}
module.exports={analyze,shafts,screen,topology,motionKey,csv,perturb,overlaps,box};
