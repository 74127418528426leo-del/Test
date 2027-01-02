'use strict';
const $=k=>document.getElementById(k),canvas=$('view'),gl=canvas.getContext('webgl2',{alpha:false,antialias:true,preserveDrawingBuffer:true});
const PI=Math.PI,{sin,cos,sqrt}=Math,clamp=(t,a,b)=>Math.max(a,Math.min(b,t));
function program(fragment){
 const o=gl.createProgram();
 for(const [kind,src] of [[gl.VERTEX_SHADER,vert],[gl.FRAGMENT_SHADER,fragment]]){
  let a=gl.createShader(kind);gl.shaderSource(a,src);gl.compileShader(a);
  if(!gl.getShaderParameter(a,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(a));gl.attachShader(o,a);
 }
 gl.linkProgram(o);if(!gl.getProgramParameter(o,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(o));
 let vals={o};for(const v of 'cam lamp eye sc sep spread jacket back depth kind picked'.split(' '))vals[v]=gl.getUniformLocation(o,v);
 return vals;
}
function makeLight(){
 lightMap=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,lightMap);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.DEPTH_COMPONENT24,res,res,0,gl.DEPTH_COMPONENT,gl.UNSIGNED_INT,null);
 for(const [k,v]of [[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE],[gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,k,v);
 frame=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,frame);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,lightMap,0);
 gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE);if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!=gl.FRAMEBUFFER_COMPLETE)throw Error('Depth target');
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.bindTexture(gl.TEXTURE_2D,null);
}
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],basis=(y,p)=>[[cos(y),sin(y),0],[-sin(y)*sin(p),cos(y)*sin(p),cos(p)],[sin(y)*cos(p),-cos(y)*cos(p),sin(p)]];
function matrix(A,x,y,w,h){return new Float32Array([...[0,1,2].flatMap(j=>[A[0][j]*2/w,A[1][j]*2/h,-A[2][j]/2000,0]),-2*x/w,-2*y/h,0,1])}
const lamp=matrix(basis(-Math.atan2(.48,.58),Math.atan2(1,Math.hypot(.48,.58))),-27,43,540,550);

