'use strict';
const {compile,inspect,commands,colors,styles}=require('./compiler');
const {textures,render,motion}=require('./render');
const {esc,palette}=require('./art');
const {design}=require('./designer');
const {pages,layout,paths}=require('./print');
const $=id=>document.getElementById(id),all=sel=>[...document.querySelectorAll(sel)];
const shapes={
  folder:'M3 7V5h7l2 3h9v11H3ZM3 10h18',
  undo:'M9 5 3 11l6 6M3 11h11q7 0 7 8',
  download:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  printer:'M6 8V3h12v5M6 17H3V8h18v9h-3M6 13h12v8H6Zm11-2h1',
  cube:'M12 2 3 7v10l9 5 9-5V7ZM3 7l9 5 9-5M12 12v10',
  link:'M10 13a5 5 0 0 0 7.4.5l3-3a5 5 0 0 0-7-7l-1.8 1.8M14 11a5 5 0 0 0-7.4-.5l-3 3a5 5 0 0 0 7 7l1.8-1.8',
  reset:'M3 11a9 9 0 1 1 2 7M3 4v7h7',
  expand:'M3 9V3h6M15 3h6v6M21 15v6h-6M9 21H3v-6',
  minus:'M5 12h14',plus:'M5 12h14M12 5v14',play:'M7 4v16l13-8Z',pause:'M6 5h4v14H6Zm8 0h4v14h-4Z',
  orbit:'M18 16c7-2 6-9-6-9S-3 16 11 16m-3-3 3 3-3 3M12 3v2m0 14v2',
  layers:'M2 7 12 2l10 5-10 5ZM2 12l10 5 10-5M2 17l10 5 10-5',
  code:'M7 7l-5 5 5 5m10-10 5 5-5 5M14 4l-4 16',
  check:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M8 12l3 3 5-6',
  edit:'M5 15 17 3l4 4L9 19l-6 2ZM14 6l4 4',
  spark:'M10 3Q10 12 2 13Q10 14 10 22Q11 14 19 13Q11 12 10 3ZM19 2v6M16 5h6',
  x:'M5 5l14 14M19 5 5 19'
};
function icon(name){return '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="'+shapes[name]+'"/></svg>';}
all('[data-icon]').forEach(el=>el.insertAdjacentHTML('afterbegin',icon(el.dataset.icon)));
const cv=$('model'),ctx=cv.getContext('2d');
const cams={studio:[-17,29],front:[0,12],rear:[180,27],side:[87,8],top:[0,89.8],under:[-147,-34]};
let m,tex,rev=0,undo=[],yaw=-17,pitch=29,angle=180,zoom=1,playing=false,phase=.5,inspectMode=false;
let toastId,frameId,queued,busy=false,dirty=false;
const storage='foldscript.studio.1';
const titleCase=s=>s[0].toUpperCase()+s.slice(1);
function toast(s){
  clearTimeout(toastId);$('toast').hidden=false;$('toast').textContent=s;
  toastId=setTimeout(()=>$('toast').hidden=true,3700);
}
function tab(id){
  for(const b of all('[data-tab]')){
    const active=b.dataset.tab===id;
    $(b.dataset.tab).hidden=!active;b.classList.toggle('active',active);b.setAttribute('aria-pressed',active);
  }
  $('right').scrollTop=0;
}
for(const b of all('[data-tab]'))b.onclick=()=>tab(b.dataset.tab);
$('detail').onclick=()=>tab('checks');
function dialog(title,html,cls=''){
  $('modal').className=cls;$('heading').textContent=title;$('content').innerHTML=html;
  if(!$('modal').open)$('modal').showModal();
  $('modal').scrollTop=0;
}
$('close').onclick=()=>$('modal').close();
function download(blob,name){
  const url=URL.createObjectURL(blob),a=document.createElement('a');
  a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
}
function slug(){return m.title.replace(/[^a-zA-Z0-9_-]+/g,'-').replace(/^-|-$/g,'')||'FoldScript';}
function saveText(text,ext,type='text/plain'){download(new Blob([text],{type}),slug()+ext);}
async function decode(svg,width,height){
  const url=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}));
  try{
    const img=new Image();img.src=url;await img.decode();
    const c=document.createElement('canvas');c.width=width;c.height=height;
    const g=c.getContext('2d');g.drawImage(img,0,0,width,height);
    const r=g.getImageData(0,0,width,height);c.width=1;c.height=1;return r;
  }finally{URL.revokeObjectURL(url);}
}
function draw(fast=false){
  if(!tex)return;
  const rect=$('stage').getBoundingClientRect();
  const scale=Math.min(fast?1:2,Math.sqrt((fast?345000:2400000)/Math.max(1,rect.width*rect.height)));
  const w=Math.max(1,Math.round(rect.width*scale)),h=Math.max(1,Math.round(rect.height*scale));
  if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h;}
  const pic=render(m,tex,w,h,{angle,yaw,pitch,zoom,quality:!fast,inspect:inspectMode});
  ctx.putImageData(new ImageData(pic.data,w,h),0,0);
  $('angle').value=angle;$('angle').style.setProperty('--level',angle/1.8+'%');
  $('deg').textContent=String(Math.round(angle*10)/10)+'°';
  $('percent').textContent=Math.round(zoom*100)+'%';
}
function queue(fast=false){
  cancelAnimationFrame(queued);queued=requestAnimationFrame(()=>draw(fast));
}
new ResizeObserver(()=>queue()).observe($('stage'));
function stop(){
  playing=false;cancelAnimationFrame(frameId);$('play').innerHTML=icon('play');
  $('play').setAttribute('aria-label','Play opening and closing');queue();
}
$('play').onclick=()=>{
  if(!tex)return;
  if(playing){stop();return;}
  playing=true;
  if(angle>=179.99)phase=.61;
  $('play').innerHTML=icon('pause');$('play').setAttribute('aria-label','Pause animation');
  let last=performance.now();
  function tick(time){
    if(!playing)return;
    phase=(phase+Math.min(.1,(time-last)/1000)*Number($('speed').value)/m.seconds)%1;
    last=time;angle=motion(phase);draw(true);frameId=requestAnimationFrame(tick);
  }
  frameId=requestAnimationFrame(tick);
};
$('angle').oninput=()=>{
  stop();angle=+$('angle').value;phase=.39*Math.acos(1-angle/90)/Math.PI;queue(true);
};
$('angle').onchange=()=>queue();
function zoomTo(value){zoom=Math.max(.5,Math.min(3,value));queue();}
$('minus').onclick=()=>zoomTo(zoom-.15);$('plus').onclick=()=>zoomTo(zoom+.15);$('percent').onclick=()=>zoomTo(1);
$('view').onchange=()=>{[yaw,pitch]=cams[$('view').value];zoomTo(1);};
$('reset').onclick=()=>{$('view').value='studio';$('view').onchange();};
$('inspect').onclick=()=>{
  inspectMode=!inspectMode;$('inspect').setAttribute('aria-pressed',inspectMode);
  $('hint').innerHTML=inspectMode?'Orange shows links and tabs':icon('orbit')+'Drag to orbit';queue();
};
$('expand').onclick=()=>{
  const yes=$('viewport').classList.toggle('full');
  $('expand').setAttribute('aria-pressed',yes);$('expand').setAttribute('aria-label',yes?'Exit expanded viewer':'Expand viewer');
  document.body.style.overflow=yes?'hidden':'';
};
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'&&!$('modal').open&&$('viewport').classList.contains('full'))$('expand').click();
});
function orbit(x,y,fast){
  yaw+=x;pitch=Math.max(-89,Math.min(89,pitch+y));$('view').value='free';queue(fast);
}
cv.onkeydown=e=>{
  const xy={ArrowLeft:[-6,0],ArrowRight:[6,0],ArrowUp:[0,5],ArrowDown:[0,-5]}[e.key];
  if(xy){e.preventDefault();orbit(...xy,false);}
};
let fingers=new Map();
function gap(){const [a,b]=[...fingers.values()];return Math.hypot(a.x-b.x,a.y-b.y);}
cv.onpointerdown=e=>{cv.setPointerCapture(e.pointerId);fingers.set(e.pointerId,{x:e.clientX,y:e.clientY});};
cv.onpointermove=e=>{
  const old=fingers.get(e.pointerId);if(!old)return;
  const d=fingers.size===2?gap():0;
  const x=e.clientX,y=e.clientY;fingers.set(e.pointerId,{x,y});
  if(fingers.size===1)orbit((old.x-x)*.52,(y-old.y)*.47,true);
  else if(d>2)zoomTo(zoom*gap()/d);
};
cv.onlostpointercapture=cv.onpointerup=cv.onpointercancel=e=>{fingers.delete(e.pointerId);queue();};
cv.addEventListener('wheel',e=>{e.preventDefault();zoomTo(zoom*Math.exp(-e.deltaY*.001));},{passive:false});
function updateReport(){
  const r=m.report;
  $('result').textContent=r.poses+' positions checked from 0° to 180°. Closing follows the same path in reverse.';
  const metrics=[['Hinge and pad alignment','Passed'],['Connected mechanisms','Passed'],[m.nodes.length?'Sampled collisions':'Swept regions','Passed'],['Worst joint error',r.residual.toExponential(1)+' mm'],['Folded edge margin',r.margin.toFixed(1)+' mm'],['Peak height at 180°',r.peak.toFixed(1)+' mm'],['Glue contacts',r.pads],['Pattern sheets',layout(m).length]];
  const show=rows=>rows.map(([k,v])=>'<div class="metric spread"><span>'+esc(k)+'</span><b>'+esc(v)+'</b></div>').join('');
  $('metrics').innerHTML=show(metrics);
  $('graph').innerHTML=show([...m.nodes.map(n=>[n.id+' · '+n.type+' on '+n.mount,(n.reach||n.ridge)+' mm']),...m.drives.map(l=>[l.id+' · rear → '+l.from,l.rise+' mm']),...m.links.map(l=>[l.id+' · '+l.from+' → '+l.to,l.span+' mm']),...m.wings.map(v=>[v.id+' · V-fold ridge',v.ridge+' mm'])]);
}
$('sweep').onclick=()=>{
  try{m.report=inspect(m,720);updateReport();toast('721 positions checked.');}catch(e){$('result').textContent=e.message;}
};
$('report').onclick=()=>saveText(JSON.stringify({source:m.src,report:m.report,pads:m.pads,parts:m.parts.map(p=>({id:p.id,cuts:p.cuts,folds:p.folds}))},null,2),'-checks.json','application/json');
function updateUI(){
  refreshLab();
  $('name').textContent=m.title;$('dimensions').textContent=m.width+' × '+m.depth*2+' mm open  ·  '+layout(m).length+' pattern sheet'+(layout(m).length===1?'':'s');
  $('editor').value=m.src;dirty=false;$('diagnostic').className='';$('diagnostic').textContent='Compiled and checked.';
  $('undo').disabled=!undo.length;
  $('overview').innerHTML=[[m.report.parts,'Pieces'],[m.report.folds,'Folds'],m.nodes.length?[m.nodes.filter(n=>n.type==='ridge').length,'Ridges']:[m.links.length+m.drives.length,'Links'],m.nodes.length?[m.nodes.filter(n=>n.type==='plume').length,'Plumes']:[m.wings.length,'V-folds']].map(([v,k])=>'<div><b>'+v+'</b><span>'+k+'</span></div>').join('');
  for(const b of all('[data-example]'))b.setAttribute('aria-pressed',!m.nodes.length&&m.theme===b.dataset.example&&m.src!==examples.pilot);
  for(const b of all('[data-color]'))b.setAttribute('aria-pressed',m.color===b.dataset.color);
  $('colorName').textContent=titleCase(m.color);updateReport();
  $('reason').textContent='Local AI selects a scene and fits the folds.';
  document.title=m.title+' · FoldScript Studio';
}
function safeToChange(){
  if(!dirty)return true;
  tab('source');toast('Compile or revert your source changes first.');return false;
}
async function install(next,remember=true,reset=false){
  const token=++rev;
  const t=await textures(next,decode,Math.min(7,Math.max(5,window.devicePixelRatio*3)));
  if(token!==rev)return;
  if(remember&&m&&m.src!==next.src)undo=[...undo.slice(-14),m.src];
  stop();m=next;tex=t;$('loading').hidden=true;
  if(reset){$('reset').click();angle=180;phase=.5;}
  updateUI();draw();
  try{localStorage.setItem(storage,m.src);}catch{}
}
async function change(src,reset=false){
  if(!safeToChange())return;
  try{await install(compile(src),true,reset);}catch(e){toast(e.message);}
}
$('editor').oninput=()=>{
  dirty=$('editor').value!==m.src;$('diagnostic').className='';
  $('diagnostic').textContent=dirty?'Draft only. Compile to replace the active model.':'Compiled and checked.';
};
$('apply').onclick=async()=>{
  try{await install(compile($('editor').value),true,true);}
  catch(e){$('diagnostic').className='bad';$('diagnostic').textContent=e.message+' The previous design is still active.';}
};
$('discard').onclick=()=>{$('editor').value=m.src;$('editor').oninput();};
$('manual').innerHTML=Object.entries(commands).map(([k,v])=>'<code>'+k+' '+v.join(' ')+'</code>').join('')+
  '<p>Use quoted text for the title and caption. Width and depth describe one leaf. The x origin is at the left. d is the distance from the spine. Override a cut edge with outline A 0,38 90,74 180,38 on a 180 × 74 panel. A drive attaches to the first wall. Link only adjacent walls. Its span equals their foot gap.</p><p>Profiles include '+styles.join(', ')+'. V-fold angles are in degrees. Motion is a full cycle in seconds.</p><p>A ridge takes two foot offsets and a closed reach. A plume takes two anchor angles, a closed angle, ray length and tip length. Mount on book or an earlier ridge such as A.fore, A.aft or A.inside.</p>';
