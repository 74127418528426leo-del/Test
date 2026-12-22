// Exercise the shipped mesh builder with an in-memory vertex buffer. No browser required.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const code=fs.readFileSync('Meridian.html','utf8').split('<script>')[1].split('</script>')[0];
new vm.Script(code);
const block=(a,b)=>code.slice(code.indexOf(a),code.indexOf(b,code.indexOf(a)+1));
const data=block('const [atlas','const $=');
const meshCode=block('let az=','function draw()');
const check= `
let buf;
const msg={},depth={value:21},gl={bufferData:(_,arr)=>buf=arr};
mesh();
assert.equal(Object.keys(sheets).length,1133);
assert.equal(images.length,4);
assert.equal(nv,(2+430+575+3*685+3*18)*6);
assert.ok(buf.every(Number.isFinite));
assert.ok(msg.innerHTML.includes('1,133 parts'));
const expected=JSON.parse(model);
for(const key in P)for(const prop in P[key])assert.equal(JSON.stringify(P[key][prop]),JSON.stringify(expected.panels[key][prop]));
assert.equal(JSON.stringify(L),JSON.stringify(expected.links));
assert.equal(JSON.stringify(K),JSON.stringify(expected.legs));
for(let v=0;v<buf.length;v+=10){
  assert(buf[v+4]>=0&&buf[v+4]<=1&&buf[v+5]>=0&&buf[v+5]<=1);
  assert(buf[v+6]>=0&&buf[v+6]<=6);
}
for(let i=0;i<22;i++){
 depth.value=i;counts();assert(msg.innerHTML.includes(Object.values(P).filter(p=>p.row<=i).length+' uprights'));
}
for(const k of Object.keys(sheets)){
 chosen=k;mesh();
 assert.ok(nv>=6*5 && buf.every(Number.isFinite)&&msg.innerHTML.includes(k+' · Sheet '+sheets[k]));
 assert([span,xAim,yAim,hAim].every(Number.isFinite))
}
console.log('Mesh checks passed for 1,133 isolates, 22 row counts and every model coordinate.');
`;
vm.runInNewContext(data+meshCode+check,{assert,console,model:fs.readFileSync('model.json','utf8')});

// Projection test uses the production math on the four leaf corners at the default zoom.
const lens=block('const rad=Math.PI/180','gl.clear(gl.COLOR_BUFFER_BIT');
const view=`
for(const [w,h] of [[390,455],[844,300],[1340,620]]){
 for(const az of [16,196]){
  for(let step=0;step<=180;step++){
   const cv={clientHeight:h},depth={value:21},zoom={value:100},op={value:step},el=19,chosen='',span=1160;
   const vars={},set=(k,v)=>vars[k]=v,v3=set;
   ${lens}
   for(const x of [-504,504])for(const [y,z] of [[0,0],[-364,0],[-364*Math.cos(t),364*Math.sin(t)]]) {
      const p=[x,y-vars.center[1],z-vars.center[2]];
      const dot=a=>a.reduce((acc,v,i)=>acc+v*p[i],0);
      const f=2/(vars.extent*(1-dot(vars.lookv)/Math.max(2400,vars.extent*2)));
      assert(Math.abs(dot(vars.rightv)*f)<.96);
      assert(Math.abs(dot(vars.upv)*f*vars.aspect)<.96);
   }
  }
 }
}
console.log('All front and rear leaf corner projections fit at 181 angles for three canvas sizes.');
`;
vm.runInNewContext(view,{assert,console});
