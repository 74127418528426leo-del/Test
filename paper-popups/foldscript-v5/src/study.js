'use strict';
const {check,pose,sub,len,degree}=require('./model'),{inspect,validate}=require('./gate');
// Ignore the name, scale, color, layout, sibling order and repeat count of every
// branch. Matching skeletons stay in one family even with different parameters.
function skeleton(s){
  const children=new Map([[null,[]]]);
  for(const b of s.parts){children.set(b.id,[]);children.get(b.parent).push(b.id)}
  const memo=new Map();
  function visit(id){
    const shape='('+[...new Set(children.get(id).map(visit))].sort().join(',')+')';
    memo.set(id,shape);return shape;
  }
  const family=visit(null);
  return {family,memo,children};
}
function profiles(s){
  const {memo,children}=skeleton(s);
  const curves=s.parts.map(p=>({id:p.id,branch:memo.get(p.id),parent:p.parent,children:children.get(p.id),points:[],excursion:0}));
  for(let i=0;i<=36;i++){
    const f=pose(s,5*i);
    for(const c of curves){
      const j=f.joints[c.id],dir=j.walls[0].u,axis=c.parent?f.joints[c.parent].walls[0].u:[1,0];
      // Local turn at the actual driving hinge, independent of the global pose.
      const angle=Math.atan2(dir[1]*axis[0]-dir[0]*axis[1],dir[0]*axis[0]+dir[1]*axis[1])/degree;
      c.points.push(angle);
      if(i===0)c.start=j.tip;
      c.excursion=Math.max(c.excursion,len(sub(j.tip,c.start)));
    }
  }
  return curves;
}
function distance(a,b){
  return Math.sqrt(a.points.reduce((sum,x,i)=>sum+(x-b.points[i])**2,0)/a.points.length);
}
function qualify(s,earlier){
  validate(s);
  const sk=skeleton(s);
  check(!earlier.some(p=>s.id===p.id),'ID already used');
  check(!earlier.some(p=>skeleton(p).family===sk.family),'Repeated mechanical family including copies with new dimensions, names or colors');
  const depth=validate(s);
  check(depth>=4,'At least four coupled levels');
  const base=earlier.flatMap(profiles),candidate=profiles(s);
  const rare=candidate.filter(c=>c.excursion>=25&&c.children.length&&base.every(b=>distance(c,b)>=6));
  // Both unusual drivers must be in one causal chain. Spectators cannot qualify.
  const seen=new Set(base.map(p=>p.branch));
  const witness=rare.find(c=>!seen.has(c.branch)&&rare.some(d=>d.parent===c.id&&distance(c,d)>=6));
  check(witness,'Need two consecutive, independently distinct drivers carrying downstream stock');
  const child=rare.find(d=>d.parent===witness.id&&distance(witness,d)>=6);
  const cut=s.parts.filter(p=>p.parent===child.id);
  check(cut.some(p=>p.w*p.L>=250&&candidate.find(c=>c.id===p.id).excursion>=25),'Insufficient visible downstream motion');
  const nominal=inspect(s);
  return {id:s.id,witness:[witness.id,child.id],nominal,classification:'research variant only',inventedPrimitives:0,certified:false};
}
module.exports={skeleton,profiles,distance,qualify};
