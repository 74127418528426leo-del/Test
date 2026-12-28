'use strict';
const {profile,minHeight,build,pose,sub,dot,length,rad,state}=require('./geometry');
const coupled=require('./coupled');
const styles=['sky','coast','fleet','ridge','grove','town','chapel','arch'];
const themes=['harbor','alpine','city','chapel'];
const colors=['midnight','dawn','jade','violet'];
const commands={
  foldscript:['version'],card:['title','width','depth'],ink:['theme','color'],caption:['text'],
  ridge:['id','mount','x','width','a','b','reach'],
  plume:['id','mount','x','direction','alpha','beta','lambda','ray','ridge'],
  wall:['id','x','width','d','height','style'],drive:['id','from','rise','tab','x','width'],
  link:['id','from','to','rise','span','tab','x','width'],
  outline:['wall','x,height …'],vfold:['id','x','direction','ray','ridge','alpha','gamma','tab'],motion:['seconds']
};
const ranges={version:[1,1],width:[8,253],depth:[50,89],height:[16,79],d:[5,70],x:[0,253],
  a:[7,52],b:[7,52],reach:[23,86],beta:[12,40],lambda:[50,89],tab:[4,8],span:[7,72],rise:[7,75],ray:[16,60],ridge:[19,78],alpha:[12,40],gamma:[40,77],seconds:[4,40]};
