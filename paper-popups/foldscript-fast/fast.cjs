#!/usr/bin/env node
'use strict';
/* FoldScript Fast | Node 20+ | one file, no install.
   Research tool for a two-link cover carrying a slotted A -> B -> C train.
   No approval, publication or certification. Units are mm and degrees. */
const fs=require('node:fs');
const {performance}=require('node:perf_hooks');
const EPS=1e-7,DEG=Math.PI/180;
const defaults={
  links:[[1.4065892843401693,.9287071453947593,.8527819199526091,.6600759775975532],
    [.8395105170016127,.6952213062923172,1.2052619802983784,1.0601414907780407]],
  lengthOffsets:[0,0],pinRadius:.45,slotHalf:.55,railHeight:3.5,stopHeight:4,
  fullSpine:false,drive:30,lever:9,pivotB:43,pivotC:47
};
const fields=['baseY','baseZ','rearY','rearDepth','length'];
const information={scope:'sampled mechanical research',certified:false,physicalBuilds:0,inventionCredit:0};
const grid=Array.from({length:721},(_,i)=>i/4),fine=[0,.001,.01,.05,.1,...grid.slice(1)];
const cycles={forward:grid,reverse:grid.slice().reverse(),midpoints:grid.slice(1).map(t=>t-.125)};
const requireOk=(v,m)=>{if(!v)throw Error(m)};
function settings(input={}){
  requireOk(input&&Object.getPrototypeOf(input)===Object.prototype&&Object.keys(input).every(k=>Object.hasOwn(defaults,k)),'Unknown settings. Use node fast.cjs template');
  const s={...defaults,...input};
  const number=(x,l,h)=>requireOk(Number.isFinite(x)&&x>=l&&x<=h,'Expected a number in ['+l+', '+h+']');
  const pair=k=>requireOk(Array.isArray(s[k])&&s[k].length===2,'Need two '+k);
  pair('links');pair('lengthOffsets');
  for(const a of s.links){
    requireOk(Array.isArray(a)&&a.length===4,'Each link requires four coordinates');
    a.forEach((x,i)=>number(x,i%2?.46:.4,i%2?1.9:6));
  }
  s.lengthOffsets.forEach(x=>number(x,-.3,.3));
  for(const [k,min,max] of [['pinRadius',.25,.65],['slotHalf',.3,.75],['railHeight',3,4],['stopHeight',3.8,4.1],['drive',24,36],['lever',6,12],['pivotB',38,46],['pivotC',44,52]])number(s[k],min,max);
  requireOk(typeof s.fullSpine==='boolean'&&s.pivotC>s.pivotB,'Invalid wall or reversed pivots');
  return structuredClone(s);
}
function getLink(v,bias){
  const [a,h,b,k]=v;
  return {a,h,b,k,l:Math.hypot(b-a,4-k-h)+bias};
}
function frame(){return {y:0,z:0,u:1,v:0}}
function orient(f,y,z,u,v){f.y=y;f.z=z;f.u=u;f.v=v}
function compile(input={}){
  const s=settings(input),[p,q]=s.links.map((v,i)=>getLink(v,s.lengthOffsets[i]));
  const sign=Math.sign(((q.a-q.b)-(p.a-p.b))*(4-p.k-p.h)-((q.h+q.k)-(p.h+p.k))*(p.b-p.a));
  requireOk(sign&&p.l>0&&q.l>0,'Ambiguous branch or nonpositive link');
  const base=frame(),rear=frame(),root=frame(),far=frame(),B=frame(),C=frame(),bar=[frame(),frame()];
  // The fixed rail pivots come from the unperturbed root at zero.
  const uz=1.55/46,uy=Math.sqrt(1-uz*uz);
  for(const [f,y] of [[B,s.pivotB],[C,s.pivotC]]){
    f.y=y;f.z=.45+(y-27)*uz/uy-.1/uy;
  }
  const solids=[],skips=new Set(),pairs=[];
  function attach(id,f,x0,x1,a,b,h,k,r=0){
    const item={id,f,x0,x1,localY:(a+b)/2,localZ:(h+k)/2,hh:(k-h)/2,hw:(b-a)/2,
      r,y:0,z:0,u:0,v:0,dy:0,dz:0};
    solids.push(item);return item;
  }
  const disk=(id,f,x0,x1,y,z,r)=>attach(id,f,x0,x1,y,y,z,z,r);
  const key=(a,b)=>a<b?a+'|'+b:b+'|'+a;
  const skip=(a,...list)=>list.forEach(b=>skips.add(key(a,b)));
  const unit=list=>list.forEach((n,i)=>skip(n,...list.slice(0,i)));
  attach('pad0',base,12,44,23,27,0,.45);attach('pad1',rear,12,44,23,27,-.45,0);
  attach('A0',root,12,44,0,46,-.2,0);attach('A1',far,12,44,0,46,0,.2);
  function rail(name,f,x,end,start,finish){
    const lands=[['hub',0,start,-.85,.85],['end',finish,end,-.85,.85],['left',start,finish,-.85,-s.slotHalf],['right',start,finish,s.slotHalf,.85]];
    const group=lands.map(([k,a,b,c,d])=>{
      attach(name+'-'+k,f,x-.1,x+.1,a,b,c,d);return name+'-'+k;
    });
    unit(group);skip(name+'-pivot',...group,name+'-bracket');skip(name+'-wing',...group);
    if(name==='B')skip('B-C-pin',...group);
  }
  rail('B',B,48,43.8,13.2,43);rail('C',C,54,24.8,4.2,13.8);
  const wb=attach('B-wing',B,48.1,53.3,34,41,.65,.85),wc=attach('C-wing',C,54.1,76.1,16,24,.65,.85);
  for(const [name,pin,x] of [['B',B,47.6],['C',C,53.6]]){
    attach(name+'-foot',base,x-.6,x+.2,pin.y-2,pin.y+2,0,.2);
    attach(name+'-bracket',base,x,x+.2,pin.y-.7,pin.y+.7,.2,pin.z);
    skip(name+'-foot','cover0',name+'-bracket');
  }
  attach('A-flange',root,43.8,44,s.drive-.8,s.drive+.8,-.8,.6);
  disk('A-B-pin',root,43.95,48.1,s.drive,-.1,s.pinRadius);
  disk('B-C-pin',B,47.9,54.1,s.lever,0,s.pinRadius);
  disk('B-pivot',B,47.6,48.1,0,0,.4);disk('C-pivot',C,53.6,54.1,0,0,.4);
  skip('A-flange','A0');skip('A-B-pin','A0','A-flange');
  attach('cover0',base,0,90,0,119,-.45,0);attach('cover1',rear,0,90,0,119,0,.45);
  for(const j of [0,1])skip('pad'+j,'A'+j,'cover'+j);
  for(const x of [0,85]){
    attach('stop'+x,base,x,x+5,110,119,0,s.stopHeight);
    attach('stop-rail'+x,base,x,x+5,0,110,0,s.railHeight);
  }
  for(const [l,r] of (s.fullSpine?[[5,85]]:[[5,6.5],[10.8,85]])){
    attach(s.fullSpine?'stop-spine':'stop-spine'+l,base,l,r,0,.2,0,3.5);
  }
  for(const part of solids)if(part.id.startsWith('stop'))skip('cover0',part.id);
  for(const [i,{a,h,b,k,l}] of [p,q].entries()){
    const x=7+2*i,L='bind-L'+i,A='bind-A'+i,E='bind-E'+i,F='bind-AF'+i,G='bind-EF'+i,M='bind-AP'+i,N='bind-EP'+i;
    attach(L,bar[i],x+.3,x+.5,0,l,-.35,.35);
    disk(L+'a',bar[i],x+.3,x+.5,0,0,.45);disk(L+'b',bar[i],x+.3,x+.5,l,0,.45);
    attach(A,base,x,x+.2,a-.1,a+.1,.15,h);attach(F,base,x,x+1.3,a-.4,a+.4,0,.15);
    attach(E,rear,x+.6,x+.8,b-.1,b+.1,-k,-.15);attach(G,rear,x,x+1.3,b-.4,b+.4,-.15,0);
    disk(A+'head',base,x,x+.2,a,h,.45);disk(E+'head',rear,x+.6,x+.8,b,-k,.45);
    disk(M,base,x,x+.5,a,h,.2);disk(N,rear,x+.3,x+.8,b,-k,.2);
    unit([L,L+'a',L+'b']);unit([A,F,A+'head']);unit([E,G,E+'head']);
    skip('cover0',A,F);skip('cover1',E,G);skip(M,A,A+'head',L,L+'a');skip(N,E,E+'head',L,L+'b');
  }
  // Every axial interval is fixed for a design. Build this list once per design.
  for(let i=0;i<solids.length;i++)for(let j=0;j<i;j++){
    const a=solids[i],b=solids[j],x=Math.min(a.x1,b.x1)-Math.max(a.x0,b.x0);
    if(x>EPS&&!skips.has(key(a.id,b.id)))pairs.push({a,b,x});
  }
  function pose(angle){
    requireOk(Number.isFinite(angle)&&angle>=0&&angle<=180,'Angle outside 0–180');
    const c=Math.cos(angle*DEG),d=Math.sin(angle*DEG);
    const py=p.a-c*p.b-d*p.k,pz=p.h-d*p.b+c*p.k;
    const qy=q.a-c*q.b-d*q.k,qz=q.h-d*q.b+c*q.k;
    const dy=qy-py,dz=qz-pz,d2=dy*dy+dz*dz,dist=Math.sqrt(d2);
    if(dist<1e-12)return {angle,error:'coincident centers',hits:[]};
    const x=(p.l*p.l-q.l*q.l+d2)/(2*dist),rad=p.l*p.l-x*x;
    if(rad < -1e-9)return {angle,error:'unreachable binding',hits:[]};
    const k=sign*Math.sqrt(Math.max(0,rad));
    const y=py+(x*dy-k*dz)/dist,z=pz+(x*dz+k*dy)/dist;
    orient(rear,y,z,c,d);
    orient(bar[0],p.a,p.h,(y-py)/p.l,(z-pz)/p.l);
    orient(bar[1],q.a,q.h,(y-qy)/q.l,(z-qz)/q.l);
    const det=bar[0].u*bar[1].v-bar[0].v*bar[1].u;
    const hy=y+27*c+.45*d,hz=z+27*d-.45*c;
    const ry=hy-27,rz=hz-.45,span2=ry*ry+rz*rz;
    if(span2>92*92||span2<1e-16)return {angle,error:'unreachable root',hits:[]};
    const scale=Math.sqrt(46*46/span2-.25),ty=27+ry*.5+scale*rz,tz=.45+rz*.5-scale*ry;
    orient(root,27,.45,(ty-27)/46,(tz-.45)/46);
    orient(far,hy,hz,(ty-hy)/46,(tz-hz)/46);
    const by=27+s.drive*root.u+.1*root.v-B.y,bz=.45+s.drive*root.v-.1*root.u-B.z;
    const rb=Math.sqrt(by*by+bz*bz);
    if(rb<1e-10)return {angle,error:'B axis undefined',hits:[]};
    B.u=by/rb;B.v=bz/rb;
    const cy=B.y+s.lever*B.u-C.y,cz=B.z+s.lever*B.v-C.z;
    const rc=Math.sqrt(cy*cy+cz*cz);
    if(rc<1e-10)return {angle,error:'C axis undefined',hits:[]};
    C.u=cy/rc;C.v=cz/rc;
    for(const obj of solids){
      const f=obj.f;
      obj.y=f.y+obj.localY*f.u-obj.localZ*f.v;
      obj.z=f.z+obj.localY*f.v+obj.localZ*f.u;
      obj.u=f.u;obj.v=f.v;
      obj.dy=obj.r||obj.hw*Math.abs(f.u)+obj.hh*Math.abs(f.v);
      obj.dz=obj.r||obj.hw*Math.abs(f.v)+obj.hh*Math.abs(f.u);
    }
    const hits=[];
    for(const pair of pairs){
      const a=pair.a,b=pair.b;
      if(Math.abs(a.y-b.y)>a.dy+b.dy||Math.abs(a.z-b.z)>a.dz+b.dz)continue;
      const dep=overlap(a,b,pair.x);
      if(dep>EPS)hits.push([a.id,b.id,dep]);
    }
    return {angle,origin:[y,z],binding_det:det,B_deg:Math.atan2(B.v,B.u)/DEG,C_deg:Math.atan2(C.v,C.u)/DEG,
      B_radius:rb,C_radius:rc,B_slot_margin:Math.min(rb-13.2,43-rb)-s.pinRadius,
      C_slot_margin:Math.min(rc-4.2,13.8-rc)-s.pinRadius,B_top:wb.z+wb.dz,C_top:wc.z+wc.dz,hits};
  }
  return {pose,solids,pairs,settings:s};
}
// Interval projection on all four rectangle axes. The width cap handles containment.
function overlap(a,b,x){
  if(b.r){
    if(a.r)return Math.min(x,a.r+b.r-Math.hypot(a.y-b.y,a.z-b.z));
    const swap=a;a=b;b=swap;
  }
  const y=a.y-b.y,z=a.z-b.z;
  if(a.r){
    const h=Math.max(0,Math.abs(y*b.u+z*b.v)-b.hw),k=Math.max(0,Math.abs(z*b.u-y*b.v)-b.hh);
    return Math.min(x,a.r-Math.sqrt(h*h+k*k));
  }
  const c=Math.abs(a.u*b.u+a.v*b.v),s=Math.abs(a.u*b.v-a.v*b.u);
  const m=b.hw*c+b.hh*s,n=b.hw*s+b.hh*c;
  const l=a.hw*c+a.hh*s,r=a.hw*s+a.hh*c;
  return Math.min(x,2*Math.min(a.hw,a.hh,b.hw,b.hh,m,n,l,r),
    a.hw+m-Math.abs(y*a.u+z*a.v),a.hh+n-Math.abs(z*a.u-y*a.v),
    b.hw+l-Math.abs(y*b.u+z*b.v),b.hh+r-Math.abs(z*b.u-y*b.v));
}
function sweep(engine,angles,emit){
  let failed=0,first=null,minB=Infinity,minC=Infinity,minDet=Infinity;
  for(const t of angles){
    const row=engine.pose(t);
    if(emit)emit(row);
    if(row.error||row.hits.length){failed++;if(!first)first=row}
    if(row.error)continue;
    minB=Math.min(minB,row.B_slot_margin);minC=Math.min(minC,row.C_slot_margin);
    minDet=Math.min(minDet,Math.abs(row.binding_det));
  }
  const safe=n=>Number.isFinite(n)?n:null;
  return {poses:angles.length,failed,first_failure:first?[first]:[],
    min_B_margin:safe(minB),min_C_margin:safe(minC),min_abs_binding_det:safe(minDet)};
}
function replay(input,emit){
  const e=compile(input),out={};
  for(const [name,angles] of Object.entries(cycles))out[name]=sweep(e,angles,emit);
  return out;
}
module.exports={compile,replay,sweep,defaults,grid,cycles,fine,settings,overlap};