$('undo').onclick=async()=>{
  if(!safeToChange()||!undo.length)return;
  const src=undo.pop();try{await install(compile(src),false,true);}catch(e){undo.push(src);toast(e.message);}
};
$('save').onclick=()=>saveText($('editor').value,'.fold');
$('open').onclick=()=>{if(safeToChange())$('file').click();};
$('file').onchange=async()=>{
  const f=$('file').files[0];$('file').value='';if(!f)return;
  if(f.size>48000){toast('Choose a small FoldScript text file.');return;}
  await change(await f.text(),true);
};
$('rename').onclick=()=>{
  if(!safeToChange())return;
  dialog('Personalize the card','<form id="renameForm"><label>Title<input type="text" id="title" value="'+esc(m.title)+'" maxlength="32" required></label><label>Caption<input type="text" id="caption" value="'+esc(m.text)+'" maxlength="52"></label><button class="primary wide">Update card</button></form>');
  $('renameForm').onsubmit=e=>{
    e.preventDefault();
    const title=$('title').value.trim().replaceAll('"','”'),caption=$('caption').value.replaceAll('"','”');
    const lines=m.src.split('\n');
    lines[m.ops.find(o=>o.type==='card').line-1]='card "'+title+'" '+m.width+' '+m.depth;
    lines[m.ops.find(o=>o.type==='caption').line-1]='caption "'+caption+'"';
    $('modal').close();change(lines.join('\n'));
  };
};
$('scenes').innerHTML=Object.entries(thumbs).map(([k,v])=>'<button data-example="'+k+'"><img alt="" src="'+v+'">'+titleCase(k)+'</button>').join('');
for(const b of all('[data-example]'))b.onclick=()=>change(examples[b.dataset.example],true);
$('pilot').onclick=()=>change(examples.pilot,true);
for(const color of colors){
  const c=palette({color}),el=document.createElement('button');
  el.dataset.color=color;el.setAttribute('aria-label',titleCase(color));el.title=titleCase(color);
  el.style.background='linear-gradient(135deg,'+c.navy+' 46%,'+c.haze+' 46% 66%,'+c.blue+' 66%)';
  el.onclick=()=>{const lines=m.src.split('\n');lines[m.ops.find(o=>o.type==='ink').line-1]='ink '+m.theme+' '+color;change(lines.join('\n'));};
  $('swatches').appendChild(el);
}
$('generate').onclick=async()=>{
  if(!safeToChange())return;
  const prompt=$('brief').value.trim();if(!prompt){$('brief').focus();$('reason').textContent='Describe a scene or height to start.';return;}
  $('generate').disabled=true;
  try{
    const {model,candidates,lift}=design(prompt,m);
    await install(model,true,true);
    $('reason').textContent=candidates+' layouts ranked. Target '+lift+' mm, achieved '+m.report.peak.toFixed(1)+' mm at 180°.';
  }catch(e){$('reason').textContent=e.message;}finally{$('generate').disabled=false;}
};
// The visual editor changes the same program as Source. For moved wall
// offsets, re-derive every intervening span, then validate the whole assembly.
$('adjust').onclick=()=>{
  if(!safeToChange())return;
  stop();
  const fields=[];
  const row=(part,subtitle,props)=>{
    let html='<div class="dimension"><div><b>'+part.id+'</b><span class="muted">'+subtitle+'</span></div><div class="fields">';
    for(const [key,label] of props){
      const index=fields.push({part,key})-1;
      html+='<label>'+label+'<input id="dim'+index+'" aria-label="'+part.id+' '+label+'" type="number" inputmode="decimal" step=".1" min="1" max="253" value="'+part[key]+'"></label>';
    }
    return html+'</div></div>';
  };
  let rows=m.walls.map(w=>row(w,w.style+' panel',[['d','Offset'],['height','Height']])).join('');
  rows+=m.nodes.map(n=>row(n,n.type+' · '+n.mount,n.type==='ridge'?[['a','Foot a'],['b','Foot b'],['reach','Reach']]:[['ray','Ray'],['ridge','Tip']])).join('');
  if(m.drives.length)rows+=row(m.drives[0],'Rear drive'+(m.drives.length>1?'s · shared':'') ,[['rise','Free length']]);
  rows+=m.links.map(l=>row(l,l.from+' → '+l.to,[['rise','Height'],['width','Width']])).join('');
  rows+=m.wings.map(v=>row(v,'V-fold',[['ray','Ray'],['ridge','Ridge']])).join('');
  dialog('Edit dimensions','<p class="muted">All measurements are in mm. Moving a panel updates its link spans. Check the new print patterns before cutting.</p><div id="geometry">'+rows+'</div><div id="fitmsg" role="status"></div><button id="commitGeometry" class="primary wide">Update model</button>');
  let candidate;
  function fit(){
    const values=new Map();
    for(const op of m.ops)if(op.id)values.set(op.id,{...op});
    try{
      fields.forEach(({part,key},i)=>{
        const input=$('dim'+i),n=input.valueAsNumber;
        if(!Number.isFinite(n)||n<=0)throw Error('Use a positive value for '+part.id+'.');
        values.get(part.id)[key]=n;
        if(part.type==='drive')for(const d of m.drives)values.get(d.id).rise=n;
      });
      const lines=m.src.split('\n');
      for(const op of m.ops){
        if(op.type==='outline'){
          const wall=values.get(op.wall),ratio=wall.height/m.byId[op.wall].height;
          lines[op.line-1]='outline '+op.wall+' '+op.points.map(([x,h])=>x+','+Number((h*ratio).toFixed(2))).join(' ');
        }
        if(!op.id)continue;
        const next=values.get(op.id);
        if(op.type==='link')next.span=Number((values.get(op.to).d-values.get(op.from).d).toFixed(2));
        const comment=lines[op.line-1].match(/\s*#.*$/)?.[0]||'';
        lines[op.line-1]=[next.type,...commands[next.type].map(k=>next[k])].join(' ')+comment;
      }
      candidate=compile(lines.join('\n'));
      $('fitmsg').className='';
      $('fitmsg').textContent='Checked · '+candidate.report.peak.toFixed(1)+' mm high · '+candidate.report.margin.toFixed(1)+' mm folded margin';
      $('commitGeometry').disabled=false;
    }catch(e){
      candidate=null;$('commitGeometry').disabled=true;$('fitmsg').className='bad';$('fitmsg').textContent=e.message;
    }
  }
  $('geometry').oninput=fit;fit();
  $('commitGeometry').onclick=async()=>{
    if(!candidate)return;
    $('modal').close();
    try{await install(candidate,true,true);}catch(e){toast(e.message);}
  };
};
function sample(){
  if(m.nodes.length)return keyFor(m.src)||null;
  return m.src.trim()===examples.harbor.trim()?'Harbor':m.src.trim()===examples.pilot.trim()?'Pilot':null;
}
$('print').onclick=()=>{
  if(!safeToChange())return;stop();
  dialog('Print & build','<p class="muted">Print single-sided in landscape at 100%. Verify the 25.4 mm bar and start with thin paper.</p><div class="row"><select id="format" aria-label="Paper size"><option value="Letter">US Letter</option><option>A4</option></select><button class="primary" id="doPrint">Print / PDF</button><a class="btn" target="_blank" rel="noopener" id="kit">Ready PDF ↗</a></div><div class="preview"><div id="page"></div><div class="row"><button id="prev">Back</button><select aria-label="Kit page" id="pageNo"></select><button id="next">Next</button></div></div><div class="spread"><button id="svg" class="text">Page SVG</button><button class="text" id="paths">Cut / score SVG</button><button id="practice" class="text">Practice PDF ↗</button></div>','printing');
  let book,index=0;
  function show(){
    $('page').innerHTML=book[index].svg;$('pageNo').value=index;
    $('paths').hidden=index>=layout(m).length;
    $('prev').disabled=index===0;$('next').disabled=index===book.length-1;
  }
  function prepare(){
    const format=$('format').value;
    book=pages(m,format);
    $('kit').hidden=!sample();
    if(sample())$('kit').href=sample()+(format==='A4'?'-A4':'')+'.pdf';
    $('pageNo').innerHTML=book.map((p,i)=>'<option value="'+i+'">'+(i+1)+'. '+p.title+'</option>').join('');
    show();
  }
  $('format').onchange=prepare;prepare();
  $('pageNo').onchange=()=>{index=+$('pageNo').value;show();};
  $('prev').onclick=()=>{index--;show();};$('next').onclick=()=>{index++;show();};
  $('svg').onclick=()=>saveText(book[index].svg,'-'+(index+1)+'.svg','image/svg+xml');
  $('paths').onclick=()=>saveText(paths(m,index,$('format').value),'-paths-'+(index+1)+'.svg','image/svg+xml');
  $('practice').onclick=()=>window.open('Pilot'+($('format').value==='A4'?'-A4':'')+'.pdf','_blank','noopener');
  $('doPrint').onclick=()=>{
    const format=$('format').value;$('modal').close();$('content').innerHTML='';
    $('printing').innerHTML='<style>@page{size:'+format+' landscape;margin:0}</style>'+book.map(p=>p.svg).join('');
    requestAnimationFrame(()=>requestAnimationFrame(()=>window.print()));
  };
};
window.addEventListener('afterprint',()=>{$('printing').innerHTML='';});
function panelFrame(c,model,t,options){
  const pic=render(model,t,c.width,c.height,{...options,floor:true});
  c.getContext('2d').putImageData(new ImageData(pic.data,c.width,c.height),0,0);
}
async function record(){
  if(busy)return;busy=true;
  const model=m,t=tex,c=document.createElement('canvas'),name=slug();
  c.width=960;c.height=600;
  let stream,rec;
  try{
    const types=['video/webm;codecs=vp9','video/webm','video/mp4'];
    const mimeType=types.find(x=>MediaRecorder.isTypeSupported(x));
    if(!mimeType)throw Error('Use a browser that supports canvas recording.');
    const opts={yaw,pitch,zoom,inspect:inspectMode};
    const progress=$('record');
    stream=c.captureStream(24);
    rec=new MediaRecorder(stream,{mimeType,videoBitsPerSecond:5500000});
    const chunks=[];
    rec.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};
    const ended=new Promise((ok,bad)=>{rec.onstop=ok;rec.onerror=e=>bad(e.error);});
    panelFrame(c,model,t,{...opts,angle:0});rec.start();
    const start=performance.now();
    let pos=0;
    do{
      await new Promise(requestAnimationFrame);
      pos=Math.min(1,(performance.now()-start)/(model.seconds*1000));
      panelFrame(c,model,t,{...opts,angle:motion(pos)});
      progress.textContent='Recording '+Math.round(pos*100)+'%';
    }while(pos<1);
    await new Promise(resolve=>setTimeout(resolve,100));rec.stop();await ended;
    if(!chunks.length)throw Error('The browser did not return a recording.');
    download(new Blob(chunks,{type:mimeType}),name+(mimeType.includes('mp4')?'.mp4':'.webm'));
    progress.textContent='Save another cycle';
  }catch(e){if($('record'))$('record').textContent=e.message;}
  finally{if(rec?.state==='recording')rec.stop();stream?.getTracks().forEach(t=>t.stop());busy=false;}
}
$('export').onclick=()=>{
  if(!safeToChange())return;
  stop();
  const hasRecorder=window.MediaRecorder&&cv.captureStream;
  dialog('Export '+m.title,'<p class="muted">Save this design to reopen it later. The preview uses your current camera.</p><button class="wide" id="downloadSource">FoldScript source · .fold</button><button class="wide" id="snapshot">Current view · PNG</button><button class="wide" id="evidence">Engineering report · JSON</button>'+(hasRecorder?'<button class="wide" id="record">Record opening and closing</button>':'<p>Canvas recording is unavailable in this browser.</p>')+
    (sample()==='Harbor'?'<a class="btn wide" href="Harbor.mp4" target="_blank" rel="noopener">Watch the 360° film · MP4 ↗</a>':'')+
    '<button class="primary wide" id="toPrint">Patterns & assembly guide</button>');
  $('downloadSource').onclick=()=>saveText(m.src,'.fold');$('evidence').onclick=()=>$('report').click();$('toPrint').onclick=()=>$('print').click();
  $('snapshot').onclick=()=>{
    const c=document.createElement('canvas');c.width=1920;c.height=1200;
    panelFrame(c,m,tex,{angle,yaw,pitch,zoom,inspect:inspectMode});c.toBlob(b=>download(b,slug()+'.png'));
  };
  if(hasRecorder)$('record').onclick=record;
};
const {admit,index:motionIndex}=require('./motions'),{invent}=require('./invent');
const labels={
  bloom:['Twin wing fans','Two banks of feathers turn away from a shared ridge.'],
  firebird:['Reversing wings','A second ridge carries wings back across the first fold.'],
  tide:['Four-stage cascade','The folds rise one behind another like waves. Try the side view.'],
  iris:['Inverted petals','Each arch carries an angled wing on its underside.'],
  chime:['Hanging ridges','Five arches swing their inner folds through the open sides.'],
  waltz:['Alternating hinges','The next ridge switches sides at every joint. Try the side view.'],
  seed:['Start here · 3 pieces','One off-centre ridge carries a wing through a sideways sweep.']
};
const keyFor=src=>Object.keys(motions).find(key=>motions[key].src.trim()===src.trim());
const known=motionIndex([...Object.values(motions).map(r=>r.src),...pending]);
const draftsKey='foldscript.motion.drafts.1';
let accepted=null,attempt=0;
function readDrafts(){
  let value;
  try{value=localStorage.getItem(draftsKey);}catch{return [];}
  const drafts=JSON.parse(value||'[]');
  if(!Array.isArray(drafts)||drafts.length>64||drafts.some(s=>typeof s!=='string'||s.length>2400))throw Error('The draft list is unreadable. Download your source.');
  return drafts;
}
function refreshShelf(){
  let drafts=[];
  const shelf=$('shelf');shelf.replaceChildren();
  try{
    drafts=readDrafts();
    $('memory').textContent=drafts.length+' on this device. Downloads and GitHub proposals are separate copies.';
  }catch(e){$('memory').textContent='Storage unavailable. Download your source.';}
  for(const [i,src] of [...pending,...drafts].entries()){
    const b=document.createElement('button'),small=document.createElement('small');
    small.textContent=i<pending.length?'GitHub proposal':'On device';
    b.append(src.match(/^card "([^"]+)"/m)?.[1]||'Open .fold',small);b.onclick=()=>showMotion(src);shelf.appendChild(b);
  }
}
function result(text,kind=''){
  $('motionResult').className=kind;$('motionResult').textContent=text;
}
function refreshLab(){
  const key=keyFor(m.src);
  for(const b of all('[data-motion]'))b.setAttribute('aria-pressed',b.dataset.motion===key);
  $('nowPlaying').textContent=key?m.title+' · '+labels[key][1]:m.title+' · '+(pending.includes(m.src)?'GitHub proposal. Paper trial pending.':'Choose a motion or create your own.');
  $('keep').disabled=true;accepted=null;
  result('Generate a candidate or check the current design against '+known.length+' recorded motions and your drafts.');
  refreshShelf();
}
function labMode(create){
  $('labCreator').hidden=!create;$('motionCards').hidden=create;
  $('collection').setAttribute('aria-pressed',!create);$('newMotion').setAttribute('aria-pressed',create);
}
$('collection').onclick=()=>labMode(false);$('newMotion').onclick=()=>labMode(true);
function focusModel(){
  if(matchMedia('(max-width:830px)').matches)$('viewport').scrollIntoView({block:'start'});
}
function labView(){
  if(['iris','chime'].includes(keyFor(m.src))){yaw=41;pitch=19;$('view').value='free';}
  if(m.nodes.filter(n=>n.mount==='book').length===2){yaw=-20;pitch=58;$('view').value='free';}
  draw();
}
async function showMotion(src){
  if(!safeToChange())return;
  await change(src,true);
  if(m.src!==src)return;
  labView();focusModel();
}
for(const [key,item] of Object.entries(motions)){
  const b=document.createElement('button');b.dataset.motion=key;
  b.innerHTML='<img alt="" src="'+item.thumb+'"><b>'+esc(item.title)+'</b><small>'+labels[key][0]+'</small>';
  b.onclick=()=>showMotion(item.src);$('motionCards').appendChild(b);
}
$('toLab').onclick=()=>tab('lab');
$('editMotion').onclick=()=>tab('source');
$('getFold').onclick=()=>{if(safeToChange())saveText(m.src,'.fold');};
function autoTitle(arc){
  const names=['Vesper','Amber','Moonrise','Saffron','Lapis','Sundial','Scarlet','Ivory'];
  let i=arc.length-known.length+attempt;
  const next=()=>names[i%names.length]+' '+['Garden','Tide','Flight','Echo'][Math.floor(i/8)%4]+' '+(Math.floor(i/32)+1);
  while(arc.some(r=>r.title===next()))i++;
  return next();
}
async function proposal(action){
  if(!safeToChange())return;
  const generating=action==='invent',active=m.src;
  stop();accepted=null;
  for(const id of ['keep','admit','invent'])$(id).disabled=true;
  result(generating?'Searching hinge arrangements…':'Checking joints, sheets and motion history…');
  await new Promise(ok=>setTimeout(ok,45));
  try{
    const drafts=readDrafts(),arc=[...known,...motionIndex(drafts)];
    const entry=generating?invent($('family').value,$('labTitle').value.trim()||autoTitle(arc),arc,String(++attempt)):admit(active,arc);
    if(m.src!==active||dirty)return;
    if(generating)await install(entry.model,true,true);
    if(m.src!==entry.model.src||dirty)return;
    m.report=entry.model.report;updateReport();
    if(action==='keep'){
      if(drafts.length>=64)throw Error('This device has 64 drafts. Download the .fold to keep it.');
      try{localStorage.setItem(draftsKey,JSON.stringify([...drafts,m.src]));}
      catch{throw Error('Storage unavailable. Download the .fold to keep this design.');}
      refreshShelf();result('Saved '+m.title+' on this device. Download the .fold to share with Luna.','ok');
      $('labTitle').value='';return;
    }
    accepted=m.src;$('keep').disabled=false;
    const b=entry.best;
    result((generating?entry.tested+' candidates tested. ':'')+'Part '+b.part+' moves '+b.swing.toFixed(1)+' mm. Motion distance '+b.distance.toFixed(3)+' against a 0.105 minimum. 721 poses checked. Paper trial pending.','ok');
    if(generating){labView();focusModel();toast(m.title+' · Ready to play');}
  }catch(e){result(e.message,'error');}
  finally{$('admit').disabled=false;$('invent').disabled=false;}
}
for(const id of ['admit','invent','keep'])$(id).onclick=()=>{
  if(id==='keep'&&accepted!==m.src){result('Check this design again first.','error');return;}
  proposal(id);
};
$('copyBrief').onclick=async()=>{
  const brief='Create one original paper mechanism in 74127418528426leo-del/Test, branch pop-up-cards. Read paper-popups/foldscript/mechanisms/START_HERE.md first. Follow the checked proposal procedure. Choose a beautiful new motion. Use the attached .fold if supplied. Save only the new numbered proposal on GitHub and verify its bytes. Never edit past records or weaken a check. Report the link, nearest match and untested paper limits. If blocked, identify the failed step.';
  try{await navigator.clipboard.writeText(brief);toast('Brief copied. Paste it into a Luna chat.');}
  catch{$('briefCopy').hidden=false;$('briefCopy').value=brief;$('briefCopy').select();}
};
async function start(){
  $('work').inert=true;$('head').inert=true;
  try{
    const hash=location.hash.slice(1),lab=['lab','create','proposal','northern'].includes(hash)||Object.hasOwn(motions,hash);
    let first=examples.harbor;
    try{const key=location.hash.slice(1);first=Object.hasOwn(examples,key)?examples[key]:localStorage.getItem(storage)||first;}catch{}
    if(lab)first=hash==='proposal'?pending.at(-1):hash==='northern'?pending[0]:(motions[hash]||motions.bloom).src;
    let model;
    try{model=compile(first);}catch{model=compile(examples.harbor);}
    await install(model);tab(lab?'lab':'design');if(lab){labMode(hash==='create');labView();}
  }catch(e){$('loading').textContent='Could not draw the card. '+e.message;}
  finally{$('work').inert=false;$('head').inert=false;}
}
start();