function need(ok,msg,o={}){
  if(!ok)throw Error((o.line?'Line '+o.line+' · ':'')+(o.id?o.id+' · ':'')+msg);
}
function parse(src){
  need(typeof src==='string'&&src.length<12000,'Supply a .fold file smaller than 12,000 characters.');
  const m={nodes:[],walls:[],drives:[],links:[],wings:[],byId:Object.create(null),src,ops:[]};
  const fields=new Set();
  src.split(/\r?\n/).forEach((raw,i)=>{
    const o={line:i+1},tokens=[];
    let s=raw.trim();
    while(s&&!s.startsWith('#')){
      const match=s.match(/^(?:"([^"\x00-\x1f]*)"|([^\s"#]+))(?=\s|$)/);
      need(match,'Check quotes and spaces.',o);
      tokens.push(match[1]??match[2]);s=s.slice(match[0].length).trim();
    }
    if(!tokens.length)return;
    const type=tokens.shift();
    need(Object.hasOwn(commands,type),'Unknown instruction “'+type+'”.',o);
    need(fields.has('foldscript')||type==='foldscript','Begin with foldscript 1.',o);
    o.type=type;
    const spec=commands[type];
    if(type==='outline'){
      need(tokens.length>=3&&tokens.length<=81,'Supply a wall and 2–80 outline points.',o);
      o.wall=tokens.shift();
      o.points=tokens.map(v=>{
        need(/^\d{1,3}(\.\d{1,2})?,\d{1,3}(\.\d{1,2})?$/.test(v),'Use local x,height coordinates in mm.',o);
        return v.split(',').map(Number);
      });
      m.ops.push(o);return;
    }
    need(tokens.length===spec.length,'Use '+type+' '+spec.join(' '),o);
    spec.forEach((name,index)=>{
      const v=tokens[index];
      if(Object.hasOwn(ranges,name)){
        const [lo,hi]=ranges[name];
        need(/^\d{1,3}(\.\d{1,2})?$/.test(v)&&+v>=lo&&+v<=hi,name+' must be '+lo+'–'+hi+' (up to two decimals).',o);
        o[name]=+v;
      } else o[name]=v;
    });
    if(spec.includes('id')){
      need(/^[A-Z][A-Z0-9]{0,2}$/.test(o.id),'Use 1–3 uppercase letters or digits starting with a letter.',o);
      need(!m.byId[o.id],'Duplicate part ID.',o);
      m.byId[o.id]=o;
      if(type==='ridge'||type==='plume'){
        m.nodes.push(o);
      }else if(type==='wall'){
        need(styles.includes(o.style),'Choose '+styles.join(', ')+'.',o);
        o.foot=6;
        o.top=profile(o.style).map(([t,h])=>[o.x+t*o.width,o.height*h]);
        m.walls.push(o);
      }else if(type==='vfold'){
        need(['right','left'].includes(o.direction),'Use left or right.',o);
        o.sign=o.direction==='right'?1:-1;m.wings.push(o);
      }else m[type+'s'].push(o);
    }else{
      need(!fields.has(type),'Duplicate '+type+'.',o);fields.add(type);
      for(const k of spec)m[k]=o[k];
    }
    m.ops.push(o);
  });
  for(const key of ['foldscript','card','ink','caption','motion'])need(fields.has(key),'Missing '+key+' instruction.');
  need(m.width>=95,'Base must be at least 95 mm wide.');
  need(m.title.trim()&&m.title.length<=32&&m.text.length<=52,'Use 1–32 title characters and up to 52 for the caption.');
  need(themes.includes(m.theme)&&colors.includes(m.color),'Use ink {'+themes.join('|')+'} {'+colors.join('|')+'}.');
  need(m.nodes.length+m.walls.length+m.wings.length>0,'Add a driven wall, a V-fold or a mounted ridge.');
  if(m.nodes.length)need(!m.walls.length&&!m.wings.length&&!m.links.length&&!m.drives.length,'Use ridge and plume together on their own card.');
  need(m.ops.length<=40,'Limit the program to 40 statements.');
  for(const op of m.ops.filter(o=>o.type==='outline')){
    const w=m.byId[op.wall];
    need(w?.type==='wall'&&!w.custom,'Outline must name one existing wall only once.',op);
    const pts=op.points;
    need(pts[0][0]===0&&pts.at(-1)[0]===w.width,'Begin at x 0 and end at the panel width.',op);
    need(pts.every(([x,h],i)=>h>=3&&(!i||x-pts[i-1][0]>=.4999)),'Keep heights ≥ 3 mm and increase x by at least 0.5 mm.',op);
    need(Math.max(...pts.map(p=>p[1]))===w.height,'Highest point must equal the wall height.',op);
    w.top=pts.map(([x,h])=>[w.x+x,h]);w.custom=true;
  }
  m.walls.sort((a,b)=>a.d-b.d);
  return m;
}
// Disjoint spine intervals plus a single ordered chain allow a stronger
// collision check than sampling arbitrary meshes only at discrete frames.
function constraints(m){
  const {walls,links,drives,wings,depth,width}=m;
  const first=walls[0],zones=[],strips=[],clearance=2;
  if(first)need(drives.length,'A wall needs at least one rear drive.',first);
  for(const w of walls){
    need(w.width>=40&&w.x>=clearance&&w.x+w.width<=width-clearance,'Panel outside base or narrower than 40 mm.',w);
    need(w.d+w.height<=depth-clearance,'Panel crosses the closed edge. Reduce height or foot offset.',w);
    if(w!==first){
      const prev=walls[walls.indexOf(w)-1];
      need(w.d-prev.d>=w.foot+2,'Foot collision. Separate wall folds by at least 8 mm.',w);
    }
  }
  if(first)zones.push([Math.min(...walls.map(w=>w.x)),Math.max(...walls.map(w=>w.x+w.width)),first]);
  function contact(l,w,low,high){
    need(l.x>=w.x+1&&l.x+l.width<=w.x+w.width-1&&low>=1&&minHeight(w,l.x,l.width)>=high+.5,
      'Glue tab misses solid stock on '+w.id+'. Move inward or lower the hinge.',l);
  }
  for(const l of drives){
    need(first&&l.from===first.id,'Drive must attach to the first wall.',l);
    need(l.rise>=first.d+3&&l.rise===drives[0].rise,'Drive unreachable or inconsistent. Use one rise larger than the first offset by at least 3 mm.',l);
    contact(l,first,l.rise,l.rise+l.tab);
    strips.push([l.x,l.x+l.width,'rear',l]);
  }
  for(const l of links){
    const a=m.byId[l.from],b=m.byId[l.to];
    need(a?.type==='wall'&&b?.type==='wall','Unknown wall endpoint.',l);
    need(walls.indexOf(b)===walls.indexOf(a)+1,'Link only consecutive walls toward the reader.',l);
    need(Math.abs(b.d-a.d-l.span)<1e-7,'Link span must equal the foot gap of '+Number((b.d-a.d).toFixed(2))+' mm.',l);
    need(l.rise-l.tab>=a.foot+.5,'Tab catches the folded foot. Raise the link.',l);
    contact(l,a,l.rise,l.rise+l.tab);contact(l,b,l.rise,l.rise+l.tab);
    strips.push([l.x,l.x+l.width,l.from,l]);
  }
  for(const w of walls.slice(1))need(links.some(l=>l.to===w.id),'Disconnected wall. Link from the preceding row.',w);
  for(const [i,[x,y,lane,l]] of strips.entries())for(const [u,v,other] of strips.slice(0,i)){
    if(lane===other)need(x>=v+1||u>=y+1,'Strips in one bay overlap. Separate by 1 mm.',l);
  }
  for(const v of wings){
    need(v.alpha+v.gamma<=89&&v.gamma>=v.alpha+8,'Use γ ≥ α + 8° and α + γ ≤ 89°.',v);
    const a=v.alpha*rad,g=v.gamma*rad;
    const near=4*Math.cos(a)-v.tab*Math.sin(a);
    const far=Math.max(v.ray*Math.cos(a),v.ridge*Math.cos(g)/Math.cos(a));
    need(Math.max(v.ridge,v.ray+v.tab)<=depth-clearance,'V-fold exceeds closed leaf.',v);
    const range=[v.x+v.sign*Math.min(0,near),v.x+v.sign*far].sort((u,v)=>u-v);
    need(range[0]>=1&&range[1]<=width-1,'V-fold leaves the base.',v);
    zones.push([...range,v]);
  }
  zones.sort((a,b)=>a[0]-b[0]);
  for(let i=1;i<zones.length;i++)need(zones[i][0]-zones[i-1][1]>=1,'Swept collision with '+zones[i-1][2].id+'. Move the root or narrow the wall.',zones[i][2]);
  return zones;
}
const distance=(a,b)=>length(sub(a,b));