function inspectClosure(e){
  const closed=e.pose(0);
  if(closed.error)return {error:closed.error};
  const [y,z]=closed.origin,exposed=[];
  for(const b of e.solids){
    if(b.id==='cover0'||b.id==='cover1')continue;
    const spill=Math.max(-b.x0,b.x1-90,Math.max(0,y)-b.y+b.dy,b.y+b.dy-Math.min(119,y+119),b.dz-b.z,b.z+b.dz-z);
    if(spill>EPS)exposed.push({id:b.id,mm:spill});
  }
  return {stackMm:z+.9,stopClearanceMm:z-e.settings.stopHeight,registrationMm:y,
    sideOpeningMm:z-e.settings.railHeight,spineBreakMm:e.settings.fullSpine?0:4.3,exposed,
    withinStackBudget:z>0&&z+.9<=5+EPS,closedOverlaps:closed.hits.length};
}
function shift(settingsIn,link,field,delta){
  const t=settings(settingsIn),j=fields.indexOf(field);
  requireOk([0,1].includes(link)&&j>=0&&Number.isFinite(delta),'Unknown perturbation');
  if(j===4)t.lengthOffsets[link]+=delta;
  else {
    const a=t.links[link],before=getLink(a,0).l;
    a[j]+=delta;
    // A misplaced hole does not resize the physical link.
    t.lengthOffsets[link]+=before-getLink(a,0).l;
  }
  return t;
}
function stress(input={}){
  const rows=[];
  for(const field of fields)for(const i of [0,1])for(const delta of [-.05,.05]){
    const e=compile(shift(input,i,field,delta)),c=inspectClosure(e);
    let failures=0,first=null,invalid=0,max=0;
    for(const [leg,angles] of Object.entries(cycles)){
      for(const angle of angles){
        const row=e.pose(angle);
        if(row.error||row.hits.length){
          failures++;if(row.error)invalid++;
          if(!first)first={leg,angle,issue:row.error||row.hits[0]};
          for(const h of row.hits)max=Math.max(max,h[2]);
        }
      }
    }
    rows.push({field,linkIndex:i,delta,stopClearanceMm:c.stopClearanceMm,registrationMm:c.registrationMm,stackMm:c.stackMm,
      failures,invalid,first,maxOverlapMm:max,exposed:c.exposed?.map(d=>d.id)});
  }
  return {...information,deltaMm:.05,profiles:rows.length,posesPerProfile:2162,stopInterferences:rows.filter(r=>r.stopClearanceMm< -EPS).length,
    profilesWithCollision:rows.filter(r=>r.failures>r.invalid).length,profilesUnsolved:rows.filter(r=>r.invalid).length,
    profilesWithClosedExposure:rows.filter(r=>r.exposed?.length).length,rows};
}
function evaluate(input={}){
  const e=compile(input),closure=inspectClosure(e),cycle=replay(input);
  const overlaps=Object.values(cycle).reduce((sum,c)=>sum+c.failed,0);
  const errors=[];
  if(overlaps)errors.push('interference or unsolved pose');
  if(closure.error||!closure.withinStackBudget||closure.exposed?.length)errors.push('containment');
  if(Math.abs(closure.registrationMm)>EPS)errors.push('cover misregistration');
  if(closure.spineBreakMm>0||closure.sideOpeningMm>EPS)errors.push('edge openings remain');
  if(e.settings.slotHalf-e.settings.pinRadius<=EPS)errors.push('insufficient running clearance');
  if(Object.values(cycle).some(t=>!(t.min_abs_binding_det>1e-6)))errors.push('singular or ill-conditioned');
  return {...information,solids:e.solids.length,eligiblePairs:e.pairs.length,cycle,closure,errors,
    decision:errors.length?'RESEARCH BLOCKED':'BENCH REVIEW ONLY'};
}
// Report reversals by height, not by output angle. Only the measured samples
// determine the interval in which B rises while C descends.
function measure(input,angles=grid){
  const e=compile(input),closure=inspectClosure(e);
  if(closure.error||!closure.withinStackBudget||closure.exposed.length||Math.abs(closure.registrationMm)>EPS)
    return {reject:'closed bounds or alignment'};
  if(e.settings.slotHalf-e.settings.pinRadius<.05-EPS)return {reject:'side clearance'};
  let highB=-Infinity,highC=-Infinity,atB=0,atC=0,margin=Infinity,det=Infinity;
  const trace=[];
  for(const angle of angles){
    const p=e.pose(angle);
    if(p.error||p.hits.length)return {reject:p.error||p.hits[0].slice(0,2).join(' x '),angle};
    margin=Math.min(margin,p.B_slot_margin,p.C_slot_margin);det=Math.min(det,Math.abs(p.binding_det));
    if(margin<.25||det<.1)return {reject:'end margin or determinant',angle};
    if(p.B_top>highB){atB=trace.length;highB=p.B_top}
    if(p.C_top>highC){atC=trace.length;highC=p.C_top}
    trace.push(p);
  }
  if(atB<=atC)return {reject:'missing staggered peaks'};
  for(let i=atC+1;i<=atB;i++)
    if(trace[i].C_top>trace[i-1].C_top+EPS||trace[i].B_top<trace[i-1].B_top-EPS)return {reject:'interrupted event'};
  const rise=highB-trace[atC].B_top,drop=highC-trace[atB].C_top;
  if(rise<1||drop<1)return {reject:'weak event'};
  return {riseMm:rise,dropMm:drop,balancedMm:Math.min(rise,drop),from:trace[atC].angle,to:trace[atB].angle,
    minSlotEndMm:margin,minDet:det,curve:trace.filter(p=>p.angle%10===0).flatMap(p=>[p.B_top,p.C_top])};
}
function search(input={},limit=512,want=3){
  requireOk(Number.isInteger(limit)&&limit>=1&&limit<=25000&&Number.isInteger(want)&&want>0&&want<=12,'Use 1..25000 draws and 1..12 results');
  const s=settings(input),coarse=Array.from({length:37},(_,i)=>i*5),rejects=Object.create(null),pool=[],kept=[],seen=new Set();
  const reject=k=>{rejects[k]=(rejects[k]||0)+1};
  let seed=61403;
  const draw=()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296};
  const varied=(x,t,l,h)=>Math.max(l,Math.min(h,Math.round((x+(draw()*2-1)*t)*20)/20));
  for(let i=0;i<limit;i++){
    const patch={drive:varied(s.drive,2.5,24,36),lever:varied(s.lever,1.3,6,12),pivotB:varied(s.pivotB,2,38,46),pivotC:varied(s.pivotC,2,44,52)};
    const key=JSON.stringify(patch);
    if(seen.has(key)){reject('duplicate');continue}seen.add(key);
    if(patch.pivotC<=patch.pivotB){reject('pivot ordering');continue}
    const m=measure({...s,...patch},coarse);
    if(m.reject){reject(m.reject);continue}
    pool.push({patch,m});
  }
  pool.sort((a,b)=>b.m.balancedMm-a.m.balancedMm);
  const distinct=[],rms=(a,b)=>Math.sqrt(a.reduce((z,x,i)=>z+(x-b[i])**2,0)/a.length);
  let replays=0;
  const reference=measure(s,coarse);
  if(reference.curve)distinct.push(reference.curve);
  for(const {patch,m} of pool){
    if(kept.length>=want)break;
    if(distinct.some(v=>rms(v,m.curve)<.6))continue;
    const set={...s,...patch};replays++;
    const full=evaluate(set);
    if(full.errors.some(reason=>reason!=='edge openings remain'))continue;
    const checked=measure(set,Array.from({length:1441},(_,i)=>i/8));
    if(checked.reject)continue;
    const {curve,...event}=checked;
    distinct.push(curve);
    kept.push({patch,event,unresolved:full.errors,failedReplaySamples:0});
  }
  return {...information,seed:61403,draws:limit,uniqueInputs:seen.size,coarseAngles:37,coarseSurvivors:pool.length,
    coarseRejections:rejects,denseReplays:replays,posesPerReplay:2162,shortlist:kept,
    status:'Variants only. Run stress on each changed design. Edge visibility, attachment and physical reliability unresolved.'};
}
function read(file){
  if(!file)return {};
  const stat=fs.lstatSync(file);
  requireOk(stat.isFile()&&stat.size<16384,'Expected one small settings JSON');
  return JSON.parse(fs.readFileSync(file,'utf8'));
}
function main([cmd='check',...args]){
  const t=performance.now();
  let result;
  if(cmd==='template'&&!args.length)result=defaults;
  else if(cmd==='search'&&args.length<=3)result=search(read(args[2]),Number(args[0]||512),Number(args[1]||3));
  else if(cmd==='pose'&&args.length>=1&&args.length<=2)result=compile(read(args[1])).pose(Number(args[0]));
  else if(['check','replay','stress','event'].includes(cmd)&&args.length<=1){
    const s=read(args[0]);
    result=({check:evaluate,replay,stress,event:measure})[cmd](s);
  }else throw Error('node fast.cjs check|replay|stress|event [settings.json] / pose DEGREES [settings.json] / search [N] [K] [settings.json] / template');
  console.log(JSON.stringify(result,null,2));
  if(cmd!=='template')console.error('Research only. Elapsed '+(performance.now()-t).toFixed(1)+' ms. No certificate.');
}
Object.assign(module.exports,{shift,stress,inspectClosure,evaluate,measure,search});
if(require.main===module)try{main(process.argv.slice(2))}catch(e){console.error('Stopped: '+e.message);process.exitCode=1}
