'use strict';
// Experimental planar section. Arms may differ. Dimensions are never fitted
// by a motion sample. This module issues no V5 review or printable pattern.
const {model:m,gate,check,exact,problem,status}=require('./bridge.cjs');
const {add,sub,dot,mul,advance,rot,len}=m;
function sized(p,L,q) {
  return {...p,L,q,out:p.out.map(([x,y])=>[x,y===p.L?L:y*L/p.L])};
}
function prepare(card,change){
  gate.validate(card);
  exact(change,'id parts');
  const ids=new Set(card.parts.map(p=>p.id));
  check(typeof change.id==='string'&&ids.has(change.id),'Unknown driver');
  check(change.parts&&Object.getPrototypeOf(change.parts)===Object.prototype&&Object.hasOwn(change.parts,change.id),'Missing driver geometry');
  for(const [id,d] of Object.entries(change.parts)){
    check(ids.has(id),'Unknown override '+id);
    exact(d,'q L sign');
    for(const a of [d.q,d.L]) check(Array.isArray(a)&&a.length===2&&a.every(Number.isFinite),'Invalid pair');
    check(d.sign===-1||d.sign===1,'Specify a fixed branch sign');
  }
  const dims=Object.create(null);
  for(const p of card.parts) dims[p.id]=structuredClone(change.parts[p.id]??{L:[p.L,p.L],q:[p.q,p.q],sign:-1});
  // Retain both sides' parent lands, pad sizes, interference zones and contours.
  for(const i of [0,1]) gate.validate({...card,parts:card.parts.map(p=>sized(p,dims[p.id].L[i],dims[p.id].q[i]))});
  return dims;
}
function section(s,angle,dims){
  const f=m.pose({...s,parts:[]},angle);
  function piece(id,p,u,n,length,x,w,t,role){
    const h=[length/2,t/2],center=advance(advance(p,u,h[0]),n,h[1]);
    const b={id,p,u,n,length,x,w,t,role,h,center,axes:[u,n]};
    f.plates.push(b);return b;
  }
  for(const p of s.parts){
    const {id,x,w,parent}=p,{q,L,sign}=dims[id];
    const feet=[0,1].map(i=>{
      if(parent){
        const a=f.joints[parent].walls[i];
        return advance(advance(a.p,a.u,q[i]),a.n,s.paper);
      }
      const leaf=f.leaf[i],b=advance(leaf.p,leaf.u,q[i]);
      piece(id+'-pad'+i,advance(b,leaf.u,-s.pad),leaf.u,leaf.v,s.pad,x+(w-p.foot)/2,p.foot,s.mount,'pad');
      return advance(b,leaf.v,s.mount);
    });
    const d=sub(feet[1],feet[0]),span=len(d);
    check(span>1e-7,'Coincident feet '+id);
    const a=(L[0]**2-L[1]**2+span**2)/(2*span);
    const h=Math.sqrt(L[0]**2-a**2);
    check(h>0,'Unreachable '+id);
    const tip=advance(advance(feet[0],d,a/span),rot(d),sign*h/span);
    const walls=feet.map((pt,i)=>{
      const u=mul(sub(tip,pt),1/L[i]);
      return piece(id+'-'+i,pt,u,mul(rot(u),i?1:-1),L[i],x,w,s.paper,'wall');
    });
    f.joints[id]={tip,feet,walls,span,h};
  }
  return f;
}
const forward=[...Array.from({length:721},(_,i)=>i/4),...Array.from({length:36},(_,i)=>2.625+5*i),
  .001,.01,.05,.1,179.9,179.95,179.99,179.999].sort((a,b)=>a-b);
