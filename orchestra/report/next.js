// Read the two OBL1 files straight from their original bytes.
function makeBytePredictor(base64) {
  const buf = Uint8Array.from(atob(base64), c=>c.charCodeAt(0));
  const view = new DataView(buf.buffer);
  let pos = 6;
  if (String.fromCharCode(...buf.slice(0,4))!=="OBL1" || buf[5]!==1) throw Error("Unexpected model file");
  const width = buf[4];
  function half(at) {
    const h=view.getUint16(at,true), sign=h>=32768?-1:1;
    const exp=(h>>>10)&31, fraction=h&1023;
    if (exp===31) throw Error("Scale is not finite");
    return sign*(exp===0?fraction*2**-24:(1+fraction/1024)*2**(exp-15));
  }
  function tensor(height, columns=0) {
    const bytes=view.getUint32(pos,true); pos+=4;
    const initial=pos; pos+=bytes;
    if(!columns) return Float32Array.from({length:height},(_,k)=>half(initial+k*2));
    const b=buf[initial], n=height*columns;
    if(view.getUint32(initial+1,true)!==height || view.getUint32(initial+5,true)!==columns) throw Error("Wrong tensor dimensions");
    const data=initial+9+n/32, out=new Float32Array(n);
    for(let k=0;k<n;k++) {
      let q=0;
      if(b===4) q=(buf[data+(k>>1)]>>((k&1)*4))&15;
      else if(b===8) q=buf[data+k];
      else for(let bit=0;bit<b;bit++) q|=((buf[data+bit*n/8+(k>>3)]>>(k&7))&1)<<bit;
      out[k]=(q-(1<<(b-1)))*half(initial+9+2*(k>>6));
    }
    return out;
  }
  const emb=tensor(256,64), wi=tensor(4*width,64), wh=tensor(4*width,width);
  const bias=tensor(4*width), gain=tensor(width), shift=tensor(width);
  const head=width===64?emb:tensor(256,width);
  if(pos!==buf.length) throw Error("Unused model data");
  const dot=(a,x,j,offset,n)=>{let sum=0; for(let k=0;k<n;k++) sum+=a[j+k]*x[offset+k];return sum;};
  const sigmoid=v=>1/(1+Math.exp(-v));
  return function predict(text) {
    const state=new Float64Array(width), hidden=new Float64Array(width), gates=new Float64Array(width*4);
    for(const token of new TextEncoder().encode(text).slice(-64)){
      for(let i=0;i<gates.length;i++) gates[i]=bias[i]+dot(wi,emb,i*64,token*64,64)+dot(wh,hidden,i*width,0,width);
      for(let i=0;i<width;i++){
        state[i]=sigmoid(gates[i+width])*state[i]+sigmoid(gates[i])*Math.tanh(gates[i+2*width]);
        hidden[i]=sigmoid(gates[i+3*width])*Math.tanh(state[i]);
      }
    }
    const mu=hidden.reduce((s,x)=>s+x,0)/width;
    const den=Math.sqrt(hidden.reduce((s,x)=>s+(x-mu)**2,0)/width+1e-5);
    const h=hidden.map((x,i)=>gain[i]*(x-mu)/den+shift[i]);
    const logits=Float64Array.from({length:256},(_,j)=>dot(head,h,j*width,0,width));
    const peak=Math.max(...logits);
    const p=logits.map(x=>Math.exp(x-peak)), total=p.reduce((s,x)=>s+x,0);
    return p.map(x=>x/total);
  }
}
