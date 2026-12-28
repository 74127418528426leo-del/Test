'use strict';
// Deliberately incomplete forms. Null values never stand in for observations.
function worksheet(c,sourceSHA256){
  const rows=[];
  for(let cycle=1;cycle<=3;cycle++)for(const direction of ['opening','closing']){
    for(let i=0;i<=12;i++)rows.push({cycle,direction,angle:direction==='opening'?i*15:180-i*15,observed:c.outputs.map(()=>null)});
  }
  return {format:'trial/1',id:'',title:'',sourceSHA256,builder:'',date:'',stock:'',thickness:null,scaleBar:null,
    adhesive:'',pin:'',guide:'',evidence:[],notes:'',outcome:'',rows};
}
module.exports={worksheet};
