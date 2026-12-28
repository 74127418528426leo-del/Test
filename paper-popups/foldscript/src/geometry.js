'use strict';
// All material coordinates are millimetres. A cut part is an atlas of rigid
// faces. Its print polygon is also its texture mask and its simulation domain.
const rad = Math.PI/180, X = [1,0,0], F = [0,1,0];
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]];
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const mul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k];
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const length=a=>Math.sqrt(dot(a,a));
const unit=a=>mul(a,1/length(a));
const rect=(x,y,w,h)=>[[x,y],[x+w,y],[x+w,y+h],[x,y+h]];
function bounds(points) {
  const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
  const x=Math.min(...xs),y=Math.min(...ys);
  return {x,y,w:Math.max(...xs)-x,h:Math.max(...ys)-y};
}
const offset=(p,d,k)=>[p[0]+d[0]*k,p[1]+d[1]*k];
const plane=(o,u,v)=>(x,y)=>add(o,add(mul(u,x),mul(v,y)));
const key=p=>p.map(x=>Math.round(x*1e6)).join(',');
function edges(poly){return poly.map((a,i)=>[a,poly[(i+1)%poly.length]]);}
function finish(part){
  const map=new Map();
  part.folds=[];
  for(const f of part.faces){
    f.part=part.id;
    for(const [a,b] of edges(f.poly)){
      const id=[key(a),key(b)].sort().join('|');
      if(key(a)===key(b))continue;
      if(map.has(id)){
        part.folds.push({a,b,panels:[map.get(id).face,f.id]});
        map.delete(id);
      } else map.set(id,{a,b,face:f.id});
    }
    f.box=bounds(f.poly);
  }
  part.cuts=[...map.values()];
  part.box=bounds(part.faces.flatMap(f=>f.poly));
  return part;
}
// Piecewise linear, x-monotone top outlines. The roof samples are shared
// by the tab validator, cut path and the 3D scene.
function profile(style){
  const curve=(n,fn)=>Array.from({length:n+1},(_,i)=>[i/n,fn(i/n)]);
  switch(style){
    case 'sky': return curve(42,t=>.405+.595*Math.sqrt(Math.max(0,1-(2*t-1)**2)));
    case 'coast': return [[0,.56],[.067,.61],[.116,.47],[.166,.45],[.185,.55],[.20,.56],
      [.202,.89],[.204,.90],[.206,.934],[.218,.935],[.24,1],[.264,.935],[.274,.934],
      [.276,.90],[.278,.89],[.28,.54],[.334,.58],[.387,.46],[.44,.42],[.53,.37],
      [.59,.41],[.62,.49],[.68,.49],[.706,.63],[.755,.77],[.784,.68],[.815,.70],
      [.833,.85],[.868,.69],[.9,.65],[.94,.74],[1,.59]];
    case 'fleet': return [[0,.54],[.08,.50],[.18,.59],[.26,.5],[.32,.55],[.35,.46],
      [.40,.49],[.47,.88],[.48,.56],[.55,.5],[.563,1],[.63,.52],[.7,.48],[.75,.57],[.84,.5],[.93,.61],[1,.53]];
    case 'ridge':return [[0,.58],[.10,.74],[.145,.66],[.235,.94],[.28,.75],[.32,.82],
      [.445,.54],[.52,.64],[.55,.60],[.64,.83],[.68,.78],[.776,1],[.838,.71],[.90,.63],[.934,.72],[1,.57]];
    case 'grove':return [[0,.68],[.05,.90],[.088,.67],[.12,.76],[.18,.58],[.26,.59],[.32,.71],
      [.395,.48],[.48,.59],[.53,.46],[.59,.58],[.63,.55],[.69,.71],[.73,.56],[.78,.63],[.83,1],[.88,.61],[.93,.78],[1,.59]];
    case 'town':return [[0,.59],[.056,.71],[.112,.58],[.114,.49],[.175,.49],[.178,.79],[.22,.94],
      [.262,.79],[.263,.56],[.34,.56],[.38,.68],[.42,.56],[.455,.53],[.458,.83],[.50,1],
      [.542,.83],[.544,.50],[.603,.50],[.606,.64],[.68,.64],[.71,.57],[.76,.78],[.80,.66],
      [.85,.66],[.92,.85],[.98,.68],[1,.68]];
    case 'chapel':return [[0,.65],[.1,.83],[.19,.54],[.274,.62],[.33,.48],[.39,.55],[.42,.70],
      [.455,.62],[.46,.75],[.50,1],[.54,.75],[.546,.62],[.58,.70],[.66,.49],[.73,.66],[.80,.61],[.90,.81],[1,.60]];
    case 'arch':return curve(28,t=>.65+.35*Math.sin(Math.PI*t));
    default:throw Error('Unknown profile '+style);
  }
}
function minHeight(wall,x,width){
  const run=wall.top;
  let h=Infinity;
  for(let i=1;i<run.length;i++){
    const [a,ha]=run[i-1],[b,hb]=run[i];
    if(b<x||a>x+width)continue;
    for(const xx of [Math.max(x,a),Math.min(x+width,b)])
      h=Math.min(h,ha+(xx-a)*(hb-ha)/(b-a));
  }
  return h;
}
function state(m,angle){
  if(!Number.isFinite(angle)||angle<0||angle>180)throw Error('Angle must be 0 to 180 degrees');
  const t=rad*angle,s=Math.sin(t/2),c=Math.cos(t/2),R=[0,Math.cos(t),Math.sin(t)];
  const q=m.walls.length?m.walls[0].d/m.drives[0].rise:0;
  const vertical=Math.sqrt(1-(q*s)**2);
  const N=[0,c*vertical-q*s*s,s*vertical+q*s*c];
  const D=[0,c*vertical+q*s*s,s*vertical-q*s*c];
  return {angle,s,c,R,N,D};
}
function vframe(v,p,side){
  const a=v.alpha*rad,g=v.gamma*rad,sa=Math.sin(a),ca=Math.cos(a);
  const λ=Math.atan2(sa*p.c,ca)+Math.acos(Math.cos(g)/Math.hypot(ca,sa*p.c));
  const U=[v.sign*Math.cos(λ),Math.sin(λ)*p.c,Math.sin(λ)*p.s];
  const leaf=side>0?F:p.R,axis=mul(X,v.sign);
  const B=add(mul(axis,ca),mul(leaf,sa)),T=add(mul(axis,-sa),mul(leaf,ca));
  const k=side*v.sign;
  return {U,B,T,uv:mul(sub(B,mul(U,Math.cos(g))),k/Math.sin(g)),
    tU:sub(mul(B,Math.cos(g)),mul(T,Math.sin(g))),
    tV:mul(add(mul(B,Math.sin(g)),mul(T,Math.cos(g))),k)};
}
function build(m){
  const part=(data,faces)=>finish({...data,faces});
  const face=(id,kind,poly,at)=>({id,kind,poly,at});
  const base=part({id:'BASE',type:'base'},[
    face('front','front',rect(0,0,m.width,m.depth),()=>plane([0,0,0],X,F)),
    face('rear','rear',rect(0,-m.depth,m.width,m.depth),p=>plane([0,0,0],X,mul(p.R,-1)))
  ]);
  const parts=[base];
  m.pads=[];
  function pad(on,id,poly,back=false){m.pads.push({on,id,poly,back});}
  for(const w of m.walls){
    const {id,x,width,d,foot,top}=w;
    const body=[[x,0],...top.map(([u,h])=>[u,-h]),[x+width,0]];
    parts.push(part(w,[
      face(id,'panel',body,p=>plane([0,d,0],X,mul(p.N,-1))),
      face(id+'f','foot',rect(x,0,width,foot),()=>plane([0,d,0],X,F))
    ]));
    pad('front',id+'f',rect(x,d,width,foot));
  }
  for(const l of [...m.drives,...m.links]){
    const {id,x,width,tab}=l,a=m.byId[l.from],b=m.byId[l.to],isLeg=l.type==='drive';
    const span=isLeg?l.rise:l.span, total=x*2+width;
    const foot=p=>isLeg?mul(p.R,a.d):add([0,a.d,0],mul(p.N,l.rise));
    const origin=p=>add([total,0,0],foot(p));
    const axis=p=>isLeg?p.D:F;
    const flip=mul(X,-1);
    parts.push(part(l,[
      face(id+'a','tab',rect(x,0,width,tab),p=>plane(origin(p),flip,isLeg?p.R:p.N)),
      face(id,isLeg?'leg':'bridge',rect(x,-span,width,span),p=>plane(origin(p),flip,mul(axis(p),-1))),
      face(id+'b','tab',rect(x,-span-tab,width,tab),p=>{
        const joint=add(origin(p),mul(axis(p),span));
        return plane(sub(joint,mul(p.N,span)),flip,mul(p.N,-1));
      })
    ]));
    if(isLeg)pad('rear',id+'a',rect(x,-a.d-tab,width,tab));
    else pad(a.id,id+'a',rect(x,-l.rise-tab,width,tab));
    pad(isLeg?a.id:b.id,id+'b',rect(x,-l.rise-tab,width,tab),true);
  }
  for(const v of m.wings){
    const {id,x,sign,ray,ridge,tab}=v,g=v.gamma*rad;
    const O=[0,0],T=[ridge,0],origin=[x,0,0],faces=[];
    for(const side of [1,-1]){
      const k=side*sign,b=[Math.cos(g),k*Math.sin(g)],d=[-Math.sin(g),k*Math.cos(g)];
      const P=offset(O,b,4),Q=offset(O,b,ray-2),suffix=side>0?'a':'b';
      faces.push(face(id+suffix,'wing',[O,T,offset(O,b,ray),Q,P],p=>{
        const fr=vframe(v,p,side);return plane(origin,fr.U,fr.uv);
      }));
      const net=[P,Q,offset(Q,d,tab),offset(P,d,tab)];
      const f=face(id+suffix+'t','vtab',net,p=>{
        const fr=vframe(v,p,side);return plane(origin,fr.tU,fr.tV);
      });
      faces.push(f);
      const flat=f.at(state(m,180));
      pad(side>0?'front':'rear',f.id,net.map(pt=>flat(...pt).slice(0,2)));
    }
    parts.push(part(v,faces));
  }
  m.parts=parts;
  m.faces=parts.flatMap(p=>p.faces);
  return m;
}
function pose(m,angle){
  const p=state(m,angle);
  return m.faces.map(f=>{
    const at=f.at(p),o=at(0,0),u=sub(at(1,0),o),v=sub(at(0,1),o);
    return {id:f.id,kind:f.kind,part:f.part,poly:f.poly,box:f.box,xyz:f.poly.map(pt=>at(...pt)),o,u,v,at};
  });
}
module.exports={finish,rad,X,F,add,sub,mul,dot,cross,length,unit,rect,bounds,offset,plane,profile,minHeight,state,vframe,build,pose};
