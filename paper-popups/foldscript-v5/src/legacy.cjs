#!/usr/bin/env node
'use strict';
/*
  FoldScript V4 supplemental closed-card audit · Read-only, Node 20+
  Run in paper-popups/foldscript-v4 at the referenced V4 release or its
  compatible descendants. No install and no network access are required.

    node /path/FoldScript_Closure_Check.cjs
    node /path/FoldScript_Closure_Check.cjs /path/to/foldscript-v4 /tmp/draft.json
    node /path/FoldScript_Closure_Check.cjs /path/to/foldscript-v4 --csv > /tmp/results.csv

  Exit 0 means no automatic rejection, 1 means bad input or code mismatch,
  2 means at least one rejected model. Neither 0 nor 2 certifies a build.
  Test target: intact opaque leaves with no exposed parts at closure.
  Scope: nominal V4 linkage, selected branch. No moving parts are removed.
  A solid cover is a counterfactual geometry used for diagnosis only.
  Fixed-length link bodies are full length for exterior containment and
  follow V4's joint relief rule for the material contact comparison.
  Only a physical build can verify material stacking, printing, brackets,
  bearings, hinges, adhesive, sliding friction and passive reopening.
*/
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const sha=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const tolerance=1e-7;
const marks=[...Array.from({length:721},(_,i)=>i*.25),...Array.from({length:36},(_,i)=>2.625+5*i)].sort((a,b)=>a-b);
function engine(root){
  const expected={
    engine:'d257aefc8910b213edbc59a86a4adbdca358017afd31fb6aac14702443c3f2a5',
    analysis:'d9b4c1801f835d4fa6832262f00abec125424562e4f24bdca8eb861dbff859c5'
  };
  const files={};
  for(const [key,sum] of Object.entries(expected)){
    const file=path.resolve(root,'src',key+'.js');
    if(!fs.lstatSync(file).isFile()||sha(fs.readFileSync(file))!==sum)throw Error('Expected the pinned V4 source for '+key+'. Check the laboratory path or release.');
    files[key]=file;
  }
  return {...require(files.engine),...require(files.analysis)};
}
function evaluate(c,lib){
  const {validate,solve,shafts,screen,box,overlaps}=lib;
  validate(c);
  const {width:W,depth:D,spine:S,window:[cx,w,d]}=c.book;
  const {paper:t,jointRelief:relief}=c.stock,upper=S+t,lower=-t;
  const zero=solve(c,0),pins=shafts(c,zero),inside=pins.filter(q=>q.op!=='page'&&q.op!=='anchor');
  const extremes={right:-Infinity,left:Infinity,fore:-Infinity,rear:Infinity,top:-Infinity,bottom:Infinity};
  const outside=new Set();
  function vertex(id,x,y,z){
    const e=extremes;
    e.top=Math.max(e.top,z);e.bottom=Math.min(e.bottom,z);
    e.left=Math.min(e.left,x);e.right=Math.max(e.right,x);
    e.fore=Math.max(e.fore,y);e.rear=Math.min(e.rear,y);
    if(x<-tolerance||x>W+tolerance||y<-tolerance||y>D+tolerance||z>upper+tolerance||z<lower-tolerance)outside.add(id);
  }
  const tilt=[];
  for(const b of zero.bars){
    const dy=b.q[0]-b.p[0],dz=b.q[1]-b.p[1],l=Math.hypot(dy,dz);
    tilt.push({part:b.id,degrees:Math.atan2(Math.abs(dz),Math.abs(dy))*180/Math.PI});
    for(const p of [b.p,b.q])for(const sign of [-1,1])for(const side of [-1,1])
      vertex(b.id,b.lane+side*b.width/2,p[0]-sign*t*dz/(2*l),p[1]+sign*t*dy/(2*l));
  }
  for(const pin of pins)for(const x of [pin.x1,pin.x2])for(const dy of [-.5,.5])for(const dz of [-.5,.5])
    vertex('pin '+pin.id,x,pin.point[0]+dy,pin.point[1]+dz);
  const high=inside.slice().sort((a,b)=>b.point[1]-a.point[1])[0];
  const throughWindow=inside.filter(q=>w>0&&q.x1<cx+w/2&&q.x2>cx-w/2&&q.point[0]-.5<d&&q.point[0]+.5>0).map(q=>q.id);
  const solid=[],original=[],byPart=new Map();
  let closedCoverContacts=[];
  for(const angle of marks){
    const pose=solve(c,angle);
    if(screen(c,pose).length)original.push(angle);
    // Keep the shafts and links of the original design, including crossbars.
    // Add a single intact full-length cover slab at the same hinge position.
    const lid=box('solid',[0,S],[D*pose.u[0],S+D*pose.u[1]],W/2,W,t,0,t/2);
    const hits=[];
    for(const b of pose.bars){
      if(overlaps(box(b.id,b.p,b.q,b.lane,b.width,t,relief),lid))hits.push(b.id);
    }
    for(const pin of shafts(c,pose)){
      if(pin.op==='page')continue; // This pin belongs to the moving leaf.
      const [y,z]=pin.point;
      const b=box(pin.id,[y-.5,z],[y+.5,z],(pin.x1+pin.x2)/2,pin.x2-pin.x1,1);
      if(overlaps(b,lid))hits.push('pin '+pin.id);
    }
    if(!angle)closedCoverContacts=hits;
    if(hits.length)solid.push(angle);
    for(const key of hits)byPart.set(key,(byPart.get(key)||0)+1);
  }
  const reasons=[];
  if(w>0)reasons.push('Opening cut into the outside cover');
  if(outside.size)reasons.push('Modeled material exceeds the closed outside faces or perimeter');
  if(original.length)reasons.push('Original configuration has contact warnings');
  if(solid.length)reasons.push('Contact with the intact cover during the sweep');
  return {
    id:c.id,title:c.title,status:reasons.length?'REJECT':'MANUAL REVIEW REQUIRED',reasons,
    sampleCount:marks.length,coverCutPercent:100*w*d/(W*D),innerGapMm:S,topFaceMm:upper,lowerFaceMm:lower,
    closedThicknessWithCoversMm:S+2*t,closedBoundsMm:extremes,partsOutside:[...outside],
    highestMovingPin:high?.id??null,movingPinTopMm:high?high.point[1]+.5:null,
    movingPinAboveExteriorMm:high?Math.max(0,high.point[1]+.5-upper):0,
    movingPinsProjectedIntoWindow:throughWindow,
    tiltFromFlatDegrees:tilt,largestTiltDegrees:Math.max(...tilt.map(v=>v.degrees)),
    originalAnyOverlapSamples:original.length,solidCoverOnlyOverlapSamples:solid.length,
    solidCoverFirstOverlapDeg:solid[0]??null,solidCoverClosedContacts:closedCoverContacts,
    solidCoverHitCounts:Object.fromEntries(byPart),
    offsetBracketsNotScreened:c.nodes.filter(q=>q.op==='point'&&q.offset!==0).map(q=>q.id),
    scope:'No certification. The moving-pin metric excludes page and ground mounts. Exterior bounds include all pins. A cutout fails the intact-cover target even if no pin projects above the outside face. Ensure separate clearance for hardware and all artwork.'
  };
}
function csv(rows){
  const keys=['id','status','coverCutPercent','innerGapMm','topFaceMm','highestMovingPin','movingPinTopMm','movingPinAboveExteriorMm','largestTiltDegrees','originalAnyOverlapSamples','solidCoverOnlyOverlapSamples','solidCoverFirstOverlapDeg','sampleCount','sourceSHA256'];
  return [keys.join(','),...rows.map(r=>keys.map(k=>typeof r[k]==='number'?Number(r[k].toFixed(5)):r[k]??'').join(','))].join('\n');
}
function run(argv){
  const isCsv=argv.includes('--csv'),pos=argv.filter(s=>s!=='--csv');
  if(pos.length>2)throw Error('Use [V4-directory] [optional-draft.json] [--csv]');
  const root=path.resolve(pos[0]||'.'),lib=engine(root),dir=path.join(root,'experiments');
  const files=pos[1]?[path.resolve(pos[1])]:fs.readdirSync(dir).filter(s=>s.endsWith('.json')).sort().map(f=>path.join(dir,f));
  if(!files.length)throw Error('No executable studies found.');
  const results=files.map(file=>{
    const st=fs.lstatSync(file);
    if(!st.isFile()||st.size>100000)throw Error('Only regular V4 JSON files up to 100 KB are supported.');
    const raw=fs.readFileSync(file);
    return {...evaluate(JSON.parse(raw.toString('utf8')),lib),sourceSHA256:sha(raw)};
  });
  console.log(isCsv?csv(results):JSON.stringify(results,(k,v)=>typeof v==='number'?+v.toFixed(6):v,2));
  if(results.some(r=>r.status==='REJECT'))process.exitCode=2;
}
if(require.main===module){try{run(process.argv.slice(2));}catch(e){console.error(e.message);process.exitCode=1;}}
module.exports={engine,evaluate,csv};
