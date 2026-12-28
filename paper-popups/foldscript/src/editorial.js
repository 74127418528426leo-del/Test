'use strict';
// Keep mechanical merit separate. Reject obvious disguises of a caption
// before editorial review. No transliteration service or model is involved.
const fold=s=>String(s||'').normalize('NFKD').toLowerCase().replace(/\p{M}/gu,'');
const normalize=s=>fold(s).replace(/[^\p{L}\p{N}]/gu,'');
const stop=new Set('a an the of and with within on onto in is it at by that to as for de la el un una y con en los las'.split(' '));
function words(s){
  return (fold(s).match(/\p{L}+/gu)||[]).filter(w=>!stop.has(w)).map(w=>w.length>=6?w.replace(/(ing|ed|es|s)$/,''):w);
}
function edit(a,b){
  const d=Array.from({length:b.length+1},(_,i)=>i);
  for(let i=1;i<=a.length;i++){
    let prev=i-1;d[0]=i;
    for(let j=1;j<=b.length;j++){
      const old=d[j];d[j]=Math.min(d[j]+1,d[j-1]+1,prev+Number(a[i-1]!==b[j-1]));prev=old;
    }
  }
  return d[b.length];
}
const clean=s=>fold(s).replace(/[^\p{L}]/gu,'').replace(/(.)\1{2,}/gu,'$1$1');
function related(a,b){
  const x=clean(a),y=clean(b);
  if(!x||!y)return false;
  if(x===y||Math.min(x.length,y.length)>=12&&(x.includes(y)||y.includes(x)))return true;
  const A=new Set(words(a)),B=new Set(words(b)),shared=[...A].filter(w=>B.has(w)).length;
  if(shared>=2&&(Math.max(A.size,B.size)-shared<=1||2*shared/(A.size+B.size)>=.72))return true;
  return Math.abs(x.length-y.length)<=.21*Math.max(x.length,y.length)&&
    edit(x,y)<=.21*Math.max(x.length,y.length);
}
function legitimate(s){
  return !!s&&!/[\p{C}\p{Zl}\p{Zp}]/u.test(s)&&!/[\u202a-\u202e\u2066-\u2069]/u.test(s)&&
    !(/\p{Script=Latin}/u.test(s)&&/[\p{Script=Greek}\p{Script=Cyrillic}]/u.test(s));
}
function editorial(t,archive){
  const c=t.caption,captionWords=words(c);
  const copy=archive.find(e=>related(c,e.caption));
  const name=archive.find(e=>clean(e.title)===clean(t.title));
  const claims=/\b(?:world.?s? first|never done before|[0-9]+% proven|(?:physically|paper|prototype) (?:proven|tested|verified|certified)|(?:new|invented) (?:mechanical )?primitive|certified breakthrough)\b/i;
  return {checks:{freshTitle:legitimate(t.title)&&clean(t.title).length>=3&&!name,
    freshCaption:legitimate(c)&&clean(c).length>=12&&new Set(captionWords).size>=3&&!copy,
    supportedLabel:!claims.test(fold(t.title+' '+c).replace(/[^a-z0-9%]+/g,' '))},
    closestCaption:copy?.title??null};
}
module.exports={normalize,related,editorial};
