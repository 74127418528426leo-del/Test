'use strict';
const {solve,check}=require('./engine');
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
function pattern(c,format='Letter'){
  check(['Letter','A4'].includes(format),'Use Letter or A4.');
  const [W,H]=format==='Letter'?[279.4,215.9]:[297,210];
  const m=solve(c,0),{width:w,depth:d,window:[x,g,l],spine,deck}=c.book;
  const line=(a,b,u,v,color='#163648',extra='')=>'<path stroke="'+color+'" '+extra+' d="M'+a+' '+b+'L'+u+' '+v+'"/>';
  const text=(a,b,v,size=3,weight=400)=>'<text x="'+a+'" y="'+b+'" font-size="'+size+'" font-weight="'+weight+'" fill="#173748" stroke="none">'+esc(v)+'</text>';
  const circ=(x,y,r)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'"/>';
  const items=[];
  for(const cover of [false,true]){
    let body='<path stroke="#b63743" d="M0 0'+(cover&&g?' H'+(x-g/2)+' V'+l+' H'+(x+g/2)+' V0':'')+' H'+w+' V'+d+' H0 Z"/>';
    const note=cover?'Rotating leaf · axis '+spine+' mm high':'Fixed leaf · pivot height '+deck+' mm';
    body+=text(0,-4,note,3,700);
    for(const n of c.nodes){
      if(['page','anchor'].includes(n.op)&&cover===(n.op==='page')){
        const y=c.parameters[n.at],ax=m.bars.filter(b=>b.a===n.id||b.b===n.id);
        for(const b of ax){
          const half=b.width/2;
          const spans=cover&&g&&y<l&&Math.abs(x-b.lane)<(g+b.width)/2?[[x-g/2-2,x-g/2],[x+g/2,x+g/2+2]]:[[b.lane-half,b.lane+half]];
          for(const [a,e] of spans)body+=line(a,y,e,y,'#8a5127','stroke-width=".45"');
          body+=text(spans[0][0],y+3.4,n.id,2.6,700);
        }

      }
      if(n.op==='slide'&&!cover){
        const [y,z,dy,dz,lo,hi]=n.track;
        body+=line(n.lane,y+dy*lo,n.lane,y+dy*hi,'#067764','stroke-dasharray="1.6 1" stroke-width=".45"');
        body+=text(n.lane+1,y+dy*lo+3,n.id,2.4);
      }
    }
    items.push({w:w+14,h:d+15,svg:body});
  }
  for(const b of m.bars){
    const L=b.length,outer=L+8;
    let bdy='<rect stroke="#b63743" width="'+outer+'" height="8" rx="4"/>';
    for(const p of [4,4+L])bdy+=circ(p,4,.5)+line(p-1.7,4,p+1.7,4)+line(p,2.3,p,5.7);
    bdy+=text(0,-3,b.id+'   '+L+' mm',2.8,700)+text(0,12,'x '+b.lane+'  band '+b.width,2.6);
    items.push({w:Math.max(44,outer+5),h:24,svg:bdy});
  }
  const sheets=[];let xx=13,yy=39,rowH=0,content='';
  for(const item of items){
    if(xx+item.w>W-10){yy+=rowH;xx=13;rowH=0;}
    if(yy+item.h>H-28){sheets.push(content);xx=13;yy=39;rowH=0;content='';}
    content+='<g transform="translate('+xx+' '+yy+')">'+item.svg+'</g>';
    xx+=item.w;rowH=Math.max(item.h,rowH);
  }
  sheets.push(content);
  return sheets.map((s,i)=>'<svg xmlns="http://www.w3.org/2000/svg" width="'+W+'mm" height="'+H+'mm" viewBox="0 0 '+W+' '+H+'"><g font-family="Arial,sans-serif" stroke="#193745" stroke-width=".2" fill="none">'+
    text(13,13,'FOLDSCRIPT  /  V4   +   BENCH STUDY    '+(i+1)+' / '+sheets.length,3,700)+text(13,21,c.title,5.4,700)+
    text(13,27,'Experimental side-view jig  /  red cut  /  green guide  /  brown axis  /  all lengths in mm',3)+
    line(W-46,16,W-20.6,16)+line(W-46,14,W-46,18)+line(W-20.6,14,W-20.6,18)+text(W-46,12,'25.4 mm at 100%',3)+s+
    text(13,H-23,'Place the hinge along the top edge. Set the moving axis '+spine+' mm above the base. Mark x along the spine from the left.',3)+
    text(13,H-17,'Use each strip as a side-view gauge with 1 mm pin marks. Read x and band as axial positions for a separate three-dimensional rig.',3)+
    text(13,H-11,'Guide hardware, brackets and bearings need separate fabrication. Test gently. Stop at resistance. No verified assembly or paper claim.',3,700)+
    '</g></svg>');
}
module.exports={pattern,esc};