let regular,shade,frame,lightMap,res=1536,tableVA,vao,arr,tex={},last=-1,ready=false,angle=180,yaw=.185,pitch=.52,zoom=1,solo='',orbit=false,play=false,run=0,dirty=true,old=0;
function makeBuffer(data){
 const o=gl.createVertexArray();gl.bindVertexArray(o);gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,data,gl.STATIC_DRAW);
 for(let i of [0,1]){gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,3+i,gl.FLOAT,false,28,12*i)}
 return o
}
function imageTexture(id){
 return new Promise((resolve,reject)=>{
 let im=new Image();im.onerror=reject;im.onload=()=>{
 let mx=Math.min(gl.getParameter(gl.MAX_TEXTURE_SIZE),innerWidth<760?3072:6144),z=im;
 if(im.width>mx||im.height>mx){let sc=mx/Math.max(im.width,im.height);z=document.createElement('canvas');z.width=Math.round(im.width*sc);z.height=Math.round(im.height*sc);z.getContext('2d').drawImage(im,0,0,z.width,z.height)}
 let v=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,v);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,z);
 gl.generateMipmap(gl.TEXTURE_2D);let ext=gl.getExtension('EXT_texture_filter_anisotropic');if(ext)gl.texParameterf(gl.TEXTURE_2D,ext.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(4,gl.getParameter(ext.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));for(let a of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,a,gl.CLAMP_TO_EDGE);
 tex[id]=v;resolve()
 };im.src='data:image/jpeg;base64,'+art.tex[id]})
}
function pos(x,y,z,k,s,c){
 if(k==2)return [x,y,z];if(k==1)return [(s*s-c*c)*x-2*s*c*z,y,2*s*c*x+(s*s-c*c)*z];
 if(k===5||k===6){let f=(x+y)/Math.SQRT2,q=z/sqrt(1+c*c);return [(k===5?-1:s*s-c*c)*f-c*q,-78+(x-y)/Math.SQRT2-c*q,(k===5?0:2*c*s)*f+s*q]}
 let n=sqrt(1+c*c),h=(y+78)*c+z/n;return [s*s*x-c*h,y-z*c/n,s*c*x+s*h]
}
let snap=null,chosen='',tap=null;
function choose(code){
 chosen=code||'';$('locate').value=chosen;
 let sheet=art.sheets[chosen];
 $('piece').textContent=sheet?art.where[chosen]+'  ·  '+sheet+'  ·  Pattern page '+(2*Number(sheet.slice(1))-1):'Tap a paper piece to see its pattern sheet.';
 update()
}
// Intersect a camera ray with actual projected triangles in this frame, including the covers.
function pick(x,y){
 if(!snap)return;
 let {A,dx,dy,scale,s,c}=snap,r=canvas.getBoundingClientRect(),u=((x-r.left)/r.width-.5)*canvas.width*scale+dx,v=(.5-(y-r.top)/r.height)*canvas.height*scale+dy;
 let nearest=-Infinity,hit='';
 for(let [id,k,tex,start,n]of art.objects){
  let a=[],b=[],p=[];
  for(let i=start*7;i<(start+n)*7;i+=21){
   for(let j=0;j<3;j++){
    let t=i+j*7,X=arr[t],Y=arr[t+1],Z=arr[t+2];
    if(k==3){let d=arr[t+5];Y+=8*d/(1+c*c);Z+=sqrt(arr[t+6]**2+64*d*d*c*c/(1+c*c))}
    let q=pos(X,Y,Z,k,s,c);a[j]=dot(A[0],q)-u;b[j]=dot(A[1],q)-v;p[j]=dot(A[2],q)
   }
   let l=a[1]*b[2]-a[2]*b[1],m=a[2]*b[0]-a[0]*b[2],o=a[0]*b[1]-a[1]*b[0],d=l+m+o;
   if(Math.abs(d)<1e-8||l/d<0||m/d<0||o/d<0)continue;
   let dep=(l*p[0]+m*p[1]+o*p[2])/d;
   if(dep>nearest){nearest=dep;hit=art.sheets[id]?id:''}
  }
 }
 choose(hit===chosen?'':hit)
}
function draw(){
 if(!ready)return;dirty=false;
 let ratio=Math.min(devicePixelRatio||1,2,1850/canvas.clientWidth),w=Math.round(canvas.clientWidth*ratio),h=Math.round(canvas.clientHeight*ratio);
 if(canvas.width!=w||canvas.height!=h){canvas.width=w;canvas.height=h}
 let s=sin(angle*PI/360),c=cos(angle*PI/360),A=basis(yaw,pitch),x0=1e5,x1=-1e5,y0=1e5,y1=-1e5;
 function fit(q){let a=dot(A[0],q),b=dot(A[1],q);x0=Math.min(x0,a);x1=Math.max(x1,a);y0=Math.min(y0,b);y1=Math.max(y1,b)}
 for(let [x,y,z]of art.outline)fit(pos(x,y,z,0,s,c));
 for(let [id,k,name,r,n]of art.objects)if(k)for(let i=r*7;i<(r+n)*7;i+=7){
 let x=arr[i],y=arr[i+1],z=arr[i+2];if(k==3){let j=arr[i+5];y+=8*j/(1+c*c);z+=sqrt(arr[i+6]**2+64*j*j*c*c/(1+c*c))}
 fit(pos(x,y,z,k,s,c))}
 let dx=(x0+x1)*.5,dy=(y0+y1)*.5,scale=1.08*Math.max((x1-x0)/w,(y1-y0)/h)/zoom;
 if(solo){
 let [pt,k,span]={bird:[[0,-48,17],0,116],peak:[[81,26,42],0,169],flowers:[[127,43,26],6,153],halo:[[0,6,54],0,142]}[solo];
 let q=pos(...pt,k,s,c);dx=dot(A[0],q);dy=dot(A[1],q);scale=span/Math.min(w,h*1.39)/zoom}
 snap={A,dx,dy,scale,s,c};
 for(let shadow of [true,false]){
  if(shadow&&last==angle)continue;
  let p=shadow?shade:regular;gl.useProgram(p.o);gl.bindFramebuffer(gl.FRAMEBUFFER,shadow?frame:null);
  gl.viewport(0,0,shadow?res:w,shadow?res:h);gl.clearColor(.89,.87,.82,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
  gl.uniform2f(p.sc,s,c);gl.uniformMatrix4fv(p.cam,false,shadow?lamp:matrix(A,dx,dy,scale*w,scale*h));
  if(!shadow){gl.uniform3fv(p.eye,A[2]);gl.uniformMatrix4fv(p.lamp,false,lamp);gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,lightMap);gl.uniform1i(p.depth,1);gl.activeTexture(gl.TEXTURE0);gl.uniform1i(p.spread,0)}
  gl.bindVertexArray(vao);
  for(let [id,k,name,r,n]of art.objects){
   gl.uniform1i(p.kind,k);if(!shadow){gl.uniform1f(p.picked,id===chosen?1:0);gl.bindTexture(gl.TEXTURE_2D,tex[name]||tex.Jacket)}gl.drawArrays(gl.TRIANGLES,r,n)
  }
  if(!shadow){gl.uniform1f(p.picked,0);gl.bindVertexArray(tableVA);gl.uniform1i(p.kind,4);gl.drawArrays(gl.TRIANGLES,0,6)}
 }
 last=angle;$('degrees').textContent=(Math.round(angle*100)/100)+'°';$('slider').value=angle;
 $('state').textContent=angle===0?'Closed book':angle===180?'Fully open':'In motion';
 $('counter').textContent=angle===0?'193 × 204 mm':angle===180?'386 × 204 mm':'One spine · Two pages';
}
function halt(){play=false;$('play').textContent='Play fold';run=0}
function spin(v){orbit=v;$('spin').setAttribute('aria-pressed',v)}
function view(y,p,k=''){spin(false);halt();yaw=y;pitch=p;zoom=1;solo=k;angle=180;dirty=true}
let step=null;
function seek(goal){
 halt();spin(false);solo='';zoom=1;
 step={t:performance.now(),origin:angle,goal,yaw,pitch};
}
function tick(t){
 let dt=Math.min(.12,(t-old)*.001);old=t;
 if(orbit){yaw+=dt*.38;dirty=true}
 if(step){let u=clamp((t-step.t)/1700,0,1),e=(1-cos(u*PI))*.5;angle=step.origin+(step.goal-step.origin)*e;pitch=.44+.62*(1-angle/180);yaw=-.64+.78*(angle/180)**4;dirty=true;if(u===1)step=null}
 if(play){run+=dt;let phase=run%10;angle=180*(.5+.5*cos(PI*clamp((phase<5?phase:10-phase)-.38,0,3.9)/3.9));pitch=.425+.63*(1-angle/180);yaw=-.69+.91*(angle/180)**4;dirty=true}
 if(dirty)draw();if(play||orbit||step||dirty)requestAnimationFrame(tick);else running=false
}
let running=false;
function update(){dirty=true;if(!running){running=true;requestAnimationFrame(tick)}}
let taps=new Map(),distance=()=>Math.hypot(...['clientX','clientY'].map(a=>Array.from(taps.values())[0][a]-Array.from(taps.values())[1][a]));
function start(){
 for(let id of Object.keys(art.sheets).sort())$('locate').add(new Option(id,id));
 $('locate').onchange=e=>choose(e.target.value);
 for(let k of ['flowers','halo','sky','home','side','backside','bird','peak','spin','play','shut','wide'])$(k).onclick=()=>{
  step=null;
  if(k=='home'){choose('');view(.185,.52)}if(k=='halo')view(PI+.58,.33,'halo');if(k=='flowers')view(.24,.56,'flowers');if(k=='sky')view(0,PI/2);if(k=='backside')view(PI+.31,.37);if(k=='side')view(-PI/2,.175);if(k=='bird')view(.14,.245,'bird');if(k=='peak')view(-.29,.29,'peak');
  if(k=='spin'){halt();spin(!orbit)}
  if(k=='play'){if(play)halt();else{solo='';zoom=1;spin(false);play=true;run=.38+3.9*Math.acos(clamp(angle/90-1,-1,1))/PI;$('play').textContent='Pause'}}
  if(k=='shut'||k=='wide')seek(k=='shut'?0:180);
  update()
 };
 $('slider').oninput=e=>{step=null;halt();spin(false);angle=+e.target.value;if(!solo){yaw=-.64+.85*(angle/180)**4;pitch=.42+.63*(1-angle/180)}update()};
 canvas.onpointerdown=e=>{tap=taps.size?null:[e.clientX,e.clientY];step=null;halt();spin(false);canvas.setPointerCapture(e.pointerId);taps.set(e.pointerId,e)};
 canvas.onpointermove=e=>{if(!taps.has(e.pointerId))return;let o=taps.get(e.pointerId);
 if(tap&&Math.hypot(e.clientX-tap[0],e.clientY-tap[1])>4)tap=null;
 if(taps.size===2){let d=distance();taps.set(e.pointerId,e);zoom=clamp(zoom*distance()/Math.max(d,1),.5,4)}
 else{yaw-=(e.clientX-o.clientX)*.009;pitch=clamp(pitch+(e.clientY-o.clientY)*.008,.025,1.559);taps.set(e.pointerId,e)}update()};
 canvas.onpointerup=e=>{if(tap)pick(e.clientX,e.clientY);tap=null;taps.delete(e.pointerId)};
 canvas.onlostpointercapture=canvas.onpointercancel=e=>{tap=null;taps.delete(e.pointerId)};
 canvas.onwheel=e=>{e.preventDefault();zoom=clamp(zoom*Math.exp(-e.deltaY*.0011),.5,4);update()};
 addEventListener('resize',update)
}
async function build(){
 if(!gl)throw Error('WebGL 2');gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);regular=program(frag);shade=program('#version 300 es\nprecision highp float;out vec4 o;void main(){o=vec4(1.);}');makeLight();
 arr=new Float32Array(Uint8Array.from(atob(art.vertices),c=>c.charCodeAt(0)).buffer);vao=makeBuffer(arr);
 let q=[];for(let [x,y]of[[-1,-1],[1,-1],[1,1],[-1,-1],[1,1],[-1,1]])q.push(x*1600,y*1600,-1.37,0,0,0,0);
 tableVA=makeBuffer(new Float32Array(q));await Promise.all(Object.keys(art.tex).map(imageTexture));art.tex={};start();ready=true;draw();window.bookReady=true
}
build().catch(e=>{$('err').textContent='This viewer needs WebGL 2. Try a browser or the supplied film.';console.error(e)});
