'use strict';
const {pose,sub,dot,rad,bounds}=require('./geometry');
const {num,esc,pts,box,line,path,circle,label,group,surface,svg}=require('./art');
const navy='#182943',muted='#425572',violet='#5147b5',teal='#007967',gold='#ffdf87',paper='#f3f5fa',cut='#bf2649',score='#007ca7';
const bold='font-weight="bold"';
const name={base:'Book',wall:'Panel',link:'Link',drive:'Drive',vfold:'V-fold',ridge:'Ridge',plume:'Plume'};
const measure=x=>String(num(x));
const header=(x,y,s,z=4)=>label(x,y,s,z,navy,'start',bold);
const body=(x,y,s,z=3.27)=>label(x,y,s,z,muted,'start');
function wrap(text,width){
  const lines=[];let l='';
  for(const token of text.split(' ')){
    if((l+' '+token).length>width&&l){lines.push(l);l='';}
    l+=(l?' ':'')+token;
  }
  if(l)lines.push(l);return lines;
}
function paragraph(x,y,w,s,z=3.27){
  return wrap(s,Math.floor(w/z*1.68)).map((line,i)=>body(x,y+z*1.45*i,line,z)).join('');
}
function layout(m){
  // Guillotine-free shelf placement by splitting free rectangles around
  // each part. Every part reserves its own label, gap and full tab bounds.
  const sheets=[];
  const items=m.parts.map(p=>({p,w:p.box.w,h:p.box.h+(p.type==='base'?0:6)})).sort((a,b)=>b.h-a.h);
  for(const item of items){
    const {p,w,h}=item;
    if(w>253.001||h>178.001)throw Error(p.id+' does not fit an actual-size sheet.');
    let sheet,place;
    for(const s of sheets){
      const found=s.free.filter(q=>q.w>=w-1e-6&&q.h>=h-1e-6).sort((a,b)=>a.y-b.y||a.x-b.x);
      if(found.length){sheet=s;place=found[0];break;}
    }
    if(!sheet){
      place={x:0,y:0,w:253,h:178};sheet={free:[place],pieces:[]};sheets.push(sheet);
    }
    const {x,y}=place;
    sheet.pieces.push({p,x,y,w,h});
    const right=x+w+3,bottom=y+h+3;
    sheet.free=sheet.free.flatMap(q=>{
      if(q.x>=right||q.y>=bottom||q.x+q.w<=x-3||q.y+q.h<=y-3)return [q];
      return [{...q,w:x-3-q.x},{...q,h:y-3-q.y},{...q,x:right,w:q.x+q.w-right},{...q,y:bottom,h:q.y+q.h-bottom}];
    }).filter(q=>q.w>=7&&q.h>=7);
    sheet.free=sheet.free.filter((q,i,a)=>!a.some((f,j)=>i!==j&&q.x>=f.x&&q.y>=f.y&&q.x+q.w<=f.x+f.w&&q.y+q.h<=f.y+f.h&&(q.w*q.h<f.w*f.h||i>j)));
  }
  // Keep the small, easily misplaced connectors together on the last
  // sheet when the three-wall kit already needs three sheets.
  if(sheets.length===3&&m.walls.length===3&&m.walls.every(w=>w.width>=140)){
    const groups=[m.parts.slice(0,1),m.parts.slice(1,3),m.parts.slice(3)];
    const split=groups.map(parts=>layout({parts,walls:[]}));
    if(split.every(g=>g.length===1))return split.map(g=>g[0]);
  }
  return sheets.map(s=>s.pieces);
}
function mark(poly,text,tab=false){
  const b=bounds(poly),p=poly[0],q=poly[1];
  const angle=Math.atan2(q[1]-p[1],q[0]-p[0])/rad;
  const rot=angle>90?angle-180:angle<-90?angle+180:angle;
  const w=Math.hypot(p[0]-q[0],p[1]-q[1]);
  const cx=b.x+b.w/2,cy=b.y+b.h/2;
  return (tab?'':'<polygon points="'+pts(poly)+'" fill="'+gold+'" stroke="#a36e13" stroke-width=".18"/>')+
    group('translate('+cx+' '+cy+') rotate('+rot+')',label(0,.82,text,Math.min(2.48,w/Math.max(1,text.length)*1.27),tab?gold:navy,'middle',bold));
}
function printPart(m,p,id){
  let result='';
  for(const f of p.faces){
    const tab=['foot','tab','vtab'].includes(f.kind);
    result+=surface(m,p,f,id+f.id);
    for(const g of m.pads)if(f.id===g.on&&g.back&&g.owner){
      result+='<polygon points="'+pts(g.poly)+'" stroke="#142241" stroke-width=".65" fill="none"/>'+
        '<polygon points="'+pts(g.poly)+'" stroke="white" stroke-dasharray="1.3 .6" stroke-width=".38" fill="none"/>'+mark(g.poly,g.id,true);
    }
    if(tab)result+=mark(f.poly,f.id,true);
    for(const pad of m.pads)if(f.id===pad.on&&!pad.back)result+=mark(pad.poly,pad.id);
  }
  for(const v of m.wings)if(p.type==='base')result+=circle(v.x,0,.85,'#ff6576','stroke="white" stroke-width=".23"');
  for(const {a,b} of p.cuts)result+=line(...a,...b,'#ffffff',.54)+line(...a,...b,cut,.26);
  for(const {a,b} of p.folds)result+=line(...a,...b,'#ffffff',.59)+line(...a,...b,score,.35,'stroke-dasharray="2 1"');
  return result;
}
function headline(m,title,n,total,w,h){
  const x=(w-253)/2,y=(h-178)/2;
  const barX=w-x-25.4;
  return box(0,0,w,h,'white')+label(x,y-4,'FOLDSCRIPT',3.3,violet,'start',bold)+
    header(x+28,y-4,m.title,Math.min(3.4,88/(m.title.length*.79)))+
    body(x+121,y-4,title,3.1)+body(x+178,y-4,n+' / '+total,3.1)+
    label(barX-3,y-4,'25.4 mm',2.9,navy,'end')+line(barX,y-5,barX+25.4,y-5,navy,.45)+
    line(barX,y-6.5,barX,y-3.5,navy,.38)+line(barX+25.4,y-6.5,barX+25.4,y-3.5,navy,.38);
}
function sheet(m,parts,key,cutOnly=false){
  let s='';
  for(const {p,x,y,h} of parts){
    const b=p.box;
    if(!cutOnly&&p.type!=='base')s+=header(x,y+4,p.id+(b.w>27?'  /  '+name[p.type]:''),Math.min(3.15,b.w/(p.id.length*.85)));
    const outline=()=>'<g id="cut-'+p.id+'">'+p.cuts.map(({a,b})=>line(...a,...b,'#ff0000',.1)).join('')+'</g>'+
      '<g id="score-'+p.id+'">'+p.folds.map(({a,b})=>line(...a,...b,'#0000ff',.1)).join('')+'</g>';
    s+=group('translate('+(x-b.x)+' '+(y+h-b.h-b.y)+')',cutOnly?outline():printPart(m,p,key));
  }
  if(cutOnly)return s;
  return s+line(0,183,10,183,cut,.35)+body(12,184,'Cut outside',2.85)+line(44,183,54,183,score,.4,'stroke-dasharray="2 1"')+
    body(56,184,'Score only',2.85)+box(88,181,7,3,gold)+body(98,184,'Glue destination',2.85)+body(150,184,'One side  /  Actual size  /  No fit or borderless scaling',2.85);
}
function section(m,angle,x,y,w,h){
  const faces=pose(m,angle).filter(f=>!['wing','tab','vtab','foot'].includes(f.kind));
  const b=bounds(faces.flatMap(f=>f.xyz.map(([,v,z])=>[v,z])));
  const k=Math.min((w-12)/b.w,(h-13)/(b.h||1));
  const X=a=>num(x+(w-k*b.w)/2+(a[1]-b.x)*k),Y=a=>num(y+h-6-a[2]*k);
  let s=box(x,y,w,h,paper,'rx="2"');
  for(const f of faces){
    const a=f.at(f.box.x,f.box.y),b=f.at(f.box.x,f.box.y+f.box.h);
    const color=f.kind==='panel'?teal:f.kind==='leg'?cut:f.kind==='bridge'?violet:navy;
    s+=line(X(a),Y(a),X(b),Y(b),color,1.16)+circle(X(a),Y(a),1,color)+circle(X(b),Y(b),1,color);
    if(f.kind==='panel')s+=label(X(a),Y(a)-1.65,f.id,2.75,color,'middle',bold);
  }
  return s;
}
function drawPlan(m){
  let s=box(0,0,m.width,m.depth*2,'#edf4fa','stroke="#759abb" stroke-width=".5"');
  s+=line(0,m.depth,m.width,m.depth,score,.6,'stroke-dasharray="2 1"');
  for(const g of m.pads)if(['front','rear'].includes(g.on))s+=group('translate(0 '+m.depth+')',mark(g.poly,g.id));
  return s+label(m.width/2,m.depth*.34,'REAR',5,muted,'middle',bold)+label(m.width/2,m.depth*1.83,'FRONT',5,muted,'middle',bold);
}
function block(x,y,w,n,title,s){
  return circle(x+3.4,y-1.1,3.3,violet)+label(x+3.4,y,n,3,'white','middle',bold)+header(x+10,y,title,3.95)+paragraph(x+10,y+6,w-10,s,3.18);
}
function intro(m){
  const k=Math.min(108/m.width,79/(2*m.depth)),has=m.walls.length;
  let s=header(0,8,'Prepare the book',7.1)+body(0,16,m.report.parts+' pieces   /   '+m.report.folds+' folds   /   '+m.width+' × '+2*m.depth+' mm open');
  s+=block(0,30,134,1,'Check one print first','Use scissors, a ruler, a pencil, a blunt scorer and paper glue. Print the pattern sheets single-sided at 100%. The test bar must be 25.4 mm. Try ordinary paper before heavier stock.');
  s+=block(0,66,134,2,'Cut the red outlines','Pencil the part IDs on the blank backs first. Cut the outer edge only. Keep the striped tabs attached. All windows, stars and small details stay printed. The diagrams here are not cut patterns.');
  s+=block(0,102,134,3,'Score the dashed blue lines','Use a ruler and the back of a spoon. Flex each hinge both ways. Fold the book with its prints together. Reopen flat, title toward you. Leave the moving faces and spine dry.');
  s+=block(0,138,134,4,'Dry-fit before gluing',has?'Fold every long panel foot onto its own picture, print to print. Lay the pictures face down, tops toward you. Each foot crease sits at the pad edge nearest the spine. Lift them off again.':'Both V tabs must meet their own pads. Fold each ridge into a peak and check the roots on the red dots before using glue.');
  s+=group('translate('+(199-m.width*k/2)+' 2) scale('+k+')',drawPlan(m));
  s+=header(145,89,'Inside of the open book',3.8);
  if(has){
    s+=section(m,180,145,95,108,56)+body(145,157,'Section through the wall chain at 180°',3.1);
    for(const [x,c,l] of [[145,teal,'Panel'],[181,cut,'Drive'],[215,violet,'Link']])s+=line(x,164,x+6,164,c,1)+body(x+8,165,l,3.15);
  }else s+=paragraph(145,100,103,'The V-folds are driven directly by the leaves. This design has no parallel wall chain.');
  return s;
}
function chain(m){
  let s=header(0,8,'Connect the layers',7.1);
  const order=m.walls.map(w=>w.id).reverse().join(' → ');
  s+=body(0,16,'Build flat, from the nearest panel back to the spine. Keep the book open.');
  if(m.links.length){
    s+=block(0,30,126,5,'Match each link to its donor','With the donor face up, match end a to its gold patch. Bend a up against the striped face of the strip, print to print. Glue its blank back to the patch. The hinge sits on the lower patch edge.');
    s+=block(0,70,126,6,'Keep the span free','The strip extends toward the picture top over end a, blank side up. Keep b straight and dry. Let a set. Refold the foot. Turn the panel face down by tipping its top toward you.');
  }else{
    s+=block(0,30,126,5,'Prepare the single wall','There are no separate links. Fold the long foot onto the colored side of the picture, then turn the panel face down with its top toward you.');
    s+=block(0,70,126,6,'Set the hinge','Hold the folded foot over its base pad. The panel crease must align with the edge nearest the spine. Check both ends before using any adhesive.');
  }
  s+=block(0,110,126,7,'Mount each panel','Follow the order at right. Glue the blank back of the folded foot to the matching pad. Keep the picture flat, white back up. For links, attach the blank back of b to the white back of the previous panel as the donor comes down.');
  s+=block(0,151,126,8,'Press without sliding','Use the press map for each b position. Check every tab before the glue sets. Do not glue the striped spans. Let the stack dry flat.');
  s+=header(133,28,'Mounting order',4.5)+label(133,37,order,Math.min(5,120/(order.length*.77)),teal,'start',bold);
  s+=section(m,65,133,43,120,50)+body(133,99,'Partly open  /  section at 65°',3.12);
  s+=section(m,180,133,105,120,55)+body(133,166,'Flat book  /  section at 180°',3.12)+body(133,173,'Green panels  ·  red drives  ·  violet links',3.12);
  return s;
}
function contacts(m){
  const rows=[];
  for(const w of [...m.walls].reverse())rows.push([w.id+'f','Front leaf',w.x+'–'+measure(w.x+w.width),w.d+'–'+measure(w.d+w.foot),'Foot crease at '+w.d]);
  for(const l of [...m.links].reverse().concat(m.drives)){
    const d=l.type==='drive',b=m.byId[d?l.from:l.to],x=l.x+'–'+measure(l.x+l.width);
    const t=b.d+l.rise;
    rows.push([l.id+'a',d?'Rear leaf':l.from+' face',x,d?b.d+'–'+measure(b.d+l.tab):measure(m.byId[l.from].d+l.rise)+'–'+measure(m.byId[l.from].d+l.rise+l.tab),d?'Foot at '+b.d:'Hinge height '+l.rise]);
    rows.push([l.id+'b',b.id+' back',x,measure(t)+'–'+measure(t+l.tab),'Press at '+measure(t+l.tab/2)]);
  }
  for(const v of m.wings)rows.push([v.id,'Both leaves','Root at '+v.x,'On spine','Ridge '+v.ridge+' mm']);
  const pages=[];
  for(let i=0;i<rows.length;i+=18){
    let s=header(0,8,'The press map',7.1)+body(0,16,'All distances in mm. Measure x from the left edge of the trimmed book with the title nearest you.');
    s+=body(0,22,'Measure away from the spine on the indicated leaf. Panel contacts assume the panels lie face down on the front leaf.');
    const xx=[3,34,85,134,195];
    s+=box(0,28,253,8,navy);
    ['Mark','Surface','x interval','From spine','Alignment'].forEach((v,k)=>s+=label(xx[k],33.5,v,3.18,'white','start',bold));
    rows.slice(i,i+18).forEach((row,j)=>{
      const y=36+j*7.1;
      if(j%2===0)s+=box(0,y,253,7.1,paper);
      row.forEach((v,k)=>s+=label(xx[k],y+4.9,v,3.05,k===0?violet:navy,'start',k===0?bold:''));
    });
    s+=body(0,171,'Each b pad lies on a blank back. Its printed outline appears on the strip only. Mark its corners lightly in pencil before gluing.',3.05);
    pages.push(s);
  }
  return pages;
}
function finish(m){
  let s=header(0,8,'Bring the card to life',7.1);
  const w=m.walls.length,v=m.wings.length;
  if(w){
    s+=block(0,24,126,9,'Fit the rear drives last','Fold each drive foot print to print against its drive. Glue its blank back to the rear pad, hinge nearest the spine. The drive lies away from the spine, blank side up. Keep b flat and dry.');
    s+=block(0,62,126,10,'Close to make the joint','Dry-close and check b against the press map. Reopen and put glue only on the blank back of each drive end b. Close with edges aligned. Press through the cover at the listed distances. Let dry.');
  }
  if(v){
    const y=w?101:24;
    s+=block(0,y,126,w?11:5,'Raise the V-folds','Open the book flat. Pinch each long ridge into a mountain with the art outside. Put the narrow root on its red spine dot. Keep the tip above the paper. Match the ends marked “at” to the front leaf and “bt” to the rear.');
    s+=block(0,y+39,126,w?12:6,'Set the two wing tabs','Match the full tab edges to the pads. Glue only the blank backs, one at a time. Guide the ridge inside as the book closes. If a root slips, reset it before the glue sets. Let dry completely.');
    if(!w)s+=group('translate(4 106) scale(1.1)',wingDiagram(m.wings[0]));
  }else s+=paragraph(10,110,110,'Hold the rear leaf above the front. Both drives must turn freely at their crease lines. Gently start the moving row with a fingertip if it stays flat.');
  s+=header(133,24,'First paper trial',5.1);
  s+=paragraph(133,33,118,'Hold the front leaf down. Raise the rear leaf slowly. Pause at 15°, 45°, 90°, 135° and 180°. Close just as slowly. Test three cycles. Stop at the first catch. Never force a fold.');
  s+=header(133,61,'If the mechanism catches',4.15);
  s+=paragraph(133,69,118,'Nothing lifts? Check the rear attachment. A row stays flat? Look for a loose b tab. If a panel bows, align its feet and check both link spans. A twisted V usually means a shifted root or a tab across the spine.');
  s+=header(133,102,'Keep a record',4.15);
  for(const [j,t] of ['Stock and glue','Measured test bar','First catch and angle','Repair and retest'].entries())
    s+=body(133,112+j*9,t,3.05)+line(180,113+j*9,251,113+j*9,'#9ba8c1');
  s+=box(133,148,120,29,paper,'rx="2"')+paragraph(137,155,110,'The model assumes zero thickness. A hand-built trial must check friction, glue, accumulated layers and reliable closure.',3.1);
  return s;
}
function wingDiagram(v){
  const k=Math.min(75/v.ridge,28/v.ray);
  return group('translate(0 32) scale('+k+')',path('M0 0L'+v.ridge+' 0L'+(v.ray*Math.cos(v.gamma*rad))+' '+(v.ray*Math.sin(v.gamma*rad))+'Z',paper,violet)+
    line(0,0,v.ridge,0,cut,.75)+circle(0,0,1,cut)+label(v.ridge/2,-4,'Raised ridge',4,navy));
}
function baySection(m,angle,x,y,w,h){
  const a=pose(m,angle).filter(f=>['slope','front','rear','feather'].includes(f.kind));
  const b=bounds(a.flatMap(f=>f.xyz.map(([,v,z])=>[v,z])));
  const k=Math.min((w-10)/b.w,(h-13)/(b.h||1));
  const pos=v=>[num(x+(w-k*b.w)/2+(v[1]-b.x)*k),num(y+h-5-(v[2]-b.y)*k)];
  let s=box(x,y,w,h,paper,'rx="2"');
  for(const f of a){
    const n=m.byId[f.part],pen=n?(n.port==='inside'?cut:n.type==='plume'?violet:n.port?teal:'#cf7b12'):navy;
    const [l,r]=f.kind==='feather'?f.xyz.slice(0,2):[f.at(f.box.x,f.box.y),f.at(f.box.x,f.box.y+f.box.h)];
    s+=line(...pos(l),...pos(r),pen,1.02)+circle(...pos(l),.83,pen)+circle(...pos(r),.83,pen);
  }
  return s+header(x+3,y+6,angle+'°',3.1);
}
function bayGuide(m){
  const inside=n=>n.port==='inside',hasInside=m.nodes.some(inside);
  const order=m.nodes.filter(inside).concat(m.nodes.filter(n=>!inside(n)));
  const seq=order.map(n=>n.id).join(' → ');
  let a=header(0,8,'Prepare the moving folds',7)+body(0,16,m.report.parts+' pieces   /   '+m.report.folds+' folds   /   '+m.width+' × '+2*m.depth+' mm open   /   Thin paper trial');
  a+=block(0,29,135,1,'Check the print','Print one side, landscape at 100%. Measure the bar with a ruler. It must be 25.4 mm. Label the backs in pencil. Keep the title toward you and the rear leaf away from you.');
  a+=block(0,65,135,2,'Keep every striped tab','Cut red outlines with scissors. Keep the paper inside each red edge. Score blue dashes with a ruler and a blunt spoon. Flex gently both ways. Close the book print to print.');
  a+=block(0,101,135,3,'Shape the ridges','Open flat. Fold each long strip into a tent with the print outside. Its long middle fold is a mountain. Bend both striped feet out as valleys. The narrow waist, if present, reveals the inner piece.');
  a+=block(0,139,135,4,'Use the local hinge','Book means the spine. Fore and aft mean the two foot creases of the named ridge. Inside means the blank side of its peak. Each pair of matching patches straddles one of these hinges.');
  const k=Math.min(109/m.width,70/(2*m.depth));
  a+=group('translate('+(198-m.width*k/2)+' 2) scale('+k+')',drawPlan(m));
  a+=header(143,79,'Book pads viewed from above',3.9)+baySection(m,180,143,85,110,58);
  a+=paragraph(143,150,107,'Side view at full opening. Gold is a main ridge, green a carried ridge, violet a wing and red an inverted piece. A side view can hide parts at the same height.',3.14);
  let b=header(0,8,'Mount one pair at a time',7)+label(0,18,seq,Math.min(4.5,240/(seq.length*.8)),teal,'start',bold);
  b+=block(0,32,128,5,hasInside?'Fit the inside parts first':'Start with a dry fit',hasInside?
    'Hollow white patches are on the opposite face. Hold the flat sheet to light and trace them onto the blank back. With that back up, fit the red parts in the press map first, projecting into the tent.':
    'Hold the base flat. Stand a tent between its two matching gold patches. Each foot crease sits on the edge of its patch nearer the hinge. Test both sides before gluing.');
  b+=block(0,72,128,6,'Attach the carrier','Keep the left ends aligned with the left ends of the patches. Put a thin film of paper glue on the blank back of tab a. Press on its patch, then match b. Keep glue away from the creases.');
  b+=block(0,112,128,7,'Add each passenger','Let each joint set. Hold the carrier open as shown. Follow the order above. Suffix f means the slope by foot a and r the slope by foot b. Press both ends of each tab and its middle.');
  b+=block(0,151,128,8,'Nest the folds','Ease the card shut slowly. Guide the raised peaks between the leaves. Pause at the first catch and check for a shifted tab.');
  if(m.nodes.some(n=>n.type==='plume')){
    b+=header(135,32,'How to fit a plume',4.65)+paragraph(135,40,115,'Pinch its straight central ridge into a mountain, decoration outside. The sharp point where the two tab lines would meet is the root. Set it on the local hinge at x from the press map. The rounded end points up into the gap.');
    b+=paragraph(135,71,115,'Fold the two tabs outward. Match at and bt to their labels. Each long tab fold faces the root line on its own patch. Press only the blank backs to the pads. Keep the ridge and root free.');
  }else{
    b+=header(135,32,'When a panel resists',4.65)+paragraph(135,40,115,'Look along the hinge from one end. Check that the long edge of each foot lies along the matching patch. If the centre bows, lift the loose end before the glue sets and realign the crease.');
    b+=paragraph(135,70,115,'Check the paper layers as you close. If a peak folds the wrong way, ease it into its intended gap. A folded corner should never need pressure to clear another piece.');
  }
  b+=baySection(m,52,135,97,55,47)+baySection(m,130,194,97,56,47);
  b+=header(135,153,'Check the motion',3.9)+paragraph(135,160,115,'Test 15°, 45°, 90°, 135° and 180°, then reverse. Try three cycles. Check glue, friction and layer thickness by hand. These are ideal simulations.');
  const map=[];
  for(let first=0;first<order.length;first+=10){
    let s=header(0,8,'Tab centres and hinges',7)+body(0,17,'All distances in mm. For x, use the left edge of the book. On a loose ridge subtract its listed left x. Keep left ends aligned.');
    s+=body(0,24,'Measure t on the named face away from the local hinge. Each x, t pair locates the middle of the striped tab. Follow the printed angles.');
    const xx=[3,23,58,98,161,225];
    s+=box(0,30,253,9,navy);
    ['Part','Local hinge','Root or left x','First tab → face    x, t','Second tab → face    x, t','Glue on'].forEach((t,i)=>s+=label(xx[i],36,t,3.13,'white','start',bold));
    order.slice(first,first+10).forEach((n,i)=>{
      const y=39+i*10;
      if(!(i%2))s+=box(0,y,253,10,paper);
      const pads=m.pads.filter(p=>p.owner===n.id);
      const describe=g=>g.id+' → '+g.on+'   '+g.center.map(v=>+v.toFixed(1)).join(', ');
      [n.id,n.mount,(n.type==='ridge'?'Left ':'Root ')+n.x,...pads.map(describe),inside(n)?'Back':'Print'].forEach((t,j)=>s+=label(xx[j],y+6.3,t,3.12,inside(n)?cut:j?navy:violet,'start',j?'':bold));
    });
    s+=body(0,146,'For an inside part use the same left reference edge after turning the sheet over. Hold the paper to light to verify all four corners.');
    s+=header(0,157,'Paper trial record',4.1);
    for(const [x,text] of [[0,'Stock and glue'],[68,'Bar length'],[125,'First catch and angle'],[197,'Fix and retest']])s+=body(x,165,text,3.05)+line(x,175,x+51,175,'#9ba8c1');
    map.push(s);
  }
  return [a,b,...map];
}
function pages(m,format='Letter'){
  if(!['A4','Letter'].includes(format))throw Error('Use A4 or Letter.');
  const [w,h]=format==='A4'?[297,210]:[279.4,215.9];
  const cuts=layout(m),sheets=cuts.map((s,i)=>['Pattern '+(i+1),sheet(m,s,'p'+i)]);
  const guides=m.nodes.length?bayGuide(m):[intro(m),...(m.walls.length?[chain(m)]:[]),...contacts(m),finish(m)];
  const all=sheets.concat(guides.map((s,i)=>['Assembly '+(i+1),s]));
  return all.map(([title,s],i)=>({title,svg:svg(w,h,0,0,headline(m,title,i+1,all.length,w,h)+
    group('translate('+((w-253)/2)+' '+((h-178)/2)+')',s))}));
}
function paths(m,index,format='Letter'){
  const [w,h]=format==='A4'?[297,210]:[279.4,215.9];
  const parts=layout(m)[index];
  if(!parts)throw Error('Select a pattern page.');
  return svg(w,h,0,0,group('translate('+((w-253)/2)+' '+((h-178)/2)+')',sheet(m,parts,'',true)));
}
module.exports={layout,pages,printPart,paths};
