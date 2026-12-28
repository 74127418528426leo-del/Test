'use strict';
// Orthographic triangles with a per-pixel depth test. Same axes, lane
// spans, shafts and slab cuts as the mechanical screen.
const {solve,plus,minus,scale,norm,turn,rad}=require('./engine');
const {shafts}=require('./analysis');
const color=h=>[h>>16,(h>>8)&255,h&255],tone=(c,t)=>c.map(v=>Math.min(255,v*t));
const teal=0x126d68,orange=0xd15f35,blue=0x2169a0,gold=0xe2af52,slate=0x274250;
function view(c,angle,W,H,options={}){
  const {yaw=-25,pitch=29,zoom=1,control=false,ghost=false}=options;
  const m=solve(c,angle,control?{...c.parameters,...c.control}:c.parameters),Z=new Float32Array(W*H).fill(-1e8);
  const image=new Uint8ClampedArray(4*W*H);
  const {width:w,depth:d,spine,window:[cx,gap,reach]}=c.book;
  const ss=Math.sin(yaw*rad),cc=Math.cos(yaw*rad),a=Math.sin(pitch*rad),b=Math.cos(pitch*rad);
  const proj=([x,y,z])=>[x*cc-y*ss,(ss*x+cc*y)*a-z*b,(ss*x+cc*y)*b+z*a];
  const corners=[0,w].flatMap(x=>[[x,0,0],[x,d,0],[x,0,spine],[x,d*m.u[0],spine+d*m.u[1]]]);
  for(const l of m.bars)for(const v of [l.p,l.q])for(const x of [l.lane-l.width/2,l.lane+l.width/2])corners.push([x,...v]);
  const ext=corners.map(proj),axis=i=>ext.map(v=>v[i]),lo=i=>Math.min(...axis(i)),hi=i=>Math.max(...axis(i));
  const k=.88*zoom*Math.min(W/(hi(0)-lo(0)||1),H/(hi(1)-lo(1)||1));
  const tx=W/2-k*(hi(0)+lo(0))/2,ty=H*.49-k*(hi(1)+lo(1))/2;
  const project=P=>{const [x,y,z]=proj(P);return [tx+k*x,ty+k*y,z];};
  function pixel(i,z,C){
    if(z<Z[i]-.00001)return;
    Z[i]=z;const off=i*4;image[off]=C[0];image[off+1]=C[1];image[off+2]=C[2];image[off+3]=255;
  }
  function tri(A,B,D,C){
    const [x,y,z]=A,dx=B[0]-x,dy=B[1]-y,ex=D[0]-x,ey=D[1]-y,den=dx*ey-dy*ex;
    if(Math.abs(den)<1e-8)return;
    const left=Math.max(0,Math.floor(Math.min(x,B[0],D[0]))),right=Math.min(W,Math.ceil(Math.max(x,B[0],D[0]))),
      top=Math.max(0,Math.floor(Math.min(y,B[1],D[1]))),bottom=Math.min(H,Math.ceil(Math.max(y,B[1],D[1])));
    for(let j=top;j<bottom;j++){
      const cy=j+.5-y;let u=((left+.5-x)*ey-cy*ex)/den,v=(cy*dx-(left+.5-x)*dy)/den;
      for(let i=left;i<right;i++,u+=ey/den,v-=dy/den){
        if(u>=-1e-7&&v>=-1e-7&&u+v<=1.0000001)pixel(j*W+i,z+u*(B[2]-z)+v*(D[2]-z),C);
      }
    }
  }
  function quad(coords,h,shade=1){
    const [p,q,r,s]=coords.map(project),C=tone(color(h),shade);tri(p,q,r,C);tri(r,s,p,C);
  }
  function stroke(P,Q,h,size=.12){
    const p=project(P),q=project(Q),n=Math.max(1,Math.ceil(Math.hypot(q[0]-p[0],q[1]-p[1])*1.22)),C=color(h),r=Math.max(0,Math.floor(size*k/2));
    for(let i=0;i<=n;i++){
      const t=i/n,x=Math.floor(p[0]*(1-t)+q[0]*t),y=Math.floor(p[1]*(1-t)+q[1]*t),z=p[2]*(1-t)+q[2]*t+.034;
      for(let yy=y-r;yy<=y+r;yy++)for(let xx=x-r;xx<=x+r;xx++)
        if(xx>=0&&xx<W&&yy>=0&&yy<H)pixel(yy*W+xx,z,C);
    }
  }
  function slab(x1,x2,p,q,t,h,offset=0){
    const v=minus(q,p),e=scale(v,1/norm(v)),n=turn(e);
    const at=(x,s,r=0)=>[x,...plus(plus(p,scale(e,s)),scale(n,r+offset))];
    const len=norm(v),side=(a,b)=>[at(x1,a,b),at(x2,a,b)];
    const lower=[...side(0,-t/2),...side(len,-t/2).reverse()],upper=[...side(0,t/2),...side(len,t/2).reverse()];
    const light=.87+.13*Math.abs(n[1]*.78+n[0]*.62);
    quad(upper,h,light);quad(lower,h,light*.92);
    for(let i=0;i<4;i++)quad([lower[i],upper[i],upper[(i+1)%4],lower[(i+1)%4]],h,.64);
    return at;
  }
  const t=c.stock.paper,origin=[0,spine],cover=y=>plus(origin,scale(m.u,y)),base=slab(0,w,[0,0],[d,0],t,0xfff5df,-t/2);
  function border(at,x1,x2,len,z,h,off){
    const v=[[x1+off,off],[x2-off,off],[x2-off,len-off],[x1+off,len-off]];
    for(let i=0;i<4;i++)stroke(at(...v[i],z),at(...v.at(i-1),z),h,.19);
  }
  border(base,0,w,d,t/2,0xcba965,2.1);
  for(let x=5;x<w-2;x+=5)stroke(base(x,d-2,t/2),base(x,d-(x%10===0?4:3),t/2),0xbb9664);
  const segments=gap?[[0,cx-gap/2,0],[cx-gap/2,cx+gap/2,reach],[cx+gap/2,w,0]]:[[0,w,0]];
  for(const [a1,a2,start] of segments){
    if(ghost){
      for(const s of [start,d])stroke([a1,...cover(s)],[a2,...cover(s)],teal,.28);
      for(const x of [a1,a2])stroke([x,...cover(start)],[x,...cover(d)],teal,.28);
    }else{
      const face=slab(a1,a2,cover(start),cover(d),t,0x16535a,t/2);
      if(a2-a1>8){
        border(face,a1,a2,d-start,-t/2,0xdaaf67,2);
        border(face,a1,a2,d-start,-t/2,0x55827b,3);
        for(let x=a1+5;x<a2-4;x+=4)stroke(face(x,4,-t/2),face(x,d-start-4,-t/2),0x265d62,.1);
        // Printed sun rays on the rotating panel.
        for(let i=0;i<29;i++){
          const f=i/28,center=(a1+a2)/2;
          stroke(face(center,4,-t/2),face(a1+4+(a2-a1-8)*f,d-start-5,-t/2),i%4===0?0xcba866:0x3c7270,.15);
        }
      }
    }
  }
  for(const node of c.nodes.filter(n=>n.op==='slide')){
    const [y,z,dy,dz,lo,hi]=node.track;
    const rail=s=>[y+s*dy,z+s*dz];
    for(const x of [node.lane-node.width/2-.7,node.lane+node.width/2+.7])stroke([x,...rail(lo)],[x,...rail(hi)],teal,.48);
    for(const s of [lo,hi])stroke([node.lane-node.width/2-1,...rail(s)],[node.lane+node.width/2+1,...rail(s)],teal,.6);
  }
  const pins=c.nodes.filter(n=>n.op==='pin');
  for(const bar of m.bars){
    const i=pins.findIndex(p=>p.id===bar.b),j=pins.findIndex(p=>p.id===bar.a);
    const primary=i>=0,side=primary?i:j;
    const h=primary?[orange,blue,teal][i%3]:side>=0?0x966132:slate;
    const {p,q,lane:x,width:span,length:L}=bar;
    const at=slab(x-span/2,x+span/2,p,q,t,h);
    if(primary&&span>6&&L>6){
      border(at,x-span/2,x+span/2,L,t/2,0xffd79a,.8);
      for(let s=0;s<=14;s++){
        const f=s/14-.5;
        stroke(at(x,1,t/2),at(x+f*(span-3),L-1.2,t/2),s%2===0?0xf0c47b:0xffe8ba,.16);
      }
      stroke(at(x,1,t/2),at(x,L-1,t/2),0xffe8ba,.24);
    }else if(L>3)stroke(at(x,1,t/2),at(x,L-1,t/2),0xedc285,.27);
  }
  for(const pin of shafts(c,m)){
    const {x1,x2,point:[y,z]}=pin;
    const P=(x,i,r=.5)=>[x,y+r*Math.cos(i*Math.PI/8),z+r*Math.sin(i*Math.PI/8)];
    for(let i=0;i<16;i++){
      quad([P(x1,i),P(x2,i),P(x2,i+1),P(x1,i+1)],gold,.79+.34*Math.sin((i+1)*Math.PI/8));
      for(const x of [x1,x2])tri(project(P(x,i)),project(P(x,i+1)),project([x,y,z]),color(0x825423));
    }
  }
  return {data:image,width:W,height:H,project};
}
module.exports={view};
