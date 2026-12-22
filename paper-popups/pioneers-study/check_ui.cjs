const fs=require('fs'),vm=require('vm'),assert=require('assert');
function element(){
 return {value:'0',checked:true,textContent:'',events:{},addEventListener(n,f){this.events[n]=f},add(o){(this.options??=[]).push(o)}};
}
const els=Object.fromEntries(['#mode','#angle','canvas','#read','#desc','#labels'].map(k=>[k,element()]));
const canvas=els.canvas;canvas.width=900;canvas.height=650;
canvas.setPointerCapture=()=>{};
const ctx=new Proxy({}, {get:(o,k)=>o[k]??(()=>{}),set:(o,k,v)=>(o[k]=v,true)});
canvas.getContext=()=>ctx;
const document={querySelector:k=>{assert(k in els);return els[k]}};
class Option{constructor(text,value){this.text=text;this.value=value}}
vm.runInNewContext(fs.readFileSync(__dirname+'/viewer.js','utf8'),{document,Option,Math});
assert.equal(els['#mode'].options.length,7);
for(let i=0;i<7;i++)for(let a of [0,45,90,135,180]){
 els['#mode'].value=String(i);els['#angle'].value=String(a);
 els['#mode'].events.input();els['#angle'].events.input();
 assert.equal(els['#read'].textContent,a+'°');
 assert(els['#desc'].textContent.includes('Ideal hinged geometry'));
}
canvas.events.pointerdown({clientX:20,clientY:20,pointerId:1});
canvas.events.pointermove({clientX:65,clientY:30});
canvas.events.pointerup();
els['#labels'].checked=false;els['#labels'].events.input();
console.log('35 simulated UI states and drag handlers passed (mock canvas)');