function inspect(m,steps=180){
  need(Number.isInteger(steps)&&steps>0&&steps<=3600,'Invalid sweep resolution.');
  let residual=0,margin=m.depth,peak=0,poses=0;
  const observe=v=>{residual=Math.max(residual,Math.abs(v));};
  for(let i=0;i<=steps;i++){
    const deg=180*i/steps,solved=pose(m,deg),by=Object.fromEntries(solved.map(f=>[f.id,f]));
    const t=deg*rad,s=Math.sin(t),c=Math.cos(t);poses++;
    if(m.nodes.length&&i)coupled.intersections(m,solved,deg);
    for(const f of solved){
      observe(length(f.u)-1);observe(length(f.v)-1);observe(dot(f.u,f.v));
      for(const [x,y,z] of f.xyz){
        need(x>=-1e-7&&x<=m.width+1e-7&&z>=-1e-7&&y*s-z*c>=-1e-7,'Surface crosses a leaf at '+deg+'°.',f);
        if(f.part!=='BASE'){
          if(!i&&m.nodes.length)need(y>=-1e-7,'Closes beyond spine.',f);
          if(!i)margin=Math.min(margin,m.depth-y);
          if(i===steps)peak=Math.max(peak,z);
        }
      }
    }
    for(const p of m.parts)for(const fold of p.folds){
      const [a,b]=fold.panels.map(k=>by[k]);
      for(const uv of [fold.a,fold.b])observe(distance(a.at(...uv),b.at(...uv)));
    }
    for(const pad of m.pads){
      const a=by[pad.on],b=by[pad.id],target=pad.poly.map(pt=>a.at(...pt));
      for(const v of b.xyz)observe(Math.min(...target.map(u=>distance(u,v))));
    }
    // Check that moving spans remain in their respective bays. The
    // coordinate perpendicular to a wall increases with foot offset.
    if(i){
      const {N}=state(m,deg),lane=([,y,z])=>y*N[2]-z*N[1];
      for(const link of m.links){
        const w=m.byId[link.from],next=m.byId[link.to];
        for(const v of by[link.id].xyz)need(lane(v)>=w.d*N[2]-1e-7&&lane(v)<=next.d*N[2]+1e-7,'Link exits its bay.',link);
      }
      for(const leg of m.drives)for(const v of by[leg.id].xyz)
        need(lane(v)<=m.walls[0].d*N[2]+1e-7,'Drive penetrates wall.',leg);
    }
  }
  need(residual<1e-7,'A hinge or glue pad moved by '+residual+' mm.');
  need(margin>=2-1e-7,'Insufficient folded margin.');
  return {poses,residual,margin,peak,parts:m.parts.length,faces:m.faces.length,
    folds:m.parts.reduce((n,p)=>n+p.folds.length,0),pads:m.pads.length,physicalTrial:'pending'};
}
function compile(source,steps=180){
  const m=parse(source);m.zones=constraints(m);build(m);
  if(m.nodes.length)coupled.attach(m);
  need(new Set(m.faces.map(f=>f.id)).size===m.faces.length,'Conflicting face names.');
  m.report=inspect(m,steps);
  return m;
}
module.exports={commands,themes,colors,styles,parse,constraints,inspect,compile};
