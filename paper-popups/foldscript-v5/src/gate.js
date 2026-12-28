'use strict';
const {check,pose,vertices,pairs,intersects,sub,len,dot,advance,degree}=require('./model');
const eps=1e-7;
const within=(v,a,b,k)=>check(Number.isFinite(v)&&v>=a-eps&&v<=b+eps,'Invalid '+k);
const exact=(p,keys)=>check(p&&Object.getPrototypeOf(p)===Object.prototype&&JSON.stringify(Object.keys(p).sort())===JSON.stringify(keys.split(' ').sort()),'Unexpected or missing fields');
function outline(p){
  const edge=p.out.slice(0,p.out.length/2);
  check(edge.length>=2&&edge.length<=32&&edge.length*2===p.out.length,'Contour size');
  let y=-1;
  for(let i=0;i<edge.length;i++){
    let a=edge[i],b=p.out.at(-1-i);
    check(Array.isArray(a)&&a.length===2&&Array.isArray(b)&&b.length===2,'Contour coordinate');
    within(a[0],0,(p.w-4)/2,'contour width '+p.id);within(a[1],y,p.L,'contour station '+p.id);
    check(b[0]===p.w-a[0]&&b[1]===a[1],'Contour symmetry');
    if(i&&a[1]===y)check(i>1&&i<edge.length-1&&edge[i-2][1]!==y&&a[0]!==edge[i-1][0],'Backtracking edge');
    y=a[1];
  }
  check(edge[0][0]===(p.w-p.foot)/2&&edge[0][1]===0&&y===p.L,'Foot or ridge extent');
  return edge;
}
function lands(p,x,w,a,b){
  // A full-width support rectangle, including every silhouette break.
  const edge=outline(p);
  if(a<0||b>p.L)return false;
  for(let i=1;i<edge.length;i++){
    const [x1,y1]=edge[i-1],[x2,y2]=edge[i];if(y1>b||y2<a)continue;
    for(const y of [Math.max(y1,a),Math.min(y2,b)]){
      const cut=y2===y1?Math.max(x1,x2):x1+(x2-x1)*(y-y1)/(y2-y1);
      if(x<p.x+cut-eps||x+w>p.x+p.w-cut+eps)return false;
    }
  }return true;
}
function validate(s){
  exact(s,'format id title width depth start gap cover paper mount pad parts');
  check(s.format==='foldscript/5'&&/^[a-z][a-z0-9-]{1,48}$/.test(s.id)&&typeof s.id==='string','Format or id');
  check(typeof s.title==='string'&&/^[a-zA-Z0-9 ,.-]{3,62}$/.test(s.title),'Title');
  for(const [k,a,b] of [['width',40,480],['depth',70,175],['start',2.5,4],['gap',3.5,4.1],['cover',.3,.55],['paper',.15,.24],['mount',.38,.55],['pad',4,5]])within(s[k],a,b,k);
  check(s.gap+2*s.cover<=5+eps,'5 mm outside thickness budget exceeded');
  check(Array.isArray(s.parts)&&s.parts.length>0&&s.parts.length<=130,'Panel count');
  const ids=new Map(),layers=new Map(),zones=[];
  for(const p of s.parts){
    exact(p,'id parent x w L q kind palette foot out');
    check(typeof p.id==='string'&&/^[A-Z][A-Z0-9]{0,5}$/.test(p.id)&&!ids.has(p.id),'Duplicate or invalid id');
    check(p.parent===null||ids.has(p.parent),'Disconnected foot '+p.id);
    check(['gate','tower','wall','spire','grove','crown','bloom','fruit'].includes(p.kind),'Unknown silhouette');
    check(Number.isInteger(p.palette)&&p.palette>=0&&p.palette<15,'Print palette');
    within(p.L,16,115,'arm');within(p.w,8,110,'width');within(p.foot,5,p.w,'foot');
    within(p.x,3,s.width-3-p.w,'side margin '+p.id);within(p.q,5,150,'attachment');
    outline(p);
    const x=p.x+(p.w-p.foot)/2;
    check(lands(p,x,p.foot,0,3),'Foot tape exceeds part '+p.id);
    if(p.parent){
      check(lands(ids.get(p.parent),x,p.foot,p.q-s.pad,p.q),'Foot misses stock '+p.id);
    }else check(p.q-s.pad>=s.start+4&&p.q<s.start+s.depth,'Foot on spine or off page');
    for(const z of zones)if(z.parent===p.parent&&x<z.x+z.w&&x+p.foot>z.x&&Math.abs(p.q-z.q)<s.pad)throw Error('Tape overlap');
    zones.push({x,w:p.foot,q:p.q,parent:p.parent});
    ids.set(p.id,p);layers.set(p.id,1+(layers.get(p.parent)||0));
  }
  return Math.max(...layers.values());
}
function closed(s,f){
  let margin=1e4,zmin=1e4,zmax=-1e4,tilt=0;
  for(const b of f.plates.filter(b=>b.role==='wall'||b.role==='pad')){
    margin=Math.min(margin,b.x,s.width-b.x-b.w);
    if(b.role==='wall')tilt=Math.max(tilt,Math.asin(Math.abs(b.u[1]))/degree);
    for(const [y,z] of vertices(b)){
      margin=Math.min(margin,y-s.start,s.depth+s.start-y);zmin=Math.min(zmin,z);zmax=Math.max(zmax,z);
    }
  }
  check(zmin>=-eps&&zmax<=s.gap+eps,'Exposed above or below closed covers');
  check(margin>=2-eps,'Less than 2 mm closed edge margin');
  check(tilt<=2.5,'Excessive plate tilt at closure');
  return {outsideThickness:s.gap+2*s.cover,minEdgeMargin:margin,minZ:zmin,maxZ:zmax,maxTilt:tilt};
}
function inspect(s,{quick=false}={}){
  const depth=validate(s),first=pose(s,0),checks=pairs(first.plates);
  const shut=closed(s,first);
  const angles=quick?Array.from({length:91},(_,i)=>i*2):
    [...Array.from({length:721},(_,i)=>i/4),...Array.from({length:36},(_,i)=>2.625+i*5),.001,.01,.05,.1,179.9,179.95,179.99,179.999].sort((a,b)=>a-b);
  let spineMargin=1e6,maxError=0,reverse=0,minSpan=1e5,maxTip=0,minRise=1e5,maxJump=0;
  const before=[],min=Array(s.parts.length).fill(Infinity),max=min.map(()=>-Infinity);
  for(const t of angles){
    const f=pose(s,t);
    for(const b of f.plates){
      const d=sub(f.o,b.center);
      const du=Math.max(0,Math.abs(dot(d,b.u))-b.h[0]),dn=Math.max(0,Math.abs(dot(d,b.n))-b.h[1]);
      spineMargin=Math.min(spineMargin,Math.sqrt(du*du+dn*dn)-s.gap/2);
    }
    for(const [a,b] of checks)if(intersects(f.plates[a],f.plates[b]))throw Error('Overlap at '+t+' degrees, '+f.plates[a].id+' / '+f.plates[b].id);
    for(const [i,p] of s.parts.entries()){
      const {tip,feet,span,h}=f.joints[p.id];
      for(const a of feet)maxError=Math.max(maxError,Math.abs(len(sub(a,tip))-p.L));
      minSpan=Math.min(minSpan,span);minRise=Math.min(minRise,h);
      maxTip=Math.max(maxTip,tip[1]);min[i]=Math.min(min[i],tip[1]);max[i]=Math.max(max[i],tip[1]);
      // Symmetric construction has an independent bisector solution.
      const along=dot(sub(feet[0],f.o),f.bis);
      maxError=Math.max(maxError,len(sub(tip,advance(f.o,f.bis,along+h))));
      if(before[i])maxJump=Math.max(maxJump,len(sub(tip,before[i])));
      before[i]=tip;
    }
  }
  check(spineMargin>.1,'Spine interference');
  check(maxError<1e-7&&minSpan>.2&&minRise>1&&maxJump<(quick?10:2),'Branch, continuity or length failure');
  if(!quick)for(let j=720;j>=0;j--){
    const f=pose(s,j/4);
    for(const p of s.parts){
      const {feet,tip}=f.joints[p.id],p0=sub(feet[0],f.o);
      // Re-evaluate via projection onto the symmetry line, not the forward root.
      const a=dot(p0,f.bis),b=Math.sqrt(p.L*p.L-dot(p0,p0)+a*a);
      reverse=Math.max(reverse,len(sub(tip,advance(f.o,f.bis,a+b))));
    }
  }
  check(reverse<1e-7,'Reverse reconstruction mismatch');
  return {status:'numerical screen only',physicalTrial:false,certified:false,foldedStrips:s.parts.length,panels:s.parts.length*2,
    roots:s.parts.filter(p=>p.parent===null).length,stages:depth,plates:first.plates.length,screenedPairsPerPose:checks.length,
    angles:angles.length,reversePoses:quick?0:721,overlaps:0,spineMargin,closure:shut,minHingeSeparation:minSpan,minCircleAltitude:minRise,
    worstResidual:maxError,reverseMismatch:reverse,peakRidgeHeight:maxTip,minimumRidgeTravel:Math.min(...max.map((v,i)=>v-min[i])),maxJump};
}
module.exports={validate,closed,inspect,lands};
