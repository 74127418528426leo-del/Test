'use strict';
const {joint}=require('./kinematics');
const {visibility}=require('./visibility');
const standard=Object.freeze({version:2,minArea:360,minShare:.03,distance:.18,travel:12,apart:.13,tipGap:.055,
  sustainedAt:.10,sustainedFrames:18,count:2/3,carriedArea:2/3,allArea:.30,mean:.15,cap:.25,
  visibleAngles:4,sharedAngles:3,views:2});
const normalize=s=>(s||'').normalize('NFKD').toLowerCase().replace(/[^\p{L}\p{N}]/gu,'');
const sum=(a,f)=>a.reduce((s,t)=>s+f(t),0);
// Both reflections use a single consistent coordinate frame over the sweep.
// The sustained test compares every track, including earlier carrier ridges.
function gap(a,b){
  let d=0,r=0,td=0,tr=0,cd=0,cr=0;
  const same=a.type===b.type,ridge=a.type==='ridge';
  for(let i=1;i<=36;i++){
    const v=a.dense[i],u=b.dense[i],base=(v[0]-u[0])**2+(v[1]-u[1])**2;
    let x=base+(v[2]-u[2])**2,y=base+(v[2]+u[2])**2;
    td+=x;tr+=y;
    if(same){
      for(let j=3;j<v.length;j++)x+=.5*(v[j]-u[j])**2;
      y+=ridge?.5*((v[3]-u[5])**2+(v[4]+u[6])**2+(v[5]-u[3])**2+(v[6]+u[4])**2):
        .5*((v[3]-u[3])**2+(v[4]-u[4])**2+(v[5]+u[5])**2);
    }
    d+=x;r+=y;
    if(x>=standard.sustainedAt**2)cd++;
    if(y>=standard.sustainedAt**2)cr++;
  }
  return {distance:Math.sqrt(Math.min(d,r)/36),tip:Math.sqrt(Math.min(td,tr)/36),frames:Math.min(cd,cr)};
}
function nearest(t,archive){
  let distance=Infinity,match=null,frames=36;
  for(const old of archive)for(const u of old.tracks){
    if(u.type!==t.type)continue;
    const g=gap(t,u);
    frames=Math.min(frames,g.frames);
    if(g.distance<distance){distance=g.distance;match=old.title+' / '+u.id;}
  }
  return {distance:match?distance:null,match,frames};
}
function report(model,signature,archive,{screen=true}={}){
  const S=standard,all=signature.tracks,carried=all.filter(t=>t.carried);
  const roots=all.filter(t=>!t.carried),history=new Set(archive.flatMap(e=>e.pairs));
  const roles=new Set(archive.flatMap(e=>e.tracks.map(t=>t.role)));
  const total=sum(all,t=>t.area),surface=sum(carried,t=>t.area);
  const results=carried.map(t=>{
    const {match,distance,frames}=nearest(t,archive);
    const distinct=match!==null&&distance>=S.distance&&frames>=S.sustainedFrames&&t.swing>=S.travel;
    return {part:t.id,root:t.root,role:t.role,newRoute:!roles.has(t.role),match,distance,frames,
      travelMm:t.swing,areaMm2:t.area,distinct};
  });
  const ratio=(x,y)=>y>0?x/y:0;
  const mean=ratio(sum(results,t=>t.areaMm2*Math.min(S.cap,t.distance??0)),surface);
  const display=screen?visibility(model,carried):null;
  const candidates=[];
  for(const [i,r] of results.entries()){
    r.visible=display?.parts[r.part]??null;
    r.substantial=r.areaMm2>=Math.max(S.minArea,S.minShare*total);
    if(r.distinct&&r.substantial&&(!display||r.visible.angles>=S.visibleAngles&&r.visible.views>=S.views))candidates.push(i);
  }
  const edges=new Map();
  for(const i of candidates)for(const j of candidates)if(j<i){
    const a=carried[i],b=carried[j],g=gap(a,b),key=joint(a,b),same=a.root===b.root;
    const independent=a.role!==b.role&&g.tip>=S.tipGap&&(a.type!==b.type||g.distance>=S.apart);
    const shared=display?.shared(a.id,b.id)??null;
    edges.set(i*16+j,{pair:[b.id,a.id],key,independent,tipGap:g.tip,shared,
      newPair:same&&!history.has(key),witness:independent&&same&&!history.has(key)&&
        (!display||shared.angles>=S.sharedAngles&&shared.views>=S.views)});
  }
  // At most eleven passengers. Exhaustive selection avoids rewarding
  // duplicate branches and avoids depending on source order or part names.
  let best=null;
  for(let mask=0;mask<2**candidates.length;mask++){
    const ids=candidates.filter((i,j)=>mask&(1<<j)),pairs=[];
    let ok=true;
    for(const i of ids)for(const j of ids)if(j<i){
      const edge=edges.get(i*16+j);
      if(!edge.independent)ok=false;
      if(edge.witness)pairs.push(edge);
    }
    if(!ok)continue;
    const area=sum(ids,i=>carried[i].area),count=ids.length;
    const coverage=ratio(area,surface),fraction=ratio(area,total);
    const covered=roots.filter(t=>ids.some(i=>carried[i].root===t.id)).length;
    const checks={twoIndependent:count>=2,newCoupling:pairs.length>0,allCarriers:covered===roots.length,
      majority:count>=carried.length*S.count,carriedPaper:coverage>=S.carriedArea,wholePaper:fraction>=S.allArea};
    const rank=Object.values(checks).filter(Boolean).length*100+count*2+coverage;
    if(!best||rank>best.rank)best={rank,ids,checks,coverage,fraction,pairs};
  }
  const checks={newStructure:!archive.some(e=>e.shape===signature.shape),...best.checks,
    wholeMotion:mean>=S.mean,visibilityChecked:!!display};
  const editing={freshTitle:!!normalize(signature.title)&&!archive.some(e=>normalize(e.title)===normalize(signature.title)),
    freshCaption:normalize(signature.caption).length>=8&&!archive.some(e=>normalize(e.caption)===normalize(signature.caption))};
  const failures=Object.keys(checks).filter(key=>!checks[key]),editorial=Object.keys(editing).filter(key=>!editing[key]);
  const reasons={newStructure:'The hinge tree already exists',twoIndependent:'Need two distinct, visible carried paths on different routes',
    newCoupling:'Show a previously unseen pair of paths on one carrier moving in view together',
    allCarriers:'Every book-mounted ridge needs a qualifying passenger',majority:'At least two thirds of carried pieces must qualify',
    carriedPaper:'Qualifying paths must move two thirds of carried paper',wholePaper:'Qualifying paths must move 30% of all moving paper',
    wholeMotion:'The weighted motion distance must reach 0.150',visibilityChecked:'Run the full visibility check',
    freshTitle:'Use a fresh title',freshCaption:'Write a unique caption with at least eight letters or digits'};
  results.forEach((r,i)=>{r.credited=best.ids.includes(i);});
  return {version:S.version,comparedWith:archive.length,status:failures.length||editorial.length?'rejected':'motion candidate',
    principle:'unproven',physicalTrial:'pending',visualReview:'pending',checks,editing,failures,editorial,
    reasons:[...failures,...editorial].map(k=>reasons[k]),credited:best.ids.length,carried:carried.length,
    carriedShare:best.coverage,movingShare:best.fraction,mean,structure:signature.shape,witnesses:best.pairs,
    parts:results,views:display?.rows??[]};
}
module.exports={standard,report,gap,normalize};
