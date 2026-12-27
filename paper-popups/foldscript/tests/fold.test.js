'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const {parse,constraints,compile,inspect}=require('../src/compiler');
const {pose,length,sub,dot,cross}=require('../src/geometry');
const {design,plan,classify}=require('../src/designer');
const {motion}=require('../src/render');
const {layout,pages,paths}=require('../src/print');
const example=name=>fs.readFileSync('examples/'+name+'.fold','utf8');
const src=example('harbor');
function verifySheets(m){
  const sheets=layout(m);
  assert.deepEqual(sheets.flatMap(a=>a.map(o=>o.p.id)).sort(),m.parts.map(p=>p.id).sort());
  for(const [index,sheet] of sheets.entries()){
    const outline=paths(m,index);
    assert(!/text|<image/.test(outline));
    for(const [i,{p,x,y,w,h}] of sheet.entries()){
      assert(x>=0&&y>=0&&x+w<=253.00001&&y+h<=178.00001);
      assert.equal(p.folds.length,p.faces.length-1);
      assert(outline.includes('id="cut-'+p.id+'"'));
      assert(outline.includes('id="score-'+p.id+'"'));
      const degree=new Map();
      for(const {a,b} of p.cuts)for(const pt of [a,b]){
        const k=pt.map(n=>n.toFixed(5)).join(',');
        degree.set(k,(degree.get(k)||0)+1);
      }
      assert([...degree.values()].every(d=>d===2),'cut perimeter closes on '+p.id);
      for(const q of sheet.slice(0,i))assert(x+w+2.99<=q.x||x>=q.x+q.w+2.99||y+h+2.99<=q.y||y>=q.y+q.h+2.99,'paper overlap');
    }
  }
}
for(const file of ['harbor','alpine','city','chapel','pilot']){
  test(file+' / release sweep, page fit, masks and score paths',()=>{
    const m=compile(example(file),720);
    assert.equal(m.report.poses,721);
    assert.equal(m.report.physicalTrial,'pending');
    assert(m.report.margin>=4.99);
    assert(m.report.residual<1e-8);
    assert.equal(m.parts.length,file==='pilot'?6:12);
    assert.equal(layout(m).length,file==='pilot'?1:3);
    verifySheets(m);
    for(const paper of ['Letter','A4']){
      const book=pages(m,paper);
      assert.equal(book.length,layout(m).length+4);
      for(const page of book){
        assert(page.svg.includes(paper==='Letter'?'width="279.4mm"':'width="297mm"'));
        assert(page.svg.includes('25.4 mm'));
        assert(!/NaN|Infinity|undefined/.test(page.svg));
      }
    }
  });
}
test('separate check of all edge lengths, hinge directions and printed glue sides',()=>{
  const m=compile(src);
  for(let i=0;i<=360;i++){
    const theta=90*(1-Math.cos(i*Math.PI/180)),poses=pose(m,theta);
    for(const f of poses){
      const p=f.poly;
      for(let j=0;j<p.length;j++){
        const k=(j+1)%p.length;
        assert(Math.abs(length(sub(f.xyz[j],f.xyz[k]))-Math.hypot(p[j][0]-p[k][0],p[j][1]-p[k][1]))<1e-8);
      }
    }
    const n=id=>{const f=poses.find(f=>f.id===id);return cross(f.u,f.v);};
    for(const a of m.pads)assert(Math.abs(dot(n(a.id),n(a.on))-(a.back?-1:1))<1e-8,'tab orientation '+a.id);
  }
});
test('motion has the two exact end states and a continuous reverse path',()=>{
  assert.equal(motion(0),0);assert.equal(motion(.5),180);assert.equal(motion(1),0);
  for(let i=0;i<300;i++)assert(Math.abs(motion(i/600)-motion(1-i/600))<1e-9);
});
test('V-fold only programs and user-defined cuts',()=>{
  const s=src.split('\n').filter(l=>!/^(drive|link|wall) /.test(l)).join('\n');
  const m=compile(s);verifySheets(m);assert.equal(m.parts.length,3);
  assert.equal(pages(m).length,layout(m).length+3);
  const custom=compile(src+'outline A 0,40 90,74 180,40\n');
  assert.equal(custom.byId.A.top.length,3);verifySheets(custom);
  assert.throws(()=>compile(src+'outline A 0,40 43,74 52,5 100,40 180,40\n'),/Glue tab/);
});
const bad=[
  ['short link',src.replace('17 20 5','17 19 5'),/span must equal/],
  ['orphan',src.replace(/^link [NP].*$/gm,''),/Disconnected/],
  ['rear support missing',src.replace(/^drive .*$/gm,''),/rear drive/],
  ['drives disagree',src.replace('K A 32','K A 33'),/inconsistent/],
  ['impossible drive',src.replace('K A 32','K A 8'),/unreachable/],
  ['wrong endpoint',src.replace('L A B','L A D'),/endpoint/],
  ['crossed bay',src.replace('L A B','L A C'),/consecutive/],
  ['foot collision',src.replace('180 29','180 16'),/Foot collision/],
  ['closed edge',src.replace('9 74','9 79'),/closed edge/],
  ['duplicate identifier',src.replace('wall C','wall B'),/Duplicate/],
  ['duplicated span',src.replace('180 14','54 14'),/overlap/],
  ['hinge miss',src.replace('17 20 5','42 20 5'),/solid stock/],
  ['interior dip in a contact',src+'outline B 0,51 26,4 30,55 180,50\n',/solid stock/],
  ['wing collision',src.replace('V 4 right','V 24 right'),/Swept collision/],
  ['wing over edge',src.replace('W 244 left','W 244 right'),/leaves the base/],
  ['invalid wing angle',src.replace('23 62','39 62'),/Use γ/],
  ['nonmonotone cut',src+'outline B 0,51 26,4 20,55 180,50\n',/increase x/],
  ['nonfinite input',src.replace('9 74','9 Infinity'),/height/],
  ['unknown command',src+'constructor ()\n',/Unknown instruction/]
];
for(const [name,input,expect] of bad)test('reject '+name,()=>assert.throws(()=>compile(input),expect));
test('direct mutation of a physical hinge and contact is detected',()=>{
  const m=compile(src),f=m.faces.find(f=>f.id==='Ka'),prev=f.at;
  f.at=p=>(x,y)=>prev(p)(x+.4,y);assert.throws(()=>inspect(m,8),/hinge or glue pad/);
  f.at=prev;m.pads[0].poly[2][0]-=.5;assert.throws(()=>inspect(m,8),/hinge or glue pad/);
});
test('safe title handling in SVG',()=>{
  const m=compile(src.replace('Moonlit Harbor','<script>alert(1)</script>'));
  assert(pages(m).every(p=>!p.svg.includes('<script>')));
});
test('local classifier and inverse design on bilingual briefs',()=>{
  assert.equal(classify('puerto con velas'),'harbor');
  assert.equal(classify('an old city tower'),'city');
  for(const [brief,theme,n,wings] of [['green harbor two layers','harbor',2,2],['montaña alta sin alas','alpine',3,0],['una iglesia con dos capas 64mm','chapel',2,2],['una ciudad con tres capas','city',3,2],['easy city','city',1,0],['small harbor three layers 50mm','harbor',3,2]]){
    const {model,candidates}=design(brief);
    assert.equal(model.theme,theme);assert.equal(model.walls.length,n);assert.equal(model.wings.length,wings);
    assert.equal(candidates,675);verifySheets(model);
  }
});
test('constrained design search returns manufacturable variants across target heights',()=>{
  for(const theme of ['harbor','city','alpine','chapel'])for(const wing of [true,false])for(let n=1;n<=3;n++){
    const {model}=design(theme+' '+n+' layers '+(wing?'':'no wings ')+(46+10*n)+' mm');
    verifySheets(model);
    assert(model.report.residual<1e-7);assert.equal(model.walls.length,n);
  }
});
