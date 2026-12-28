'use strict';
const {bounds}=require('./geometry');
const esc=s=>String(s).replace(/[&<>"']/g,a=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[a]));
const num=x=>Number(x.toFixed(4));
const pts=poly=>poly.map(([x,y])=>num(x)+','+num(y)).join(' ');
const box=(x,y,w,h,fill,more='')=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="'+fill+'" '+more+'/>';
const line=(x,y,X,Y,color,w=.25,extra='')=>'<path d="M'+x+' '+y+'L'+X+' '+Y+'" stroke="'+color+'" stroke-width="'+w+'" '+extra+'/>';
const path=(d,fill,stroke='none',w=.25,extra='')=>'<path d="'+d+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+w+'" '+extra+'/>';
const circle=(x,y,r,fill,more='')=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+fill+'" '+more+'/>';
function label(x,y,s,z,fill,anchor='middle',more=''){
  return '<text x="'+x+'" y="'+y+'" font-size="'+z+'" font-family="DejaVu Sans, sans-serif" text-anchor="'+anchor+'" fill="'+fill+'" '+more+'>'+esc(s)+'</text>';
}
function group(t,s){return '<g transform="'+t+'">'+s+'</g>';}
const paint={
  midnight:['#0a1639','#22316b','#47529d','#f19479','#ff6547','#ffc66c','#fff2c3','#0e4164','#087b94','#51d2cf'],
  dawn:['#391837','#79345c','#d76167','#ffbc75','#ef423b','#ffd171','#fff7d4','#3c345e','#7967a8','#fdc49b'],
  jade:['#062933','#0c424a','#137c78','#efab78','#f45f45','#ffd881','#fff3c7','#0c4349','#148477','#85d7a2'],
  violet:['#1d103e','#42266d','#7c4ab1','#fe85a8','#f6577e','#ffc882','#fff5cc','#282256','#3e62ab','#70dbed']
};
function palette(m){
  const [deep,navy,sky,haze,red,gold,ivory,sea,blue,foam]=paint[m.color];
  return {deep,navy,sky,haze,red,gold,ivory,sea,blue,foam};
}
function gradient(id,colors){
  return '<linearGradient id="'+id+'" x1="0" y1="0" x2="0" y2="1">'+colors.map((c,i)=>
    '<stop offset="'+(i/(colors.length-1))+'" stop-color="'+c+'"/>').join('')+'</linearGradient>';
}
function random(seed){
  let n=seed;
  return ()=>{n=n*16807%2147483647;return n/2147483647;};
}
function star(x,y,r,c){
  return group('translate('+x+' '+y+') scale('+r+')',path('M0 -1.55 Q.12 -.12 .95 0 Q.12 .12 0 1.55 Q-.12 .12 -.95 0 Q-.12 -.12 0 -1.55',c));
}
function fir(x,y,h,color,accent){
  return group('translate('+x+' '+y+') scale('+h/20+')',path('M-1 0V-3L-6 -2L-3 -7L-5 -6L-2 -12L-3 -11L0 -20L3 -11L2 -12L5 -6L3 -7L6 -2L1 -3V0Z',color)+
    path('M0 -19L-3 -11L-1.6 -12L-5 -6L-2.2 -7.2L-6 -2L0 -4Z',accent,'none',0,'opacity=".4"'));
}
function home(x,y,w,h,c,roof,wall,random){
  let s=box(x,y-h,w,h,wall)+path('M'+(x-1)+' '+(y-h)+'l'+(w/2+1)+' -'+w*.38+'l'+(w/2+1)+' '+w*.38+'z',roof);
  for(let j=0;j<Math.floor(h/3.4);j++)for(let i=x+1;i<x+w-1.5;i+=2.45)
    s+=box(i,y-h+1+j*3.3,1.05,1.7,random()<.7?c.gold:c.deep);
  return s;
}
function ripples(n,seed,w,h,y,c){
  const r=random(seed);let s='';
  for(let i=0;i<n;i++){
    const a=r()*w,b=y+r()*h;
    s+=line(num(a),num(b),num(a+1+r()*8),num(b),i%6?c.foam:c.gold,num(.15+r()*.38),'opacity="'+num(.21+r()*.45)+'"');
  }
  return s;
}
function sky(c,id){
  const r=random(901),u=114,v=23;
  let a=gradient(id,[c.deep,c.navy,c.sky,c.haze,c.gold])+box(0,0,180,65,'url(#'+id+')');
  for(let i=0;i<185;i++){
    const x=num(r()*180),y=num(r()*44);
    a+=i%12?circle(x,y,num(.1+r()*.36),i%3?c.ivory:c.gold):star(x,y,1.6,c.ivory);
  }
  for(const R of [15,18,22,27])a+=circle(u,v,R,'none','stroke="'+c.gold+'" stroke-width=".18" opacity=".62"');
  for(let i=0;i<60;i++)a+=group('rotate('+(6*i)+' '+u+' '+v+')',line(u,9.7,u,i%5?7.2:4.3,c.gold,.25));
  a+=circle(u,v,12.7,c.gold)+circle(u,v,11.8,c.ivory)+circle(109,19,6,'#fffdf2','opacity=".6"');
  for(const [x,y,w] of [[24,30,38],[38,34,44],[86,31,21],[119,28,28],[129,34,43],[70,19,22]]){
    a+=group('translate('+x+' '+y+') scale('+w/40+' 1)',path('M0 0 Q10 -1 14 -1.2 Q18 -5 24 -2 Q26 -2.5 30 -1L40 0Z',c.haze,'none',0,'opacity=".84"')+line(8,1,36,1,c.gold,.35));
  }
  a+=path('M0 51L22 33L32 42L46 31L62 43L76 37L89 43L101 39L114 43L137 32L149 36L164 29L180 44V74H0Z',c.sky);
  for(const [x,y,w] of [[18,34,35],[60,37,52],[93,41,22],[144,29,33],[169,36,39]]){
    a+=path('M'+(x-w)+' 56L'+x+' '+y+'L'+(x+w)+' 56Z',c.navy);
    a+=path('M'+x+' '+y+'l-4 11 8 -1 6 7 '+(w-10)+' '+(40-y)+'Z',c.sea);
    a+=path('M'+x+' '+y+'l-9 '+num((56-y)*9/w)+' 6 -.5 2 1 1 -1 5 1.2Z',c.haze);
  }
  a+=box(0,51,180,24,c.blue)+ripples(120,13,180,22,51,c);
  for(let i=0;i<17;i++)a+=line(108+r()*6,51+i,120-r()*5,51+i,c.gold,.54);
  for(const [x,y,z] of [[69,23,1.3],[80,26,.85],[74,29,.7]])a+=group('translate('+x+' '+y+') scale('+z+')',path('M-3 -1Q-1 -1 0 1Q1 -1 3 -1Q1.5 -.2 0 2Q-1.5 0 -3 -1',c.ivory));
  return a;
}
function coast(c){
  const r=random(39);
  let a=box(0,0,180,55,c.sea)+path('M0 7L10 20L26 29L41 18L63 22L80 29L89 37L115 27L132 10L152 5L180 19V48H0Z',c.blue);
  for(let i=0;i<34;i++){
    const x=r()*180;a+=fir(x,39,9+r()*21,c.sea,c.foam);
  }
  a+=path('M0 33L22 29L37 23L47 26L72 31L90 38L128 28L139 23L164 16L180 21V53H0Z',c.deep);
  for(let i=0;i<23;i++){
    const x=r()*180;a+=fir(x,42,10+r()*15,c.deep,c.blue);
  }
  for(const [x,y,w,h] of [[4,35,13,8],[17,36,10,6],[58,35,12,7],[69,38,9,6],[112,37,11,7],[124,33,12,8],[140,33,16,10],[157,32,10,7],[166,32,11,8]]){
    a+=home(x,y,w,h,c,c.red,r()>.4?c.ivory:c.navy,r);
  }
  a+=path('M34 30L37 9L49 9L53 30Z',c.ivory);
  a+=path('M36.7 11H49.6L50.4 16H36ZM35.5 20H51L52 25H34.8Z',c.red);
  a+=path('M46 9H49L53 30H48Z',c.deep,'none',0,'opacity=".28"');
  a+=box(35,7,17,2,c.deep)+box(37,3,13,4,c.gold);
  for(let x=37;x<=50;x+=3)a+=box(x,3,.65,4,c.deep);
  a+=path('M33 4L43 0L54 4Z',c.red)+box(42,13,1.9,2.4,c.deep)+box(42,22,1.9,2.4,c.deep);
  a+=home(47,31,11,7,c,c.red,c.ivory,r)+path('M0 39 L11 35 L26 38 L35 30 L54 29 L63 36 L83 42 L125 37 L145 31 L165 27 L180 32V55H0Z',c.navy);
  for(let i=0;i<85;i++)a+=circle(r()*180,37+r()*8,r()*.68,c.gold);
  return a+box(0,44,180,12,c.blue)+ripples(70,21,180,11,44,c);
}
function fleet(c){
  let a=box(0,0,180,35,c.blue)+path('M0 17Q24 9 42 16T85 17T129 16T180 16V34H0Z',c.sea);
  for(const [x,y,z] of [[85,4,.74],[101,0,1],[37,13,.48],[141,13,.46]]){
    a+=group('translate('+x+' '+y+') scale('+z+')',path('M0 0L-1 17H-13Z',c.ivory)+path('M1 3L2 17H11Z',c.red)+
      line(0,0,0,20,c.gold,.55)+path('M-14 18Q-3 20 13 18L9 22H-9Z',c.deep)+line(-9,21,9,21,c.gold,.62));
  }
  for(let j=0;j<3;j++){
    const y=19+j*5;
    let d='M-5 '+y;
    for(let x=0;x<=185;x+=30)d+='q7 -4 15 0t15 0';
    a+=path(d+'V35H-5Z',[c.blue,c.sea,c.navy][j],j===1?c.gold:c.foam,.5);
  }
  return a+ripples(85,29,180,11,22,c);
}
function landscape(style,c){
  const r=random(493);let a=box(0,0,180,56,c.sea);
  if(style==='ridge'){
    a+=box(0,0,180,56,c.sky);
    for(const [x,y,w] of [[0,15,40],[18,14,39],[42,3,45],[76,19,29],[115,9,37],[140,0,39],[174,13,30]]){
      a+=path('M'+(x-w)+' 48L'+x+' '+y+'L'+(x+w)+' 48Z',c.navy);
      a+=group('translate('+x+' '+y+')',path('M0 0L-5 16L4 13L2 24L18 35H32Z',c.blue)+path('M0 0L-15 18L-4 12L1 16L3 10L11 13Z',c.ivory));
    }
    a+=path('M0 25Q45 48 90 39T180 29V55H0Z',c.sea);
  } else if(style==='arch'){
    a+=box(0,0,180,55,c.navy);
    for(let x=1;x<180;x+=16){
      a+=path('M'+x+' 55v-20a7 8 0 0 1 14 0v20Z',c.deep,c.gold,.6);
      a+=circle(x+7,22,1,c.gold);
    }
    for(let i=0;i<4;i++)a+=line(0,14+i,180,14+i,c.gold,.3);
  } else if(style==='town'){
    a+=box(0,0,180,55,c.navy);
    for(let i=0;i<13;i++)a+=home(i*15-3,43,14,17+r()*20,c,c.red,[c.sea,c.sky,c.blue][i%3],r);
    a+=home(82,43,16,35,c,c.gold,c.ivory,r)+circle(90,14,5,c.deep)+circle(90,14,4,c.gold)+path('M90 11V14L93 15','none',c.deep,1);
    for(let x=0;x<180;x+=9)a+=home(x,53,9,9+r()*8,c,c.haze,c.deep,r);
  }
  if(style!=='arch'&&style!=='town'){
    for(let i=0;i<63;i++){
      const x=r()*180,h=10+r()*36;
      a+=fir(x,45,h,i%2?c.deep:c.navy,i%2?c.blue:c.foam);
    }
    if(style==='chapel'){
      a+=home(69,41,42,20,c,c.red,c.ivory,r)+box(83,12,14,28,c.ivory)+path('M82 13L90 0L98 13Z',c.gold);
      a+=path('M90 14V26M86 18H94','none',c.red,2)+path('M84 42V34a6 7 0 0 1 12 0V42Z',c.deep);
    }else if(style==='grove')a+=home(65,43,28,12,c,c.red,c.ivory,r);
    a+=path('M0 38Q42 42 87 45T180 30V56H0Z',c.blue)+path('M0 47Q80 40 100 49T180 37V56H0Z',c.sea);
    for(let i=0;i<95;i++)a+=circle(r()*180,42+r()*12,.3+r()*.63,i%3?c.gold:c.red);
  }
  return a;
}
function baseArt(m,c,side,id){
  const w=m.width,d=m.depth,front=side==='front',y=front?0:-d;
  const dark=front?c.sea:c.navy;
  let art=gradient(id,front?[c.blue,c.sea,c.deep]:[c.deep,dark,c.blue])+box(0,y,w,d,'url(#'+id+')');
  const r=random(342);
  art+=ripples(Math.round(w*1.5),front?17:41,w,d*.72,front?0:-d*.72,c);
  for(let j=0;j<2;j++){
    let s='';
    for(let i=0;i<5;i++){
      const t=3+i*1.22;
      s+=path('M'+t+' 0V'+(d-12)+' Q'+t+' '+(d-t)+' 16 '+(d-t)+'H'+(w*.21), 'none',i%2?c.foam:c.gold,.29);
    }
    for(let i=0;i<12;i++)s+=star(7+r()*w*.18,d*.5+r()*d*.39,.48+r()*1.1,i%3?c.gold:c.foam);
    art+=group('translate('+(j?w:0)+' 0) scale('+(j?-1:1)+' '+(front?1:-1)+')',s);
  }
  if(front){
    art+=star(w/2,d-25,2.25,c.gold)+line(w*.29,d-25,w*.47,d-25,c.gold,.26)+line(w*.53,d-25,w*.71,d-25,c.gold,.26);
    art+=label(w/2,d-13.4,m.title,Math.min(8.5,w*.86/(m.title.length*.78)),c.ivory,'middle','style="font-family:DejaVu Serif,serif"');
    art+=label(w/2,d-6.5,m.text,Math.min(3.2,w*.67/(m.text.length*.69)),c.gold);
  }else{
    for(let i=0;i<155;i++)art+=star(r()*w,-r()*d,r()*.96,c.gold);
    for(let j=0;j<5;j++)art+=path('M0 '+(-d+9+j*2)+'Q'+w/2+' '+(-d-3+j*2)+' '+w+' '+(-d+9+j*2),'none',j%2?c.blue:c.gold,.28);
  }
  return art;
}
function enamel(part,f,c,id){
  const b=f.box,w=b.w,h=b.h,n=Math.max(1,Math.round(w/(h*.72)));
  const hot=part.port==='inside'||part.port==='fore';
  const v=hot?[c.red,c.haze,c.gold]:[c.blue,c.foam,c.sky],u=w/n;
  const sky=id+'sky',gem=id+'gem';
  let s=gradient(sky,[c.deep,c.navy,v[0],c.deep])+gradient(gem,[v[1],v[0],c.deep])+
    box(0,0,w,h,'url(#'+sky+')');
  for(let i=0;i<n;i++){
    let glass=path('M1 54V24 Q1 11 18 2 Q35 11 35 24V54Z',c.deep,c.gold,.42)+
      path('M3 53V25 Q3 12 18 5 Q33 12 33 25V53Z','url(#'+gem+')',v[1],.43)+
      path('M18 5 L22 23 L18 49 L14 23Z',v[0],c.gold,.45);
    for(const j of [-1,1]){
      glass+=group('translate(18 0) scale('+j+' 1)',
        path('M0 49Q-1 30 -12 19 Q-16 36 0 49Z',v[2],c.gold,.42)+
        path('M0 49Q-5 38 -11 25 Q-11 39 0 49Z',v[0],c.ivory,.31)+
        path('M-2 50Q-9 45 -14 35L-14 52Z',c.deep,c.gold,.38)+
        path('M-16 18Q-14 10 -5 6L-16 2Z',v[0],c.gold,.34)+star(-10,44,1.65,c.ivory)+star(-8,15,.98,c.ivory));
    }
    glass+=circle(18,23,8.2,c.navy,'stroke="'+c.gold+'" stroke-width=".55"');
    for(let p=0;p<8;p++)glass+=group('translate(18 23) rotate('+(p*45)+')',
      path('M0 0Q-4 -4 0 -7Q4 -4 0 0Z',p%2?v[1]:v[0],c.gold,.32));
    glass+=circle(18,23,2.4,c.gold)+star(18,23,1.4,c.deep)+star(18,9,1.45,c.ivory)+line(0,55,36,55,c.gold,.5);
    s+=group('translate('+u*i+' 0) scale('+u/36+' '+h/56+')',glass);
  }
  if(f.id.endsWith('r'))s=group('translate('+w+' '+h+') rotate(180)',s);
  return group('translate('+b.x+' '+b.y+')',s);
}
function horizon(m,part,f,c,id){
  const {x,y,w,h}=f.box;
  const sun=part.port==='fore'?c.haze:c.gold;
  let s=gradient(id,[c.deep,c.sky,c.haze])+box(0,0,200,56,'url(#'+id+')');
  const rand=random(561);
  for(let j=0;j<62;j++)s+=star(200*rand(),rand()*36,.23+rand()*.78,c.ivory);
  if(m.theme==='city'){
    s+=circle(100,24,18,sun)+circle(105,21,15.6,c.navy);
    for(let j=0;j<9;j++){
      s+=path('M0 '+(4+j*4)+'Q50 '+(42-j*4)+' 100 '+(36+j*2)+'T200 '+(3+j*4),'none',j%2?c.foam:c.gold,.42);
      const u=12+22*j,v=16+(1+Math.cos(j*1.58))*8;
      s+=line(u,0,u,v,c.gold,.36)+circle(u,v,3.4,c.deep,'stroke="'+c.gold+'" stroke-width=".65"')+star(u,v,1.85,c.ivory);
    }
    s+=star(106,21,6,c.gold);
  }else if(m.theme==='chapel'){
    s+=circle(100,22,18,c.gold)+circle(100,22,15,c.red);
    for(const j of [-1,1]){
      let flame='';
      for(let k=0;k<11;k++){
        const a=97-k*6,b=3+k*4;
        flame+=path('M0 52 Q18 '+(10+k*3)+' '+a+' '+b+' Q'+(a-15)+' '+(b+20)+' 0 52Z',k%2?c.red:c.haze,c.ivory,.49);
        flame+=path('M1 52 Q35 '+(17+k*4)+' '+(a-4)+' '+(b+3),'none',c.gold,.71);
      }
      s+=group('translate(100 0) scale('+j+' 1)',flame);
    }
    s+=path('M100 54 Q91 40 97 21 Q99 14 108 19 L102 20 Q109 40 100 54Z',c.navy,c.gold,1.3)+star(100,30,3,c.ivory);
  }else{
    s+=circle(103,26,16,sun);
    for(let j=0;j<4;j++){
      const v=18+j*9,phase=part.l*.8+j*16;
      let d='M-10 60L-10 '+v;
      for(let t=-10;t<=210;t+=4)d+='L'+t+' '+(v+(5-j*.63)*Math.sin((t+phase)/11)+2*Math.cos((t+phase)/6));
      s+=path(d+'V60Z',[c.navy,c.sky,c.blue,c.sea][j],j%2?c.foam:c.gold,.62);
    }
    for(let j=0;j<55;j++){const t=rand()*200,v=35+rand()*18;s+=line(t,v,t+6*rand(),v,c.gold,.34);}
    for(let j=0;j<5;j++)s+=group('translate('+(24+35*j)+' 0)',path('M-10 35L9 35L5 39H-6Z',c.deep,c.gold,.4)+path('M0 34V14L-8 34Z M2 34V19L9 34Z',c.ivory,c.gold,.46));
  }
  s+=box(1,1,198,54,'none','stroke="'+c.gold+'" stroke-width=".65"');
  if(f.id.endsWith('r'))s=group('translate(200 56) rotate(180)',s);
  return group('translate('+x+' '+y+') scale('+w/200+' '+h/56+')',s);
}
function pinion(part,f,c,id){
  const [,T]=f.poly,E=f.poly.at(-3),tip=part.ridge>=50,front=f.id.endsWith('a');
  const [light,mid,dark]=tip?[c.gold,c.red,c.navy]:[c.foam,c.blue,c.deep];
  let s=gradient(id,[c.deep,dark,mid,light])+box(0,0,100,100,'url(#'+id+')');
  for(let j=0;j<11;j++){
    const t=j/10,x=100*(1-t)*(1+.52*t),y=100*t*(1+.52*(1-t));
    s+=path('M0 0 Q'+(x*.45+4)+' '+(y*.6+5)+' '+x+' '+y,'none',j%2?c.ivory:c.gold,j%2?.5:.95);
    if(j&&j<10)s+=circle(x*.92,y*.92,j%2?1.65:2.15,c.ivory);
  }
  s+=path('M2 2Q26 86 69 69Q84 25 2 2Z',dark,c.gold,1.2)+
    path('M5 5Q35 77 63 63Q77 35 5 5Z',mid,c.ivory,.8)+
    path('M13 13Q37 69 61 61Q69 37 13 13Z',light,c.gold,.75)+
    path('M18 18Q52 70 59 54Q55 40 18 18Z',front?c.foam:c.haze,c.ivory,.75)+
    circle(51,51,11.5,c.deep,'stroke="'+c.ivory+'" stroke-width="1.2"')+
    circle(51,51,7.8,tip?c.blue:c.red)+star(51,51,5.3,c.ivory)+star(28,28,2.1,c.ivory)+
    path('M0 100Q76 76 100 0 L0 0Z','none',c.gold,2.9)+path('M0 96Q73 73 96 0','none',c.ivory,.8);
  return group('matrix('+[T[0]/100,0,E[0]/100,E[1]/100,0,0].join(' ')+')',s);
}
function art(m,part,f,id){
  const c=palette(m),b=f.box;
  if(part.type==='base')return baseArt(m,c,f.kind,id);
  if(f.kind==='slope')return m.theme==='harbor'?enamel(part,f,c,id):horizon(m,part,f,c,id);
  if(f.kind==='feather')return pinion(part,f,c,id);
  if(f.kind==='panel'){
    const st=part.style,h=st==='sky'?74:st==='fleet'?34:55;
    const art=st==='sky'?sky(c,id):st==='coast'?coast(c):st==='fleet'?fleet(c):landscape(st,c);
    return group('translate('+part.x+' '+(-part.height)+') scale('+part.width/180+' '+part.height/h+')',art)+
      path('M'+pts(f.poly.slice(1,-1)),'none',c.gold,.75);
  }
  if(f.kind==='wing'){
    const [O,T,E]=f.poly;
    let s=box(b.x,b.y,b.w,b.h,c.sea);
    const v=E[1]>0?1:-1;
    s+=path('M0 0L'+(T[0]*.51)+' '+(v*2)+'L'+pts([E])+'Z',c.blue);
    for(let i=0;i<9;i++){
      const z=(i+1)/10;
      s+=line(T[0]*z,0,E[0]*z,E[1]*z,i%3?c.foam:c.gold,.32);
    }
    return s+path('M'+pts([O,T,E])+'Z','none',c.gold,.76)+star(T[0]*.59,E[1]*.19,2,c.ivory);
  }
  let s=box(b.x,b.y,b.w,b.h,f.kind==='leg'?c.navy:c.sea);
  for(let k=b.x+1;k<b.x+b.w;k+=3.5)s+=line(k,b.y,k,b.y+b.h,c.blue,.5);
  return s;
}
function surface(m,p,f,id){
  return '<defs><clipPath id="clip'+id+'"><polygon points="'+pts(f.poly)+'"/></clipPath></defs><g clip-path="url(#clip'+id+')">'+art(m,p,f,'g'+id)+'</g>';
}
function svg(w,h,x,y,body,unit='mm'){
  return '<svg xmlns="http://www.w3.org/2000/svg" width="'+num(w)+unit+'" height="'+num(h)+unit+'" viewBox="'+[x,y,w,h].map(num).join(' ')+'">'+body+'</svg>';
}
function texture(m,p,f){
  const b=f.box;
  return svg(b.w,b.h,b.x,b.y,surface(m,p,f,'surface'));
}
module.exports={num,esc,pts,box,line,path,circle,label,group,palette,surface,texture,svg,star};
