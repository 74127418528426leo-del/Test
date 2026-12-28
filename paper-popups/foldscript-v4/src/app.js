'use strict';
const {solve,unit}=require('./engine'),{analyze,screen,csv}=require('./analysis');
const {worksheet}=require('./trial'),{view}=require('./view'),{compare}=require('./comparison'),{pattern,esc}=require('./kit');
const $=id=>document.getElementById(id),txt=(id,x)=>{$(id).textContent=x;},html=(id,x)=>{$(id).innerHTML=x;};
const list=archive.records.filter(e=>e.data.format==='foldlab/1'),idea=archive.records.find(e=>e.data.id==='dwell-cam').data;
const cache=new Map(),colors=['#b74e24','#226d96','#167066','#95459c','#625933','#754252'],ink='#455955';
const num=(v,n=2)=>Number(v).toFixed(n),json=x=>JSON.stringify(x,null,2)+'\n';
const ctl=$('view'),ctx=ctl.getContext('2d'),plot=$('plot'),slider=$('angle');
const setPressed=(el,b)=>el.setAttribute('aria-pressed',String(b));
const rows=arr=>arr.map(([k,v])=>'<div class="compare"><span>'+esc(k)+'</span><b>'+esc(v)+'</b></div>').join('');
let c,a,rec,active,angle=110,alt=false,ghost=false,yaw=-25,pitch=29,chart,playing=false,direction=1,prev=0,raf,drag;
const model=()=>alt?a.report.control:a.report.nominal;
const params=()=>alt?{...c.parameters,...c.control}:c.parameters;
const label=(i,v)=>num(v,2)+unit(c.outputs[i]);
function download(name,body,type='application/json'){
  const link=document.createElement('a'),url=URL.createObjectURL(new Blob([body],{type}));
  link.href=url;link.download=name;document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
function options(){
  html('selector',list.map(x=>'<option value="'+x.data.id+'">'+String(x.index).padStart(2,'0')+' · '+esc(x.data.title)+'</option>').join('')+
    (active?'<option value="@local">Local draft · '+esc(active.input.title)+'</option>':''));
  $('selector').value=rec?c.id:'@local';
}
function graph(){
  const k=c.prediction.channel,U=unit(c.outputs[k]),indices=[k,...c.outputs.map((_,i)=>i).filter(i=>i!==k&&unit(c.outputs[i])===U)];
  const series=indices.map(i=>({i,values:a.rows.map(r=>r[i+1]),color:colors[i],name:c.outputs[i].label}));
  series.push({i:k,values:a.control.map(r=>r[k+1]),color:ink,name:'Control · '+c.outputs[k].label,dash:true});
  const vals=series.flatMap(s=>s.values),lo=Math.floor(Math.min(...vals,0)/10)*10,hi=Math.max(lo+10,Math.ceil(Math.max(...vals)/10)*10);
  const x=t=>51+336*t/180,y=v=>170-151*(v-lo)/(hi-lo);
  let svg='';
  for(let i=0;i<5;i++){
    const v=lo+(hi-lo)*i/4,Y=y(v),X=x(i*45);
    svg+='<path d="M51 '+Y+'H387" stroke="#d9dfd9"/><g font-family="DM,Arial" font-size="12" fill="#4a6160"><text text-anchor="end" x="44" y="'+(Y+4)+'">'+ +num(v,1)+U+'</text><text text-anchor="middle" x="'+X+'" y="191">'+i*45+'°</text></g>';
  }
  const [t0,t1]=c.prediction.window;
  svg+='<rect x="'+x(t0)+'" y="19" width="'+(x(t1)-x(t0))+'" height="151" fill="#e1b864" opacity=".13"/>';
  for(const s of series)svg+='<path d="'+s.values.map((v,i)=>(i?'L':'M')+num(x(i/4),2)+' '+num(y(v),2)).join('')+'" fill="none" stroke="'+s.color+'" stroke-width="'+(s.dash===true?'1.8" stroke-dasharray="5 4':'2.6')+'"/>';
  const event=a.report.nominal.event;
  svg+='<circle cx="'+x(event.angle)+'" cy="'+y(event.value)+'" r="5" stroke="'+colors[k]+'" fill="white" stroke-width="2"/><g id="cursor"></g>';
  html('plot',svg);chart={series,x,y};
  html('legend',series.map(s=>'<span><i style="color:'+s.color+';border-top-style:'+(s.dash?'dashed':'solid')+'"></i>'+esc(s.name)+'</span>').join('')+'<span>▧ Prediction window</span>');
}
function evidence(){
  const {nominal:m,control:b,variations:v,flags}=a.report,k=c.prediction.channel;
  const n=v.filter(e=>!e.reachable).length;
  const pairs=m.conflicts.map(o=>[o.pair,o.samples+' ×  ·  '+ +num(o.min,3)+'–'+ +num(o.max,3)+'°']);
  txt('test','Each design and its control run through 721 opening positions, 721 closing positions and 36 extra angles. The length test changes one dimension at a time by ±0.1 mm every 2°.');
  html('metrics',[[m.flaggedSamples+' / 757','Positions with overlap'],[n+' / '+v.length,'Unreachable variations'],[m.margin?num(m.margin.value)+' mm':'—','Minimum stop margin'],[label(k,a.report.maxControlDifference),'Largest control difference']].map(([v,t])=>'<div><b>'+esc(v)+'</b><span>'+t+'</span></div>').join(''));
  html('flags',(flags.length?flags:['No flags in the modeled checks. Test the unmodeled parts separately.']).map(t=>'<li>'+esc(t)+'</li>').join(''));
  html('pairs',rows([['Worst link error',m.residual.toExponential(2)+' mm'],['Reverse replay error',m.reverseError.toExponential(2)+' mm'],
    ['Guide gap minus paper',num(m.clearance)+' mm'],['Friction margin',m.reserve?num(m.reserve.value,3):'—'],
    ['Control overlap positions',b.flaggedSamples+' / 757'],...Object.entries(m.ranges).map(([id,r])=>['Slide '+id,num(r.min)+'–'+num(r.max)+' mm'])])+
    '<p class="micro">Each pair shows the number of hits and the first and last angles. There may be gaps.</p>'+rows(pairs.length?pairs:[['Modeled pairs','No overlaps detected']])+
    '<p class="micro">Greatest change of the primary output in each one-dimensional trial. Reachability alone does not check contact.</p>'+
    rows(v.map(d=>[d.key+(d.delta>0?' +':' ')+d.delta+' mm',d.reachable?label(k,d.maxDeviation):d.reason])));
  const nearest=compare(c,list.filter(q=>!rec||q.index<rec.index).map(e=>e.data));
  html('similar','<p class="micro">Closest normalized curve, sampled every degree. Zero means the shapes match at this resolution, allowing sign and scale changes. The comparison cannot establish originality.</p>'+
    rows(nearest.map(t=>[t.label,t.closest?t.closest.id+' / '+t.closest.label+' · '+num(t.closest.rms,5):'First record'])));
  const p=c.prediction,yes=a.report.predictionSupportedInModel;
  txt('finding',c.outputs[k].label+' reaches '+label(k,m.event.value)+' at '+num(m.event.angle)+'° and ends at '+label(k,m.event.end)+'. '+(yes?'Only the design meets the predicted '+p.event+' and return.':'This test does not distinguish the prediction from the control.')+' The control ends at '+label(k,b.event.end)+'.');
  txt('exportTitle',c.title+' · '+(rec?'Record '+rec.index:'Unsaved experiment')+' · Exports include the design. The CSV and report also include the control.');
  txt('stamp',rec?'Source SHA-256  '+rec.sha:'Local draft. No repository record or certification.');
  $('measure').hidden=!rec;
  txt('order','Record each row in this order — '+c.outputs.map(o=>o.label+' ('+unit(o)+')').join(', ')+'. Empty forms contain no test results.');
  sheets();
}
function sheets(){
  const format=$('paper').value||'Letter',files=pattern(c,format);
  $('sheets').replaceChildren();
  files.forEach((svg,i)=>{
    const el=document.createElement('button');el.textContent='Sheet '+(i+1)+' ↓';
    el.onclick=()=>download(c.id+'-'+format+'-'+(i+1)+'.svg',svg,'image/svg+xml');$('sheets').appendChild(el);
  });
}
function render(){
  const w=ctl.clientWidth||700,h=ctl.clientHeight||340;
  const factor=Math.min(window.devicePixelRatio||1.5,Math.sqrt((playing||drag?240000:1050000)/(w*h)));
  const W=Math.max(1,Math.round(w*factor)),H=Math.max(1,Math.round(h*factor));
  if(ctl.width!==W||ctl.height!==H){ctl.width=W;ctl.height=H;}
  try{
    const m=solve(c,angle,params()),img=view(c,angle,W,H,{yaw,pitch,control:alt,ghost});
    ctx.putImageData(new ImageData(img.data,W,H),0,0);
    const checks=screen(c,m),count=checks.length;
    $('hit').className=count||m.dead.length?'warn':'';
    txt('hit',count?count+' overlap'+(count>1?'s':'')+' · '+checks[0]:m.dead.length?'Dead centre':'No modeled overlap here');
    m.values.forEach((v,i)=>txt('v'+i,label(i,v)));
    const X=chart.x(angle);
    const other=solve(c,angle,alt?c.parameters:{...c.parameters,...c.control});
    html('cursor','<path d="M'+X+' 14V172" stroke="#5c7169" stroke-width="1.2"/>'+chart.series.map(s=>{
      const v=(Boolean(s.dash)===alt?m:other).values[s.i];
      return '<circle cx="'+X+'" cy="'+chart.y(v)+'" r="'+(Boolean(s.dash)===alt?4.8:3.4)+'" stroke="white" stroke-width="1.3" fill="'+s.color+'"/>';
    }).join(''));
  }catch(e){pause();ctx.clearRect(0,0,W,H);txt('hit',e.message);html('cursor','');c.outputs.forEach((_,i)=>txt('v'+i,'—'));}
  slider.value=angle;txt('readout',num(angle,1)+'°');
}
function mode(b){
  alt=b;setPressed($('nominal'),!b);setPressed($('control'),b);
  txt('mode',b?'Control':'Design');const t=model().event;
  txt('turn',(t.angle===0||t.angle===180?'Endpoint':c.prediction.event==='peak'?'Peak':'Trough')+' '+num(t.angle)+'° ↗');render();
}
function pause(){playing=false;cancelAnimationFrame(raf);prev=0;txt('play','▶ Play');$('play').setAttribute('aria-label','Play opening and closing');}
function seek(t){pause();angle=Math.max(0,Math.min(180,t));render();}
function tick(now){
  if(!playing)return;
  const seconds=prev?Math.min(80,now-prev)/1000:0;prev=now;
  angle+=direction*seconds*32;
  if(angle>=180||angle<=0){angle=Math.max(0,Math.min(180,angle));direction=angle===180?-1:1;}
  render();if(playing)raf=requestAnimationFrame(tick);
}
function dimensions(){
  const box=$('dims');box.replaceChildren();
  try{
    const q=JSON.parse($('source').value);
    box.textContent='';
    require('./engine').validate(q);
    for(const group of ['parameters','stock','book']){
      for(const [key,value] of Object.entries(q[group])){
        if(typeof value!=='number')continue;
        const field=document.createElement('label'),input=document.createElement('input');
        field.textContent=key+(key==='friction'?'':' · mm');
        input.type='number';input.step=group==='stock'?'0.01':'0.1';input.value=value;
        input.oninput=()=>{
          if(!Number.isFinite(input.valueAsNumber))return;
          const updated=JSON.parse($('source').value);updated[group][key]=input.valueAsNumber;
          $('source').value=json(updated);status('Draft edited. Run the study to update the viewer.');
        };
        field.appendChild(input);box.appendChild(field);
      }
    }
  }catch{box.textContent='Use a valid foldlab/1 model to adjust dimensions.';}
}
$('dimensions').ontoggle=()=>{if($('dimensions').open)dimensions();};
$('source').oninput=()=>{if($('dimensions').open)dimensions();};
function openStudy(id){
  pause();rec=list.find(e=>e.data.id===id);
  if(rec&&!cache.has(id))cache.set(id,analyze(rec.data));
  a=rec?cache.get(id):active;c=a.input;
  options();txt('title',c.title);txt('hypothesis',c.hypothesis);
  txt('tag',rec?rec.kind==='related experiment'?'Related study':'Experimental':'Local draft');
  html('values',c.outputs.map((o,i)=>'<div style="border-color:'+colors[i]+'"><span>'+esc(o.label)+'</span><b id="v'+i+'"></b></div>').join(''));
  $('source').value=json(c);txt('status','Editing a local copy. Running it does not update GitHub.');
  $('status').className='micro';
  dimensions();graph();evidence();mode(false);
}
function camera(which){
  for(const el of document.querySelectorAll('[data-view]'))setPressed(el,el.dataset.view===which);
  [yaw,pitch]=which==='top'?[0,90]:which==='side'?[90,0]:[-25,29];render();
}
$('play').onclick=()=>{if(playing){pause();render();return;}playing=true;txt('play','Ⅱ Pause');$('play').setAttribute('aria-label','Pause');raf=requestAnimationFrame(tick);};
$('nominal').onclick=()=>mode(false);$('control').onclick=()=>mode(true);$('turn').onclick=()=>seek(model().event.angle);
$('selector').onchange=e=>openStudy(e.target.value);
$('ghost').onclick=()=>{ghost=!ghost;setPressed($('ghost'),ghost);render();};
for(const el of document.querySelectorAll('[data-view]'))el.onclick=()=>camera(el.dataset.view);
slider.oninput=()=>seek(Number(slider.value));
plot.onclick=e=>{const box=plot.getBoundingClientRect();seek(((e.clientX-box.left)/box.width*400-51)*180/336);};
ctl.onpointerdown=e=>{ctl.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,yaw,pitch];};
ctl.onpointermove=e=>{if(!drag)return;yaw=drag[2]+(e.clientX-drag[0])*.45;pitch=Math.max(-78,Math.min(90,drag[3]+(e.clientY-drag[1])*.45));render();};
ctl.onlostpointercapture=()=>{drag=null;render();};
ctl.onkeydown=e=>{
  if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;
  e.preventDefault();yaw+=e.key==='ArrowLeft'?-6:e.key==='ArrowRight'?6:0;
  pitch=Math.max(-78,Math.min(90,pitch+(e.key==='ArrowUp'?6:e.key==='ArrowDown'?-6:0)));render();
};
$('worksheet').onclick=()=>{if(rec)download(c.id+'-trial-form.json',json(worksheet(c,rec.sha)));};
$('saveSource').onclick=()=>download(c.id+'.json',json(c));
$('saveReport').onclick=()=>download(c.id+'-report.json',json(a.report));
$('saveCSV').onclick=()=>download(c.id+'-motion.csv',csv(a),'text/csv');
$('paper').onchange=sheets;
function status(s,bad=false){txt('status',s);$('status').className=bad?'error micro':'micro';}
$('saveDraft').onclick=()=>download('foldscript-draft.json',$('source').value);
$('reset').onclick=()=>{$('source').value=json(c);dimensions();status('Restored the study displayed in the viewer.');};
$('load').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  try{if(f.size>100000)throw Error('Maximum file size is 100 KB.');$('source').value=await f.text();dimensions();status('Imported into the editor. Run to update the viewer.');}
  catch(err){status(err.message,true);}finally{e.target.value='';}
};
$('run').onclick=()=>{
  pause();
  try{
    const src=$('source').value;
    if(new TextEncoder().encode(src).length>100000)throw Error('Maximum file size is 100 KB.');
    const draft=JSON.parse(src);
    if(draft.format==='hypothesis/1')throw Error('Hypothesis only. Save the draft and use the command-line checker. This joint has no simulator.');
    active=analyze(draft);openStudy('@local');status('Local study complete. The viewer, report and test sheets now use your draft.');
    $('studio').scrollIntoView();
  }catch(e){status('Stopped. '+e.message,true);}
};
txt('ideaTitle',idea.title);
html('idea',['question','missingConstraint','prediction','control','disproof','risks'].map((k,i)=>'<b>'+['Question','Missing physics','Prediction','Control','Disproof','Risks'][i]+'</b><p>'+esc(idea[k])+'</p>').join(''));
$('ideaDraft').onclick=()=>{$('source').value=json(idea);dimensions();status('This example is already in the ledger. Replace it with your own missing constraint. Hypotheses cannot run.');$('source').focus();};
for(const el of list.slice(0,3)){
  const e=document.createElement('button');e.className='evo';
  const data=analyze(el.data);cache.set(el.data.id,data);
  const count=data.report.nominal.flaggedSamples;
  e.innerHTML='<span>'+esc(el.data.title)+'</span><strong>'+count+' / 757</strong><i style="--num:'+count/757*100+'%"></i>';
  e.onclick=()=>{openStudy(el.data.id);$('studio').scrollIntoView();};$('evolution').appendChild(e);
}
const query=new URLSearchParams(window.location.search).get('study');
openStudy(list.some(e=>e.data.id===query)?query:'channel-bridge');
window.addEventListener('resize',()=>render());
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause();});
