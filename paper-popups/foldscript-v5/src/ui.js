'use strict';
const $=id=>document.getElementById(id),canvas=$('scene'),ctx=canvas.getContext('2d',{alpha:false});
let angle=180,yaw=-13,pitch=23,zoom=1,loaded=false,playing=false,turning=false,step=-1,start=0,drag=0,frame=0,finish=0;
const limit=(x,a,b)=>Math.min(b,Math.max(a,x));
function plot(){
  const f=model.pose(design,angle);
  const pixel=([y,z])=>[182+y*.91,166-z*.91].join(',');
  let html='';
  for(const b of f.plates.slice(0,2)){
    html+='<polygon fill="#d0e8df" stroke="#d0e8df" stroke-width="1" points="'+model.vertices(b).map(pixel).join(' ')+'"/>';
  }
  ['T','U','W','Y'].forEach((id,i)=>{
    const j=f.joints[id],points=[j.feet[0],j.tip,j.feet[1]],color=['#79cbba','#ff956d','#f6d78a','#ffba49'][i];
    html+='<polyline fill="none" stroke="'+color+'" stroke-width="1.6" points="'+points.map(pixel).join(' ')+'"/>';
    for(let p of points){const [x,y]=pixel(p).split(',');html+='<circle cx="'+x+'" cy="'+y+'" r="1.94" fill="'+color+'"/>'}
  });
  $('profile').innerHTML=html;
  $('fruit').textContent=f.joints.Y.tip[1].toFixed(2)+' mm above base';
  $('slice').value=$('angle').value=angle;
  $('degree').textContent=$('reading').textContent=Number(angle.toFixed(1))+'°';
}
function draw(fast=false){
  plot();if(!loaded)return;
  const W=canvas.clientWidth,H=canvas.clientHeight;
  if(!W||!H)return;
  const ratio=Math.min(fast?.8:Math.max(1.5,window.devicePixelRatio||1),Math.sqrt((fast?330000:1900000)/(W*H)));
  const w=Math.round(W*ratio),h=Math.round(H*ratio);
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
  const bytes=render.render(design,atlas,{angle,yaw,pitch,w,h,zoom});
  ctx.putImageData(new ImageData(bytes,w,h),0,0);
  $('state').textContent=(angle===0?'Closed':angle===180?'Open':'In motion')+' · '+Math.round(zoom*100)+'%';
  $('poster').hidden=true;
}
function stop(){
  playing=turning=false;cancelAnimationFrame(frame);clearTimeout(finish);
  $('play').textContent='▶ Play';$('orbit').setAttribute('aria-pressed','false');
}
function preview(){
  stop();frame=requestAnimationFrame(()=>draw(true));finish=setTimeout(()=>draw(),150);
}
function set(t,a,p){
  stop();angle=t;yaw=a;pitch=p;zoom=1;draw();
}
function animate(time){
  const dt=Math.max(0,Math.min(110,time-start));start=time;
  if(playing){
    angle=limit(angle+dt*.028*step,0,180);
    if(angle===180||angle===0)step*=-1;
  }
  if(turning)yaw=(yaw+dt*.023)%360;
  draw(true);frame=requestAnimationFrame(animate);
}
function launch(isPlay){
  const same=isPlay?playing:turning;stop();if(same){draw();return}
  if(isPlay){
    if(angle===0)step=1;if(angle===180)step=-1;
    playing=true;$('play').textContent='Ⅱ Pause';
    if(pitch<5){pitch=23;yaw=-13}
  }else{turning=true;$('orbit').setAttribute('aria-pressed','true')}
  start=performance.now();frame=requestAnimationFrame(animate);
}
$('play').onclick=()=>launch(true);$('orbit').onclick=()=>launch(false);
$('reset').onclick=()=>set(angle,-13,23);$('closed').onclick=()=>set(0,6,49);
$('open').onclick=()=>set(180,-13,23);$('edge').onclick=()=>set(0,90,1);
$('below').onclick=()=>set(angle,205,-46);
$('minus').onclick=()=>{zoom=limit(zoom/1.25,.7,3.5);preview()};
$('plus').onclick=()=>{zoom=limit(zoom*1.25,.7,3.5);preview()};
for(const id of ['angle','slice'])$(id).oninput=e=>{angle=Number(e.target.value);preview()};
canvas.onpointerdown=e=>{stop();canvas.setPointerCapture(e.pointerId);drag={x:e.clientX,y:e.clientY,a:yaw,p:pitch}};
canvas.onpointermove=e=>{if(drag){yaw=drag.a+(e.clientX-drag.x)*.47;pitch=limit(drag.p+(e.clientY-drag.y)*.31,-88,88);preview()}};
canvas.onlostpointercapture=()=>{drag=0;preview()};
canvas.onkeydown=e=>{if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;
  e.preventDefault();yaw+=e.key==='ArrowLeft'?-5:e.key==='ArrowRight'?5:0;
  pitch=limit(pitch+(e.key==='ArrowUp'?5:e.key==='ArrowDown'?-5:0),-88,88);preview()};
window.addEventListener('resize',preview);document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
async function texture(key){
  const img=new Image();img.src=key+'.webp';await img.decode();
  const cv=document.createElement('canvas');cv.width=img.naturalWidth;cv.height=img.naturalHeight;
  const g=cv.getContext('2d');g.drawImage(img,0,0);atlas[key]=g.getImageData(0,0,cv.width,cv.height).data;
}
plot();Promise.all(['pages','walls'].map(texture)).then(()=>{loaded=true;draw()}).catch(()=>{
  $('state').textContent='Still preview';$('hint').textContent='3D could not start. Reload or use the film.';
  $('poster').hidden=false;document.querySelectorAll('button').forEach(b=>b.disabled=true);
});
