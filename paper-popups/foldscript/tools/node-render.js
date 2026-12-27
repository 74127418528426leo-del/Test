'use strict';
const sharp=require('sharp');
const {textures,render}=require('../src/render');
async function decode(svg,width,height){
  const data=await sharp(Buffer.from(svg),{density:220}).resize(width,height,{fit:'fill'}).ensureAlpha().raw().toBuffer();
  return {data,width,height};
}
function image(m,t,w,h,opts={}){
  const r=render(m,t,w*2,h*2,{floor:true,...opts});
  return sharp(Buffer.from(r.data.buffer),{raw:{width:r.width,height:r.height,channels:4}}).resize(w,h);
}
module.exports={image,load:m=>textures(m,decode,8),decode};
