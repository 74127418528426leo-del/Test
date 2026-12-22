// The same ideal geometry as model.py. No external libraries.
const rad = Math.PI/180;
const V=[['Acute',20,35],['Right',30,45],['Obtuse',40,65],['Diagonal lift',45,90]];
const roofs=[['Symmetric',14,14,40,40],['Asymmetric',12,18,36,30]];
const add=(a,b)=>a.map((v,i)=>v+b[i]), sub=(a,b)=>a.map((v,i)=>v-b[i]);
const mul=(a,k)=>a.map(v=>v*k), dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const norm=a=>Math.sqrt(dot(a,a)), cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function points(mode,i,t){
 if(mode==='v'){
  let [,aa,gg]=V[i],a=aa*rad,g=gg*rad,A=[Math.cos(a),Math.sin(a),0],
   B=[Math.cos(a),Math.sin(a)*Math.cos(t),Math.sin(a)*Math.sin(t)];
  let n=cross(A,B);n=norm(n)>1e-10?mul(n,1/norm(n)):[Math.sin(a),-Math.cos(a),0];
  let w=mul(add(A,B),Math.cos(g)/(1+dot(A,B)));
  let U=sub(w,mul(n,Math.sqrt(Math.max(0,1-dot(w,w)))));
  return {O:[0,0,0],A:mul(A,36),B:mul(B,36),C:mul(U,49)};
 }
 if(mode==='roof'){
  let [,a,b,c,d]=roofs[i],A=[a,0],B=[b*Math.cos(t),b*Math.sin(t)],v=sub(B,A),l=norm(v),C;
  if(l<1e-10)C=[a+c,0];
  else {let e=mul(v,1/l),s=(c*c-d*d+l*l)/(2*l),h=Math.sqrt(Math.max(0,c*c-s*s));
   C=add(A,add(mul(e,s),mul([e[1],-e[0]],h)));}
  return {A,B,C};
 }
 let b=12,d=20,h=44,s=Math.sin(t/2),c=Math.cos(t/2),ny=-b/h*s,nz=Math.sqrt(1-ny*ny),
  k=s*ny+c*nz,m=s*nz-c*ny;
 return {A:[b,0],B:[b+d,0],C:[b+h*k,h*m],D:[b+d+h*k,h*m],R:[b*Math.cos(t),b*Math.sin(t)]};
}
if(typeof module!=='undefined' && module.exports) module.exports={points,V,roofs};
if(typeof document!=='undefined'){
 const sel=document.querySelector('#mode'),ang=document.querySelector('#angle'),canvas=document.querySelector('canvas'),
  ctx=canvas.getContext('2d'),read=document.querySelector('#read'),desc=document.querySelector('#desc');
 const options=[...V.map((v,i)=>['v',i,v[0]+' V-fold']),...roofs.map((v,i)=>['roof',i,v[0]+' roof']),['box',0,'Driven box tunnel']];
 options.forEach(([m,i,n],k)=>sel.add(new Option(n,k)));
 let yaw=-.65,pitch=.52,drag=null;
 function draw(){
  const [mode,i,name]=options[+sel.value],t=+ang.value*rad,p=points(mode,i,t),faces=[],labels=[];
  const addFace=(v,c)=>faces.push([v,c]);
  const front=(x,y)=>[x,y,0],rear=(x,b)=>[x,b*Math.cos(t),b*Math.sin(t)];
  const xmin=mode==='v'?-20:-10,xmax=mode==='v'?75:85,depth=mode==='v'?70:90;
  addFace([front(xmin,0),front(xmax,0),front(xmax,depth),front(xmin,depth)],'#e6d1ab');
  addFace([rear(xmin,0),rear(xmax,0),rear(xmax,depth),rear(xmin,depth)],'#c9b591');
  if(mode==='v'){
   addFace([p.O,p.A,p.C],'#b84c61');addFace([p.O,p.C,p.B],'#e57d75');
   for(let k of ['O','A','B','C'])labels.push([p[k],k]);
  }else{
   const width=mode==='roof'?45:68;
   const ext=(x,q)=>[x,q[0],q[1]];
   function strip(a,b,col,l=0,r=width){addFace([ext(l,a),ext(r,a),ext(r,b),ext(l,b)],col)}
   strip(p.A,p.C,'#bd5263');
   if(mode==='roof')strip(p.C,p.B,'#eb9477');
   else {strip(p.C,p.D,'#e9a85d');strip(p.D,p.B,'#597f80');strip(p.R,p.C,'#e7c672',16,24);}
   for(let k of Object.keys(p))labels.push([ext(0,p[k]),k]);
  }
  const cy=12,cz=16,cx=mode==='v'?18:30;
  function proj(v){
   let x=v[0]-cx,y=v[1]-cy,z=v[2]-cz;
   let u=x*Math.cos(yaw)-y*Math.sin(yaw),d=x*Math.sin(yaw)+y*Math.cos(yaw);
   return [u,d*Math.sin(pitch)-z*Math.cos(pitch),d*Math.cos(pitch)+z*Math.sin(pitch)];
  }
  const scale=Math.min(canvas.width/160,canvas.height/135);
  const scr=v=>{let [x,y,z]=proj(v);return [canvas.width/2+x*scale,canvas.height/2+y*scale,z]};
  ctx.clearRect(0,0,canvas.width,canvas.height);
  faces.sort((a,b)=>a[0].reduce((s,v)=>s+proj(v)[2],0)/a[0].length-b[0].reduce((s,v)=>s+proj(v)[2],0)/b[0].length);
  for(let [vs,col] of faces){ctx.beginPath();vs.forEach((v,j)=>{let [x,y]=scr(v);j?ctx.lineTo(x,y):ctx.moveTo(x,y)});
   ctx.closePath();ctx.fillStyle=col;ctx.fill();ctx.strokeStyle='#573e38';ctx.lineWidth=1.5;ctx.stroke();}
  if(document.querySelector('#labels').checked){
   ctx.font='bold 16px system-ui';for(let [v,l] of labels){let [x,y]=scr(v);ctx.fillStyle='#fffaf0';ctx.beginPath();ctx.arc(x,y,9,0,2*Math.PI);ctx.fill();ctx.fillStyle='#283843';ctx.fillText(l,x+10,y-5);}
  }
  read.textContent=ang.value+'°';desc.textContent=name+' · Ideal hinged geometry, zero paper thickness.';
 }
 for(let e of [sel,ang,document.querySelector('#labels')])e.addEventListener('input',draw);
 canvas.addEventListener('pointerdown',e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId)});
 canvas.addEventListener('pointermove',e=>{if(!drag)return;yaw+=(e.clientX-drag[0])*.009;pitch=Math.max(.1,Math.min(1.4,pitch+(e.clientY-drag[1])*.009));drag=[e.clientX,e.clientY];draw()});
 for(let s of ['pointerup','pointercancel'])canvas.addEventListener(s,()=>drag=null);
 draw();
}
