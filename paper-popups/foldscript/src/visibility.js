'use strict';
// Orthographic material coverage. Rasterize the actual outlines, including
// notches, without relying on colors, textures or a browser graphics context.
const {pose,cross,unit,dot}=require('./geometry');
const cameras={front:[0,1,0],back:[0,-1,0],left:[-1,0,0],right:[1,0,0],
  top:[0,0,1],bottom:[0,0,-1],oblique:[-.65,1,.68]};
function coverage(faces,direction){
  const Z=unit(direction),X=unit(cross(Z,Math.abs(Z[2])>.99?[0,1,0]:[0,0,1])),Y=cross(Z,X);
  const rows=faces.map(f=>({f,points:f.xyz.map(v=>[dot(v,X),dot(v,Y),dot(v,Z)])}));
  const flat=rows.flatMap(q=>q.points),xs=flat.map(v=>v[0]),ys=flat.map(v=>v[1]);
  const x0=Math.floor(Math.min(...xs)),y0=Math.floor(Math.min(...ys));
  const w=Math.ceil(Math.max(...xs))-x0,h=Math.ceil(Math.max(...ys))-y0;
  const z=new Float64Array(w*h).fill(-Infinity),owner=new Int16Array(w*h).fill(-1);
  for(const [id,{points}] of rows.entries()){
    const lo=Math.floor(Math.min(...points.map(v=>v[1]))),hi=Math.ceil(Math.max(...points.map(v=>v[1])));
    for(let y=lo+.5;y<hi;y++){
      const hits=[];
      for(let i=0;i<points.length;i++){
        const a=points.at(i-1),b=points[i];
        if((a[1]>y)===(b[1]>y))continue;
        const u=(y-a[1])/(b[1]-a[1]);
        hits.push([a[0]+(b[0]-a[0])*u,a[2]+(b[2]-a[2])*u]);
      }
      hits.sort((a,b)=>a[0]-b[0]);
      for(let i=0;i+1<hits.length;i+=2){
        const [a,c]=hits[i],[b,d]=hits[i+1];
        if(b-a<1e-8)continue;
        const slope=(d-c)/(b-a);
        for(let x=Math.ceil(a-.5)+.5;x<b;x++){
          const k=(y-.5-y0)*w+x-.5-x0,depth=c+(x-a)*slope;
          if(depth>z[k]){z[k]=depth;owner[k]=id;}
        }
      }
    }
  }
  const counts=new Uint32Array(faces.length),material={};
  for(let i=0;i<owner.length;i++)if(owner[i]>=0)counts[owner[i]]++;
  faces.forEach((f,i)=>{
    if(['slope','feather'].includes(f.kind))material[f.part]=(material[f.part]||0)+counts[i];
  });
  return material;
}
function visibility(m,tracks){
  const rows=[],seen=Object.fromEntries(tracks.map(t=>[t.id,[]]));
  for(let angle=0;angle<=180;angle+=15){
    const faces=pose(m,angle).filter(f=>angle>0||f.part==='BASE');
    for(const [view,direction] of Object.entries(cameras)){
      const visible=coverage(faces,direction);
      const ids=tracks.filter(t=>(visible[t.id]||0)>=Math.max(60,.05*t.area)).map(t=>t.id);
      const index=rows.length;
      for(const id of ids)seen[id].push(index);
      rows.push({angle,view,ids});
    }
  }
  function summary(indices){
    return {angles:new Set(indices.map(i=>rows[i].angle)).size,views:new Set(indices.map(i=>rows[i].view)).size,frames:indices.length};
  }
  const parts=Object.fromEntries(Object.entries(seen).map(([id,x])=>[id,summary(x)]));
  return {rows,parts,shared:(a,b)=>summary(seen[a].filter(i=>seen[b].includes(i)))};
}
module.exports={coverage,cameras,visibility};