const reverse=Array.from({length:721},(_,i)=>(720-i)/4);
function inspect(card,change,closureOnly=false) {
  const r={samples:0,first:null,maxResidualMm:0,minAltitudeMm:Infinity,minSpanMm:Infinity,
    minSpineMm:Infinity,maxJumpMm:0,closed:null,scope:closureOnly?'closed position only':'sampled rectangular envelopes'};
  let leg='geometry',angle=0;
  try {
    const dims=prepare(card,change);
    let pairs;
    for(const [label,grid] of (closureOnly?[['closure',[0]]]:[['forward',forward],['reverse',reverse]])) {
      leg=label;
      let previous=null;
      for(angle of grid){
        const f=section(card,angle,dims);
        r.samples++;
        pairs??=m.pairs(f.plates);
        if(angle===0)r.closed=gate.closed(card,f);
        for(const [i,j] of pairs) if(m.intersects(f.plates[i],f.plates[j])){
          r.first={leg,angle,reason:'Envelope overlap',plates:[f.plates[i].id,f.plates[j].id]};
          return r;
        }
        for(const b of f.plates){
          const d=sub(f.o,b.center),u=Math.max(0,Math.abs(dot(d,b.u))-b.h[0]),v=Math.max(0,Math.abs(dot(d,b.n))-b.h[1]);
          r.minSpineMm=Math.min(r.minSpineMm,Math.hypot(u,v)-card.gap/2);
        }
        check(r.minSpineMm>.1,'Spine clearance');
        for(const p of card.parts){
          const j=f.joints[p.id];
          r.minAltitudeMm=Math.min(r.minAltitudeMm,j.h);
          r.minSpanMm=Math.min(r.minSpanMm,j.span);
          for(let i=0;i<2;i++) r.maxResidualMm=Math.max(r.maxResidualMm,Math.abs(len(sub(j.tip,j.feet[i]))-dims[p.id].L[i]));
          if(previous)r.maxJumpMm=Math.max(r.maxJumpMm,len(sub(j.tip,previous[p.id].tip)));
        }
        check(r.minAltitudeMm>1&&r.minSpanMm>.2&&r.maxResidualMm<1e-7&&r.maxJumpMm<2,'Branch, residual or continuity');
        previous=f.joints;
      }
    }
  } catch(e) {r.first={leg,angle,reason:problem(e)}}
  finally {for(const k of ['minAltitudeMm','minSpanMm','minSpineMm'])if(!Number.isFinite(r[k]))r[k]=null}
  return r;
}
function fullStudy(card,change,closedOnly=false) {
  const nominal=inspect(card,change,closedOnly),corners=[];
  for(const p of [-.02,.02])for(const g of [-.1,.1])for(const a of [-.03,.03]){
    const stock={paper:card.paper+p,gap:card.gap+g,mount:card.mount+a};
    corners.push({...stock,report:inspect({...card,...stock},change,closedOnly)});
  }
  return {nominal,corners};
}
function challenge(card,change,tolerances=[.001,.01,.05]){
  const all=prepare(card,change),rows=[];
  check(Array.isArray(tolerances)&&tolerances.length>=1&&tolerances.length<=8&&
    tolerances.every(t=>Number.isFinite(t)&&t>0&&t<=1)&&new Set(tolerances).size===tolerances.length,'Invalid tolerances');
  // Include the unchanged supports too. Test fixed manufactured dimensions,
  // one deviation at a time, without silently recutting either arm.
  for(const tol of tolerances)for(const p of card.parts)for(const field of ['q','L'])
    for(const side of [0,1])for(const sign of [-1,1]){
      const item=structuredClone(all[p.id]),delta=sign*tol;
      item[field][side]+=delta;
      const next={id:change.id,parts:{...change.parts,[p.id]:item}};
      const {first}=inspect(card,next,true);
      rows.push({id:p.id,modified:Object.hasOwn(change.parts,p.id),field,side,delta,first});
    }
  const counts=tolerances.map(mm=>{
    const tests=rows.filter(r=>Math.abs(r.delta)===mm),edits=tests.filter(r=>r.modified);
    return {mm,closedChecks:tests.length,flags:tests.filter(r=>r.first).length,
      editedPartChecks:edits.length,editedPartFlags:edits.filter(r=>r.first).length,
      first:tests.find(r=>r.first)??null};
  });
  return {...status,counts,rows,warning:'Zero-degree stress only. Conservative rectangular envelopes can flag empty cutaways. Surviving is not a full sweep or evidence of buildability.'};
}
module.exports={sized,prepare,section,inspect,challenge,fullStudy};
