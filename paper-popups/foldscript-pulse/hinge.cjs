'use strict';
const {check,fast,bearing,status}=require('./bridge.cjs');
function crossing(settings){
  const e=fast.compile(settings);
  function event(a){
    const p=e.pose(a);
    return p.error?{error:p.error}:p.hits.length?{hit:p.hits[0]}:null;
  }
  const zero=event(0);
  if(zero) return {clear:null,detected:0,issue:zero};
  for(let j=1;j<=1440;j++){
    const a=j/8;
    if(!event(a)) continue;
    let lo=a-.125,hi=a;
    for(let i=0;i<24;i++){
      const mid=(lo+hi)*.5;
      if(event(mid)) hi=mid;
      else lo=mid;
    }
    return {firstGridHit:a,clear:lo,detected:hi,issue:event(hi)};
  }
  return null;
}
function diagnose(){
  const rows=[];
  for(const item of bearing.cases().fitted) for(const delta of [-.01,.01]){
    const i=item.linkIndex,altered=fast.shift(item.settings,i,'length',delta);
    const [y,z,b,k]=altered.links[i],length=Math.hypot(b-y,4-k-z)+altered.lengthOffsets[i];
    const settings=bearing.fit(altered,i,length);
    const before=bearing.replay(altered),ideal=bearing.replay(settings);
    const rails={...settings,railHeight:4},spine={...settings,fullSpine:true};
    rows.push({id:item.id,link:i,delta,length,settings,before,ideal,
      rail:bearing.replay(rails),spine:bearing.replay(spine),
      railNear:crossing(rails),spineNear:crossing(spine)});
  }
  const count=field=>rows.filter(r=>r[field].contacts>0).length;
  const failures=field=>rows.filter(r=>r[field].endpointError===null||r[field].endpointError>1e-7).length;
  const range=key=>{
    const hit=rows.filter(r=>r[key]?.issue.hit);
    return hit.length?{cases:hit.length,earliest:Math.min(...hit.map(r=>r[key].detected)),
      latest:Math.max(...hit.map(r=>r[key].detected)),example:hit[0][key]}:null;
  };
  check(rows.length===64,'Missing fit cases');
  return {...status,summary:{cases:rows.length,contactsBefore:count('before'),contactsAfter:count('ideal'),
    missedEndpointsBefore:failures('before'),missedEndpointsAfter:failures('ideal'),
    unsolvedAfter:rows.filter(r=>r.ideal.unsolved).length,
    railContacts:count('rail'),spineContacts:count('spine'),railBrackets:range('railNear'),spineBrackets:range('spineNear'),
    sideOpeningMm:rows[0].ideal.sideOpeningMm,spineBreakMm:rows[0].ideal.spineBreakMm},
    limits:'Ideal re-lock only, separate from the V5 hinge. Bisection refines a detected transition in the first sampled 0.125 degree bracket. The numerical contact threshold is not an interval guarantee or a measured onset.',rows};
}
module.exports={crossing,diagnose};
if(require.main===module) console.log(JSON.stringify(diagnose().summary,null,2));
